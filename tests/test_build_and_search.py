from pathlib import Path
from tests.conftest import data_file
from onetoo_search.cli import cmd_build_index
from onetoo_search.search import search as do_search

def test_build_and_search(tmp_path: Path):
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

    # sealing manifest exists
    assert (out / "SHA256SUMS").exists()
    assert (out / "meta.json").exists()
    assert (out / "accepted.jsonl").exists()
    assert (out / "incidents.jsonl").exists()

    hits = do_search(out, "proof bundles", limit=10)
    assert hits
    assert any("Proof Bundles" in h.artifact.get("title", "") for h in hits)
