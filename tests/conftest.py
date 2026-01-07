import sys
from pathlib import Path

# Ensure src/ is importable when running tests without installation.
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def data_file(*parts: str) -> Path:
    """Return a path inside the repo (root-relative)."""
    return ROOT.joinpath(*parts)
