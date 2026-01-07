from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
from urllib.request import urlopen, Request

from .models import ArtifactContent, ArtifactRecord, Publisher, SignatureRef
from .util import sha256_bytes, tokenize
from .trust import compute_trust
from .verify import verify_minisign_url


@dataclass(frozen=True)
class FetchResult:
    url: str
    status: int
    body: bytes
    content_type: str = "application/octet-stream"


def _as_file_url(path: Path) -> str:
    return path.resolve().as_uri()


def resolve_ref(ref: str, base_dir: Path) -> str:
    """Resolve relative refs used in sample data.

    - http(s)://... and file://... pass through
    - otherwise treat as a local path relative to `base_dir`
    """
    ref = (ref or "").strip()
    if not ref:
        return ref
    parsed = urlparse(ref)
    if parsed.scheme in ("http", "https", "file"):
        return ref
    # plain path
    return _as_file_url((base_dir / ref).resolve())


def fetch_url(url: str, timeout_s: int = 25) -> FetchResult:
    """Fetch URL supporting http(s) and file://

    Windows notes:
      - file:///C:/path  -> parsed.path == '/C:/path'
      - file://C:/path   -> parsed.netloc == 'C:' and parsed.path == '/path'
      - file:////C:/path -> parsed.path == '//C:/path'
    """
    parsed = urlparse(url)

    if parsed.scheme == "file":
        raw_path = parsed.path or ""
        if os.name == "nt":
            # Normalize leading slashes before drive letters.
            # /C:/...  -> C:/...
            if raw_path.startswith("/") and len(raw_path) >= 3 and raw_path[2] == ":":
                raw_path = raw_path[1:]
            # //C:/... -> C:/...
            if raw_path.startswith("//") and len(raw_path) >= 4 and raw_path[2].isalpha() and raw_path[3] == ":":
                raw_path = raw_path[2:]
            # file://C:/path => netloc 'C:' + path '/path'
            if parsed.netloc and re.match(r"^[A-Za-z]:$", parsed.netloc):
                if raw_path.startswith("/"):
                    raw_path = parsed.netloc + raw_path
                elif not raw_path:
                    raw_path = parsed.netloc + "/"
        # Fallback for rare parsings where drive ends up in netloc and path is empty
        if os.name == "nt" and parsed.netloc and (not raw_path or raw_path == "/"):
            # Could be 'C:' or a UNC host; prefer netloc for local drive
            if re.match(r"^[A-Za-z]:$", parsed.netloc):
                raw_path = parsed.netloc + "/"
            else:
                raw_path = parsed.netloc

        p = Path(raw_path)
        b = p.read_bytes()
        if p.suffix in (".txt", ".md"):
            ct = "text/plain"
        elif p.suffix == ".json":
            ct = "application/json"
        else:
            ct = "application/octet-stream"
        return FetchResult(url=url, status=200, body=b, content_type=ct)

    req = Request(url, headers={"User-Agent": "ONETOO-AI-Search/1.0"})

    req = Request(url, headers={"User-Agent": "ONETOO-AI-Search/1.0"})
    with urlopen(req, timeout=timeout_s) as r:
        ct = r.headers.get("Content-Type", "application/octet-stream")
        return FetchResult(url=url, status=getattr(r, "status", 200), body=r.read(), content_type=ct)


