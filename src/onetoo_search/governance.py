from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from .models import ArtifactRecord


def append_jsonl(path: Path, obj: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n")


def iter_jsonl(path: Path) -> Iterable[Dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def build_accepted_set(records: List[ArtifactRecord]) -> List[ArtifactRecord]:
    """Deterministic accepted set policy for 1.0.0:

    - Always accept Core/Verified/Archival artifacts (no gatekeeping),
      BUT profile is computed from evidence:
        - Verified/Archival requires signature_verified True
    - Consumers may filter by profile.
    """
    # In this reference implementation, 'accepted' == 'indexed'. The protection is in the proof bundle.
    return sorted(records, key=lambda r: r.id)


def write_accepted_jsonl(records: List[ArtifactRecord], out_dir: Path) -> Path:
    p = out_dir / "accepted.jsonl"
    with p.open("w", encoding="utf-8") as f:
        for r in build_accepted_set(records):
            f.write(json.dumps(r.to_dict(), ensure_ascii=False, sort_keys=True) + "\n")
    return p


def write_incident_log(out_dir: Path, incidents: Optional[List[Dict]] = None) -> Path:
    """Write incident log (append-only in real deployments)."""
    p = out_dir / "incidents.jsonl"
    if incidents is None:
        incidents = []
    with p.open("w", encoding="utf-8") as f:
        for it in incidents:
            f.write(json.dumps(it, ensure_ascii=False, sort_keys=True) + "\n")
    return p
