from __future__ import annotations

import os
from pathlib import Path

import pytest

from onetoo_search.ingest import fetch_url


@pytest.mark.skipif(os.name != "nt", reason="Windows path normalization only")
def test_fetch_url_accepts_windows_file_variants(tmp_path: Path):
    p = tmp_path / "x.json"
    p.write_text('{"ok": true}', encoding="utf-8")
    # canonical file URI
    uri = p.resolve().as_uri()  # file:///C:/...
    # variants that sometimes occur
    variants = [
        uri,
        uri.replace("file:///", "file://"),     # file://C:/...
        uri.replace("file:///", "file:////"),   # file:////C:/...
        "file:///" + str(p).replace("\\", "/"),  # file:///C:/.../x.json
    ]

    expected = p.read_bytes()
    for u in variants:
        r = fetch_url(u)
        assert r.status == 200
        assert r.body == expected