def load_publishers(publishers_json: Path) -> List[Dict[str, Any]]:
    """Load publishers registry.

    Accepts both formats for long-term compatibility:
      A) {"publishers": [ ... ]}
      B) [ ... ]
    """
    data = json.loads(publishers_json.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("publishers", [])
    if not isinstance(data, list):
        raise ValueError("publishers.json must be a list or an object with key 'publishers'")
    return data


def _slug(text: str) -> str:
    toks = tokenize(text or "")
    toks = toks[:6] if toks else ["artifact"]
    return "-".join(toks)


def make_artifact_id(publisher_id: str, source_url: str, title: str) -> str:
    h = sha256_bytes(source_url.encode("utf-8"))[:12]
    return f"{publisher_id}:{h}:{_slug(title)}"


def build_records_from_publishers(publishers_json: Path, verify: bool = False) -> List[ArtifactRecord]:
    base_dir = publishers_json.parent
    pubs = load_publishers(publishers_json)
    records: List[ArtifactRecord] = []

    for p in pubs:
        manifest_url = resolve_ref(p.get("manifest_url", ""), base_dir)
        keys_url = resolve_ref(p.get("keys_url", ""), base_dir) if p.get("keys_url") else None

        publisher = Publisher(
            id=p["id"],
            manifest_url=manifest_url,
            keys_url=keys_url,
        )

        if not publisher.manifest_url:
            continue

        manifest_bytes = fetch_url(publisher.manifest_url).body
        manifest = json.loads(manifest_bytes.decode("utf-8"))

        artifacts = manifest.get("artifacts", [])
        # Back-compat: allow directory-style manifests produced from local exports
        # (fields: url/text/hash/signatures) in addition to TFWS-style manifests.
        norm_artifacts = []
        for _it in artifacts:
            it = dict(_it) if isinstance(_it, dict) else {'content_text': str(_it)}
            if 'source_url' not in it and 'url' in it:
                it['source_url'] = it.get('url', '')
            if 'title' not in it and 'id' in it:
                it['title'] = str(it.get('id'))
            if 'content_url' not in it and 'url' in it:
                it['content_url'] = it.get('url', '')
            if 'content_text' not in it and 'text' in it:
                it['content_text'] = it.get('text', '')
            norm_artifacts.append(it)
        artifacts = norm_artifacts
        for item in artifacts:
            source_url = item.get("url") or item.get("source_url") or ""
            title = item.get("title") or ""
            content_url_raw = item.get("content_url") or ""
            content_url = resolve_ref(content_url_raw, base_dir)
            content_text = item.get("content_text")  # optional inline

            if not source_url or (not content_url_raw and content_text is None):
                continue

            if content_text is not None:
                content_bytes = str(content_text).encode("utf-8")
                mime = "text/plain"
                text = str(content_text)
            else:
                fr = fetch_url(content_url)
                content_bytes = fr.body
                mime = fr.content_type.split(";")[0].strip() if fr.content_type else "application/octet-stream"
                try:
                    text = content_bytes.decode("utf-8")
                    mime = mime if mime != "application/octet-stream" else "text/plain"
                except Exception:
                    text = ""
                    mime = mime or "application/octet-stream"

            digest = sha256_bytes(content_bytes)

            sigs: List[SignatureRef] = []
            # Back-compat: allow signature refs passed through in manifest
            if isinstance(item, dict):
                for sref in (item.get('signatures') or []):
                    try:
                        if isinstance(sref, dict):
                            sigs.append(SignatureRef(**sref))
                    except Exception:
                        pass
            sig_url_raw = item.get("signature_url")
            sig_url = resolve_ref(sig_url_raw, base_dir) if sig_url_raw else None
            sig_verified: Optional[bool] = None
            if sig_url:
                sig_ref = SignatureRef(type="minisign", url=sig_url)
                if verify:
                    sig_verified = verify_minisign_url(content_bytes, sig_url, publisher)
                    sig_ref.verified = sig_verified
                sigs.append(sig_ref)

            signals: Dict[str, Any] = {
                "has_manifest": bool(publisher.manifest_url),
                "has_hash": bool(digest),
                "has_signature_ref": bool(sig_url),
                "signature_verified": (sig_verified is True),
                "has_published_ts": bool(item.get("published")),
                "has_previous": bool(item.get("previous")),
                "archival_claim": bool(item.get("archival")),
            }

            profile, trust_score = compute_trust(signals)

            rec = ArtifactRecord(
                id=make_artifact_id(publisher.id, source_url, title),
                source_url=source_url,
                title=title,
                publisher=publisher,
                sha256=digest,
                content=ArtifactContent(mime=mime, text=text),
                signatures=sigs,
                profile=profile,
                trust_signals=signals,
                trust_score=trust_score,
                published=item.get("published", ""),
                indexed=item.get("indexed", ""),
                publisher_version=item.get("publisher_version", "v1"),
                previous=item.get("previous"),
            )
            records.append(rec)

    return records


def discover_tfws(base_url: str) -> Dict[str, Any]:
    """Fetch TFWS discovery endpoints.

    Best-effort:
      - /.well-known/ai-search.json
      - /.well-known/trust-manifest.json
      - /.well-known/minisign.pub
    """
    base = base_url.rstrip("/")
    def get(path: str) -> Optional[bytes]:
        try:
            return fetch_url(base + path).body
        except Exception:
            return None

    ai_search = get("/.well-known/ai-search.json")
    trust_manifest = get("/.well-known/trust-manifest.json")
    minisign_pub = get("/.well-known/minisign.pub")

    out: Dict[str, Any] = {"base_url": base}
    if ai_search:
        try:
            out["ai_search"] = json.loads(ai_search.decode("utf-8"))
        except Exception:
            out["ai_search"] = None
    if trust_manifest:
        try:
            out["trust_manifest"] = json.loads(trust_manifest.decode("utf-8"))
        except Exception:
            out["trust_manifest"] = None
    if minisign_pub:
        out["minisign_pub"] = minisign_pub.decode("utf-8", errors="replace")
    return out
