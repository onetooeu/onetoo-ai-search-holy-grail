from __future__ import annotations

import argparse

# Version (robust): prefer package __version__, fallback to metadata
try:
    from onetoo_search import __version__ as __version__  # type: ignore
except Exception:  # pragma: no cover
    try:
        from importlib.metadata import version as _v  # type: ignore
        __version__ = _v('onetoo-ai-search')
    except Exception:
        __version__ = '0.0.0'

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List

from .ingest import build_records_from_publishers
from .index import build_index, load_meta
from .search import search as do_search
from .governance import write_accepted_jsonl, write_incident_log
from .seal import seal_index_dir
from .manifest import build_manifest_from_directory


def cmd_build_index(args: argparse.Namespace) -> int:
    out = Path(args.out)
    created = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    records = build_records_from_publishers(Path(args.publishers), verify=args.verify)
    build_hashes = build_index(
        records,
        out,
        build_meta={
            "created_utc": created,
            "tool": "onetoo-ai-search",
            "version": __version__,
            "notes": "free-forever holy-grail reference build",
        },
    )

    # Accepted set + incident log (read-only reference)
    write_accepted_jsonl(records, out)
    write_incident_log(out)

    if args.seal:
        seal_index_dir(out)

    print(f"Built index: {out} (artifacts={len(records)}) head={build_hashes.get('head_sha256')}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    index_dir = Path(args.index)
    profiles: Optional[List[str]] = None
    if args.profiles:
        profiles = [p.strip() for p in args.profiles.split(",") if p.strip()]
    hits = do_search(index_dir, args.query, limit=args.limit, profiles=profiles)
    out = []
    for h in hits:
        art = h.artifact
        trust = art.get("trust") or {}
        out.append(
            {
                "id": h.id,
                "score": h.score,
                "title": art.get("title"),
                "source_url": art.get("source_url"),
                "publisher": (art.get("publisher") or {}).get("id"),
                "profile": trust.get("profile"),
                "trust_score": trust.get("score"),
                "proof": {
                    "sha256": ((art.get("artifact") or {}).get("sha256")),
                    "signatures": ((art.get("artifact") or {}).get("signatures")),
                    "manifest_url": ((art.get("publisher") or {}).get("manifest_url")),
                },
            }
        )
    print(json.dumps({"query": args.query, "results": out}, ensure_ascii=False, indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    meta = load_meta(Path(args.index))
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


def cmd_seal(args: argparse.Namespace) -> int:
    seal_index_dir(Path(args.index))
    print("Sealed index (SHA256SUMS + optional minisign).")
    return 0


def cmd_make_manifest(args: argparse.Namespace) -> int:
    src = Path(args.src)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    tags_raw = args.tags
    if isinstance(tags_raw, (list, tuple, set)):
        tags = [str(t).strip() for t in tags_raw if str(t).strip()]
    else:
        tags = [t.strip() for t in (tags_raw or '').split(',') if t.strip()]
    max_text = getattr(args, "max_text", None)
    if max_text is None:
        max_text = getattr(args, "max_bytes", 12000)

    manifest = build_manifest_from_directory(
        src,
        publisher_id=args.publisher_id,
        profile=args.profile,
        tags=tags,
        max_text=int(max_text),
    )

    manifest_path = out_dir / f"{args.publisher_id}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    publishers = [
        {
            "id": args.publisher_id,
            "manifest_url": manifest_path.resolve().as_uri(),
            "profile": args.profile,
        }
    ]
    publishers_path = out_dir / "publishers.json"
    publishers_path.write_text(json.dumps(publishers, ensure_ascii=False, indent=2), encoding="utf-8")

    print("WROTE", manifest_path)
    print("WROTE", publishers_path)
    print("ARTIFACTS", len(manifest.get("artifacts", [])))
    return 0


def cmd_mirror_well_known(args: argparse.Namespace) -> int:
    # This command is intentionally thin: it just calls make-manifest with sane defaults.
    tags = args.tags or ".well-known,onetoo.eu"
    args2 = argparse.Namespace(
        src=args.src,
        out=args.out,
        publisher_id=args.publisher_id,
        profile=args.profile,
        tags=tags,
        max_text=args.max_text,
    )
    return cmd_make_manifest(args2)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="onetoo-ai-search", description="ONETOO AI Search — Holy Grail (free-forever).")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build-index", help="Build a local index from publishers.json")
    b.add_argument("--publishers", required=True, help="Path to publishers.json")
    b.add_argument("--out", required=True, help="Output index directory")
    b.add_argument("--verify", action="store_true", help="Attempt minisign verification (if possible)")
    b.add_argument("--seal", action="store_true", help="Seal build (SHA256SUMS + optional minisign)")
    b.set_defaults(func=cmd_build_index)

    s = sub.add_parser("search", help="Search the index")
    s.add_argument("--index", required=True, help="Index directory")
    s.add_argument("--query", required=True, help="Query text")
    s.add_argument("--limit", type=int, default=10, help="Max results")
    s.add_argument("--profiles", default="", help="Comma-separated profiles to include (Core,Verified,Archival)")
    s.set_defaults(func=cmd_search)

    st = sub.add_parser("status", help="Show index metadata")
    st.add_argument("--index", required=True, help="Index directory")
    st.set_defaults(func=cmd_status)

    se = sub.add_parser("seal", help="Seal an index directory (SHA256SUMS + optional minisign)")
    se.add_argument("--index", required=True, help="Index directory")
    se.set_defaults(func=cmd_seal)

    mm = sub.add_parser("make-manifest", help="Create a manifest + publishers.json from a local directory")
    mm.add_argument("--src", required=True, help="Directory to scan (recursive)")
    mm.add_argument("--out", required=True, help="Output directory for manifest + publishers.json")
    mm.add_argument("--publisher-id", required=True, help="Publisher id (e.g., onetoo.eu)")
    mm.add_argument("--profile", default="Core", help="Publisher profile label (Core/Verified/Archival)")
    mm.add_argument("--tags", default="", help="Comma-separated tags added to all artifacts")
    mm.add_argument("--max-text", type=int, default=12000, help="Max chars stored for JSON/text artifacts")
    mm.set_defaults(func=cmd_make_manifest)

    wk = sub.add_parser("mirror-well-known", help="Convenience: make-manifest for a .well-known folder")
    wk.add_argument("--src", required=True, help=".well-known directory to scan")
    wk.add_argument("--out", required=True, help="Output directory for manifest + publishers.json")
    wk.add_argument("--publisher-id", default="onetoo.eu", help="Publisher id")
    wk.add_argument("--profile", default="Core", help="Publisher profile")
    wk.add_argument("--tags", default=".well-known,onetoo.eu", help="Comma-separated tags")
    wk.add_argument("--max-text", type=int, default=12000, help="Max chars stored for JSON/text artifacts")
    wk.set_defaults(func=cmd_mirror_well_known)

    return p


def main(argv: Optional[list] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
