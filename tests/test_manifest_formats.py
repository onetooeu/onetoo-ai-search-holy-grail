from __future__ import annotations

import json
from pathlib import Path

from onetoo_search.ingest import build_records_from_publishers


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def test_ingest_supports_tfws_style_and_directory_style(tmp_path: Path):
    # TFWS-style: source_url + content_text
    tfws_manifest = tmp_path / "tfws.manifest.json"
    _write(tfws_manifest, {
        "publisher": {"id": "tfws.test"},
        "artifacts": [
            {"id": "a1", "title": "A1", "source_url": "https://example.test/a1", "content_text": "hello tfws"}
        ]
    })

    # Directory-style: url + text (back-compat)
    dir_manifest = tmp_path / "dir.manifest.json"
    _write(dir_manifest, {
        "publisher": {"id": "dir.test"},
        "artifacts": [
            {"id": "b1", "title": "B1", "url": "https://example.test/b1", "text": "hello dir"}
        ]
    })

    publishers = tmp_path / "publishers.json"
    _write(publishers, [
        {"id": "tfws.test", "manifest_url": tfws_manifest.resolve().as_uri()},
        {"id": "dir.test", "manifest_url": dir_manifest.resolve().as_uri()},
    ])

    recs = build_records_from_publishers(publishers, verify=False)
    assert len(recs) == 2

    # Record ids are derived (publisher:hash:slug), so validate stable fields instead.
    pubs = sorted([r.publisher.id for r in recs])
    assert pubs == ["dir.test", "tfws.test"]

    titles = sorted([r.title for r in recs])
    assert titles == ["A1", "B1"]

    texts = " ".join([r.content.text for r in recs])
    assert "hello tfws" in texts
    assert "hello dir" in texts
