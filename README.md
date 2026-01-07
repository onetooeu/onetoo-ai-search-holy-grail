# ONETOO AI Search — Holy Grail (Trust‑First, Free‑Forever)

**Status:** reference implementation (1.0.0 sealed) (production-minded, minimal dependencies)  
**License:** MIT (everything free, forever)  
**Core idea:** search results are **proof bundles** (hash + signatures + manifest refs), not “just links”.

This repository provides a complete, local-first implementation of:

- A **signed, append‑only** search index format (JSONL + deterministic token index)
- A **pure‑Python search engine** (BM25-ish scoring, deterministic)
- A **publisher ingestion pipeline** (TFWS v2‑style `.well-known` discovery, pluggable verification)
- A **read‑only HTTP API** (FastAPI) + a **static export** mode (serve from any static host)
- **Reproducible builds** + tests + release sealing checklist

> ONETOO principle: **No accounts, no API keys, no paywalls, no hidden tier.**
> If a feature would require monetization or central control, it is rejected.

---

## Repository layout

- `spec/` — index format specification and invariants (the “physics”)
- `src/onetoo_search/` — library (ingest, verify, index, search)
- `apps/api/` — optional HTTP API (FastAPI)
- `apps/cli/` — command line tools
- `data/sample/` — sample publishers + sample artifacts
- `tests/` — unit + integration tests
- `.github/workflows/` — CI (lint, tests, build, reproducible zip)

---

## Quick start (local)

### 1) Create a virtualenv & install

```bash
python -m venv .venv
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Linux/macOS
source .venv/bin/activate

pip install -U pip
pip install -e ".[api]"
```

### 2) Build a demo index

```bash
python -m onetoo_search.cli build-index \
  --publishers data/sample/publishers.json \
  --out build/index
```

### 3) Search locally

```bash
python -m onetoo_search.cli search \
  --index build/index \
  --query "trust first web standard"
```

### 4) Run the API (optional)

```bash
uvicorn apps.api.app:app --reload --port 8787
# then:
curl -s http://127.0.0.1:8787/v1/status | python -m json.tool
curl -s -X POST http://127.0.0.1:8787/v1/search -H "Content-Type: application/json" \
  -d '{"query":"trust first web standard","limit":10}' | python -m json.tool
```

---

## The output: proof bundles

Every result returns:

- `artifact.hash.sha256`
- `artifact.signatures[]` (pluggable verifiers)
- `publisher.manifest_url`
- `publisher.keys_url` (key history if available)
- `trust.profile` (Core / Verified / Archival)
- `trust.signals[]` and `trust.score` (deterministic)

---

## Philosophy

- **Search is not truth.** Search is a *map of signed, versioned artifacts*.
- **No central authority.** ONETOO publishes rules + artifacts; anyone can mirror.
- **Append-only.** We never “delete history”, we publish new versions and incidents.

See: `spec/INDEX_FORMAT.md` and `spec/TRUST_INVARIANTS.md`.

---

## Release sealing (decade mode)

Use `docs/RELEASE_SEALING.md`.




## Real-world workflow: index onetoo.eu `.well-known` locally

This project can generate an ingestion bundle (manifest + publishers.json) from any local directory (e.g. an exported `.well-known`).

Example (Windows Git Bash):

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -U pip
pip install -e ".[dev]"

# Generate manifest bundle from a local directory
python -m onetoo_search.cli make-manifest \
  --src "C:/Users/TV/Downloads/onetoo-eu-production-noredirect-prettyurls-2025-12-21/.well-known" \
  --out data/real \
  --publisher onetoo.eu \
  --tags "onetoo.eu,.well-known" \
  --ext ".json,.minisig,.sha256,.zip,.pub"

# Build an index from that bundle and search it
python -m onetoo_search.cli build-index --publishers data/real/publishers.json --out build/real --seal
python -m onetoo_search.cli search --index build/real --query "ai-trust-hub" --limit 10
```
