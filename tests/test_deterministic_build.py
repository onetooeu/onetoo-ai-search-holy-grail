from __future__ import annotations

import json
from pathlib import Path

from tests.conftest import data_file
from onetoo_search.ingest import build_records_from_publishers
from onetoo_search.index import build_index


def test_build_is_deterministic_for_same_inputs(tmp_path: Path):
    publishers = data_file("data", "sample", "publishers.json")
    records = build_records_from_publishers(publishers, verify=False)

    out1 = tmp_path / "i1"
    out2 = tmp_path / "i2"

    meta = {
        "created_utc": "2026-01-07T00:00:00Z",
        "tool": "onetoo-ai-search",
        "version": "test",
        "notes": "deterministic-test",
    }

    h1 = build_index(records, out1, build_meta=meta)
    h2 = build_index(records, out2, build_meta=meta)

    assert h1["head_sha256"] == h2["head_sha256"]

    a1 = (out1 / "artifacts.jsonl").read_bytes()
    a2 = (out2 / "artifacts.jsonl").read_bytes()
    assert a1 == a2

    m1 = json.loads((out1 / "meta.json").read_text(encoding="utf-8"))
    m2 = json.loads((out2 / "meta.json").read_text(encoding="utf-8"))
    assert m1["artifacts"]["sha256"] == m2["artifacts"]["sha256"]
