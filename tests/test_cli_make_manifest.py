from __future__ import annotations

import json
from pathlib import Path

from onetoo_search.cli import cmd_build_index, cmd_make_manifest


def test_make_manifest_then_build_index(tmp_path: Path):
    # Create a small "well-known-like" directory
    src = tmp_path / ".well-known"
    src.mkdir()
    (src / "tfws.json").write_text('{"hello": "world"}', encoding="utf-8")
    (src / "tfws.policy.json").write_text('{"policy": true}', encoding="utf-8")

    out_dir = tmp_path / "out"

    class A:
        pass

    args = A()
    args.src = str(src)
    args.out = str(out_dir)
    args.publisher_id = "example.test"
    args.profile = "Core"
    args.tags = [".well-known"]
    args.include = ["*.json"]
    args.max_text = 50_000

    assert cmd_make_manifest(args) == 0

    # Sanity: manifest should have artifacts
    manifest_path = out_dir / "example.test.manifest.json"
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert m.get("artifacts")

    # Now build an index from the generated publishers file
    build_out = tmp_path / "index"
    b = A()
    b.publishers = str(out_dir / "publishers.json")
    b.out = str(build_out)
    b.verify = False
    b.seal = True

    assert cmd_build_index(b) == 0
    assert (build_out / "artifacts.jsonl").exists()
