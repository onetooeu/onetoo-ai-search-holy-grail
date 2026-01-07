from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from .util import tokenize
from .index import iter_artifacts, load_postings


@dataclass
class SearchHit:
    id: str
    score: float
    artifact: Dict


def search(index_dir: Path, query: str, limit: int = 10, profiles: Optional[List[str]] = None) -> List[SearchHit]:
    """Deterministic BM25-ish ranking over the local index."""
    limit = max(1, int(limit))
    q_tokens = tokenize(query or "")
    if not q_tokens:
        return []

    # load artifacts into memory (reference impl). For huge indexes, stream + partial materialization.
    by_id: Dict[str, Dict] = {}
    doc_len: Dict[str, int] = {}
    # doc_len from file for determinism
    try:
        import json
        doc_len = json.loads((index_dir / "doc_len.json").read_text(encoding="utf-8"))
    except Exception:
        doc_len = {}

    for art in iter_artifacts(index_dir):
        if profiles:
            prof = (art.get("trust") or {}).get("profile")
            if prof not in profiles:
                continue
        by_id[art["id"]] = art

    N = len(by_id) or 1
    avgdl = (sum(doc_len.get(i, 0) for i in by_id.keys()) / N) if N else 1.0

    # df map
    try:
        import json
        df = json.loads((index_dir / "df.json").read_text(encoding="utf-8"))
    except Exception:
        df = {}

    k1 = 1.2
    b = 0.75

    candidates: Dict[str, float] = {}

    for tok in q_tokens:
        postings = load_postings(index_dir, tok).get(tok, [])
        if not postings:
            continue
        n = df.get(tok, len(postings)) or 1
        idf = math.log(1 + (N - n + 0.5) / (n + 0.5))
        for doc_id, tf in postings:
            if doc_id not in by_id:
                continue
            dl = doc_len.get(doc_id, 0) or 0
            denom = tf + k1 * (1 - b + b * (dl / (avgdl or 1.0)))
            score = idf * (tf * (k1 + 1) / (denom or 1.0))
            candidates[doc_id] = candidates.get(doc_id, 0.0) + score

    hits: List[SearchHit] = []
    for doc_id, s in candidates.items():
        art = by_id.get(doc_id)
        if not art:
            continue
        hits.append(SearchHit(id=doc_id, score=round(float(s), 6), artifact=art))

    hits.sort(key=lambda h: (-h.score, h.id))
    return hits[:limit]
