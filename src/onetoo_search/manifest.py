from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


def _sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _file_url(p: Path) -> str:
    return p.resolve().as_uri()


def _safe_read_text(p: Path, limit: int = 12000) -> str:
    """Best-effort read for small artifacts.

    - JSON is canonicalized (sorted keys, UTF-8)
    - Other text is decoded as UTF-8 with replacement
    - Large text is truncated (keeps indexing fast and deterministic)
    """
    b = p.read_bytes()
    if p.suffix.lower() == ".json":
        try:
            obj = json.loads(b.decode("utf-8"))
            text = json.dumps(obj, ensure_ascii=False, sort_keys=True)
        except Exception:
            text = b.decode("utf-8", "replace")
    else:
        text = b.decode("utf-8", "replace")
    if len(text) > limit:
        return text[:limit] + "…"
    return text


def build_manifest_from_directory(
    src_dir: Path,
    *,
    publisher_id: str,
    tags: Optional[Iterable[str]] = None,
    # Back-compat: earlier internal scripts used tag_list.
    tag_list: Optional[Iterable[str]] = None,
    profile: str = "Core",
    include_globs: Optional[Iterable[str]] = None,
    max_text: int = 12000,
) -> Dict[str, Any]:
    """Create a simple manifest from a directory.

    This intentionally supports "snapshot"/"export" workflows:
    you point it at a directory and it emits a manifest that embeds
    text for indexability, plus file:// URLs for traceability.

    The produced artifact items match the back-compat format supported by
    ingest.build_records_from_publishers():
      - url (file URL)
      - text (inline content)
      - title / id
      - tags / profile
      - hash (sha256:<hex>)
    """
    src_dir = src_dir.expanduser().resolve()
    if not src_dir.exists() or not src_dir.is_dir():
        raise FileNotFoundError(f"Directory not found: {src_dir}")

    # Prefer 'tags', fallback to deprecated 'tag_list'.
    tg = list(tags if tags is not None else (tag_list or []))
    globs = list(include_globs or ["*"])

    files: List[Path] = []
    for g in globs:
        files.extend([p for p in src_dir.glob(g) if p.is_file()])
    files = sorted(set(files), key=lambda p: p.name.lower())

    artifacts: List[Dict[str, Any]] = []
    for p in files:
        b = p.read_bytes()
        sha = _sha256_hex(b)
        url = _file_url(p)
        text = _safe_read_text(p, limit=max_text)
        artifacts.append(
            {
                "id": p.name,
                "title": p.name,
                "url": url,
                "text": text,
                "tags": tg,
                "profile": profile,
                "hash": f"sha256:{sha}",
                "signatures": [],
            }
        )

    return {
        "publisher": {"id": publisher_id, "source": str(src_dir)},
        "artifacts": artifacts,
    }


def write_manifest_bundle(
    src_dir: Optional[Path] = None,
    out_dir: Optional[Path] = None,
    *,
    manifest: Optional[Dict[str, Any]] = None,
    publisher_id: str,
    profile: str = "Core",
    # Back-compat: previously accepted tag_list / tags.
    tags: Optional[Iterable[str]] = None,
    tag_list: Optional[Iterable[str]] = None,
    # Back-compat: some scripts used include_exts.
    include_exts: Optional[Iterable[str]] = None,
    include_globs: Optional[Iterable[str]] = None,
    max_text: int = 12000,
) -> Dict[str, Path]:
    """Write a manifest + publishers registry to disk.

    Supports two calling styles:

    1) New style: provide `manifest=...` and `out_dir=...`
    2) Back-compat: provide `src_dir, out_dir` and let the helper build the manifest.
    """
    if out_dir is None:
        raise ValueError("out_dir is required")

    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_provided = manifest is not None
    if manifest is None:
        if src_dir is None:
            raise ValueError("Either manifest=... or src_dir must be provided")

        globs: List[str] = list(include_globs or [])
        if include_exts:
            for ext in include_exts:
                ext_s = str(ext)
                if not ext_s.startswith("."):
                    ext_s = "." + ext_s
                globs.append(f"*{ext_s}")
        manifest = build_manifest_from_directory(
            src_dir,
            publisher_id=publisher_id,
            profile=profile,
            tags=tags or tag_list,
            include_globs=globs or None,
            max_text=max_text,
        )

    manifest_path = out_dir / f"{publisher_id}.manifest.json"
    publishers_path = out_dir / "publishers.json"

    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    publishers_path.write_text(
        json.dumps(
            [
                {
                    "id": publisher_id,
                    "manifest_url": manifest_path.resolve().as_uri(),
                    "profile": profile,
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    if not manifest_provided:
        # Back-compat for tests and older scripts.
        return manifest_path, publishers_path

    return {"manifest": manifest_path, "publishers": publishers_path}
