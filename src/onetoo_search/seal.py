from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path
from typing import List, Tuple


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def _list_files(index_dir: Path) -> List[Path]:
    # deterministic ordering; exclude seal outputs themselves
    files = []
    for p in index_dir.rglob("*"):
        if p.is_dir():
            continue
        rel = p.relative_to(index_dir).as_posix()
        if rel in ("SHA256SUMS", "SHA256SUMS.minisig"):
            continue
        files.append(p)
    files.sort(key=lambda x: x.relative_to(index_dir).as_posix())
    return files


def write_sha256sums(index_dir: Path) -> Path:
    out = index_dir / "SHA256SUMS"
    lines: List[str] = []
    for p in _list_files(index_dir):
        rel = p.relative_to(index_dir).as_posix()
        lines.append(f"{_sha256_file(p)}  {rel}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def minisign_sign(path: Path, secret_key_path: Path) -> Path:
    minisign = shutil.which("minisign")
    if not minisign:
        raise RuntimeError("minisign not found in PATH")
    sig_path = path.with_suffix(path.suffix + ".minisig")
    proc = subprocess.run([minisign, "-Sm", str(path), "-s", str(secret_key_path)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"minisign signing failed: {proc.stderr.strip()}")
    if not sig_path.exists():
        # minisign writes <file>.minisig
        raise RuntimeError("signature file was not created")
    return sig_path


def seal_index_dir(index_dir: Path, secret_key_path: Path | None = None) -> Tuple[Path, Path | None]:
    """Create SHA256SUMS and optionally SHA256SUMS.minisig."""
    sums = write_sha256sums(index_dir)
    sig = None
    if secret_key_path:
        sig = minisign_sign(sums, secret_key_path)
    else:
        # opportunistic: sign if env var points to key
        env = (Path(str(Path.cwd() / ".well-known/minisign.key"))
               if (Path.cwd() / ".well-known/minisign.key").exists() else None)
        # do nothing by default (free-forever reference; keys stay offline)
        sig = None
    return sums, sig
