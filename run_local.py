#!/usr/bin/env python
"""Run ONETOO AI Search commands without installing the package.

This is a convenience wrapper for Windows/Git Bash workflows where venv activation
or editable installs might be skipped by accident.

Usage:
  python run_local.py build-index --publishers data/real/publishers.real.json --out build/real --seal
  python run_local.py search --index build/real --query "ai-trust-hub" --limit 10
  python run_local.py status --index build/real
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from onetoo_search.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
