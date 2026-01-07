from __future__ import annotations

from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from onetoo_search.index import load_meta
from onetoo_search.search import search as do_search

INDEX_DIR = Path(__file__).resolve().parents[2] / "build" / "index"

app = FastAPI(
    title="ONETOO AI Search (Holy Grail)",
    version="1.0.0",
    description="Trust‑First search: results include proof bundles; free forever.",
)


class SearchReq(BaseModel):
    query: str = Field(..., description="Search query")
    limit: int = Field(10, ge=1, le=100, description="Max results")
    profiles: str = Field("", description="Comma-separated profiles filter (Core,Verified,Archival)")


@app.get("/v1/status")
def status():
    if not (INDEX_DIR / "meta.json").exists():
        return {"status": "no-index", "hint": "Build index into build/index first."}
    return {"status": "ok", "index": load_meta(INDEX_DIR)}


@app.post("/v1/search")
def search(req: SearchReq):
    if not (INDEX_DIR / "meta.json").exists():
        raise HTTPException(status_code=400, detail="Index not found. Build index first.")

    profiles = [p.strip() for p in (req.profiles or "").split(",") if p.strip()] or None
    hits = do_search(INDEX_DIR, req.query, limit=req.limit, profiles=profiles)

    results = []
    for i, h in enumerate(hits, start=1):
        a = h.artifact
        results.append({
            "rank": i,
            "score": h.score,
            "artifact_id": a["id"],
            "title": a.get("title"),
            "source_url": a.get("source_url"),
            "publisher_id": (a.get("publisher") or {}).get("id"),
            "profile": (a.get("trust") or {}).get("profile"),
            "trust": a.get("trust") or {},
            "proof": {
                "sha256": ((a.get("artifact") or {}).get("sha256")),
                "signatures": ((a.get("artifact") or {}).get("signatures") or []),
                "manifest_ref": ((a.get("publisher") or {}).get("manifest_url")),
                "keys_ref": ((a.get("publisher") or {}).get("keys_url")),
            }
        })
    return {"query": req.query, "returned": len(results), "results": results}
