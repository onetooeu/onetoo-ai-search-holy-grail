from __future__ import annotations

import json
from pathlib import Path
from tests.conftest import data_file

from onetoo_search.cli import cmd_build_index
from onetoo_search import __version__


def test_cli_writes_correct_version(tmp_path: Path):
    publishers = data_file("data","sample","publishers.json")
    out = tmp_path / "index"

    class A:
        pass

    args = A()
    args.publishers = str(publishers)
    args.out = str(out)
    args.verify = False
    args.seal = True

    assert cmd_build_index(args) == 0

    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["build"]["tool"] == "onetoo-ai-search"
    assert meta["build"]["version"] == __version__
