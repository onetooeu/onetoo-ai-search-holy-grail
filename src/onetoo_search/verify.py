from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
from urllib.request import urlopen, Request

from .models import Publisher


def _fetch(url: str, timeout_s: int = 20) -> bytes:
    req = Request(url, headers={"User-Agent": "ONETOO-AI-Search/1.0"})
    with urlopen(req, timeout=timeout_s) as r:
        return r.read()


def verify_minisign(
    content_bytes: bytes,
    signature_bytes: bytes,
    public_key_bytes: bytes,
) -> Optional[bool]:
    """Verify minisign signature using the `minisign` CLI if present.

    Returns:
      True  -> verified OK
      False -> verified failed
      None  -> verification unavailable (no minisign binary / runtime error)
    """
    minisign = shutil.which("minisign")
    if not minisign:
        return None

    try:
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            msg = tdp / "msg.bin"
            sig = tdp / "msg.minisig"
            pub = tdp / "minisign.pub"
            msg.write_bytes(content_bytes)
            sig.write_bytes(signature_bytes)
            pub.write_bytes(public_key_bytes)

            proc = subprocess.run(
                [minisign, "-Vm", str(msg), "-p", str(pub)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            return proc.returncode == 0
    except Exception:
        return None


def verify_minisign_url(content_bytes: bytes, sig_url: str, publisher: Publisher) -> Optional[bool]:
    """Fetch signature + publisher public key (if configured) and verify."""
    if not publisher.keys_url:
        return None
    try:
        key_data = _fetch(publisher.keys_url)
        sig_data = _fetch(sig_url)
        return verify_minisign(content_bytes, sig_data, key_data)
    except Exception:
        return None
