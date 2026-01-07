from __future__ import annotations

import json
from pathlib import Path

from onetoo_search.manifest import build_manifest_from_directory, write_manifest_bundle


def test_build_manifest_from_directory_is_deterministic(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.json").write_text('{"b":1,"a":2}', encoding="utf-8")
    (src / "b.txt").write_text("hello", encoding="utf-8")

    m1 = build_manifest_from_directory(src, publisher_id="x.test", tags=["t1", "t2"])
    m2 = build_manifest_from_directory(src, publisher_id="x.test", tags=["t1", "t2"])
    assert json.dumps(m1, sort_keys=True) == json.dumps(m2, sort_keys=True)
    assert len(m1["artifacts"]) == 2
    assert m1["artifacts"][0]["id"] == "a.json"


def test_write_manifest_bundle_writes_publishers_list(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.json").write_text('{"ok": true}', encoding="utf-8")

    out = tmp_path / "out"
    mpath, ppath = write_manifest_bundle(src, out, publisher_id="x.test", tags=["x"], include_exts=[".json"])
    assert mpath.exists()
    assert ppath.exists()

    pubs = json.loads(ppath.read_text(encoding="utf-8"))
    assert isinstance(pubs, list)
    assert pubs[0]["id"] == "x.test"
    assert pubs[0]["manifest_url"].startswith("file:")
