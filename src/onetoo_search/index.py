from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from .models import ArtifactRecord
from .util import tokenize, sha256_bytes


FORMAT_VERSION = "1"


def _postings_filename(token: str) -> str:
    # two-letter prefix sharding (stable)
    prefix = (token[:2] if len(token) >= 2 else (token + "_"))[:2]
    return f"{prefix}.json"


def _write_json(p: Path, obj: object) -> None:
    p.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def _hash_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def build_index(records: List[ArtifactRecord], out_dir: Path, build_meta: Dict) -> Dict[str, str]:
    """Build a deterministic, shard-postings index.

    Returns dict with key hashes, to enable sealing.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    postings_dir = out_dir / "postings"
    postings_dir.mkdir(parents=True, exist_ok=True)

    # Deterministic order is part of the contract.
    records = sorted(records, key=lambda r: r.id)

    # Write artifacts.jsonl
    artifacts_path = out_dir / "artifacts.jsonl"
    with artifacts_path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r.to_dict(), ensure_ascii=False, sort_keys=True) + "\n")

    # Build document token stats
    doc_len: Dict[str, int] = {}
    df: Dict[str, int] = {}
    token_to_postings: Dict[str, List[Tuple[str, int]]] = {}

    for r in records:
        tokens = tokenize((r.title or "") + "\n" + (r.content.text or ""))
        doc_len[r.id] = len(tokens)
        tf_map: Dict[str, int] = {}
        for t in tokens:
            tf_map[t] = tf_map.get(t, 0) + 1
        for t, tf in tf_map.items():
            df[t] = df.get(t, 0) + 1
            token_to_postings.setdefault(t, []).append((r.id, tf))

    _write_json(out_dir / "doc_len.json", doc_len)
    _write_json(out_dir / "df.json", df)

    tokens_sorted = sorted(df.keys())
    _write_json(out_dir / "tokens.json", tokens_sorted)

    # shard postings
    shards: Dict[str, Dict[str, List[List]]] = {}
    for tok, plist in token_to_postings.items():
        fn = _postings_filename(tok)
        shard = shards.setdefault(fn, {})
        shard[tok] = [[doc_id, tf] for doc_id, tf in sorted(plist, key=lambda x: x[0])]

    for fn, data in shards.items():
        _write_json(postings_dir / fn, data)

    # Hashchain head (simple, deterministic):
    # head = sha256(meta_json_canonical + sha256(artifacts.jsonl))
    artifacts_hash = _hash_file(artifacts_path)
    meta_obj = {
        "format_version": FORMAT_VERSION,
        "artifacts": {"count": len(records), "sha256": artifacts_hash},
        "build": build_meta,
    }
    meta_json = json.dumps(meta_obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
    head = sha256_bytes(meta_json + artifacts_hash.encode("utf-8"))
    meta_obj["integrity"] = {
        "head_sha256": head,
        "files": {
            "artifacts.jsonl": artifacts_hash,
            "doc_len.json": _hash_file(out_dir / "doc_len.json"),
            "df.json": _hash_file(out_dir / "df.json"),
            "tokens.json": _hash_file(out_dir / "tokens.json"),
        },
    }

    # postings shard hashes
    shard_hashes: Dict[str, str] = {}
    for p in sorted(postings_dir.glob("*.json")):
        shard_hashes[f"postings/{p.name}"] = _hash_file(p)
    meta_obj["integrity"]["files"].update(shard_hashes)

    _write_json(out_dir / "meta.json", meta_obj)

    return {
        "head_sha256": head,
        **meta_obj["integrity"]["files"],
    }


def iter_artifacts(index_dir: Path) -> Iterable[dict]:
    p = index_dir / "artifacts.jsonl"
    if not p.exists():
        return []
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def load_postings(index_dir: Path, token: str) -> Dict[str, List[List]]:
    postings_dir = index_dir / "postings"
    fn = _postings_filename(token)
    p = postings_dir / fn
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def load_meta(index_dir: Path) -> Dict:
    return json.loads((index_dir / "meta.json").read_text(encoding="utf-8"))
