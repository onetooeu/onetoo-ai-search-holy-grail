from onetoo_search.verify import verify_minisign
import shutil

def test_verify_minisign_returns_none_when_missing(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda x: None)
    assert verify_minisign(b"msg", b"sig", b"pub") is None
