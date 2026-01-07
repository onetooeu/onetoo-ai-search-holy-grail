# Release sealing (decade mode)

This repository is designed to be “sealed” into a stable, reproducible reference release.

## Checklist

1) Tests pass
- `pytest -q`

2) Build demo index
- `python -m onetoo_search.cli build-index --publishers data/sample/publishers.json --out build/index --seal`

3) Smoke search
- `python -m onetoo_search.cli search --index build/index --query "trust first"`

4) Export release zip (deterministic intent)
- Ensure the working tree is clean.
- Create a zip from the repo root, excluding `build/` and `.venv/`.

5) (Optional) Sign artifacts
- Sign the release zip with minisign.
- Publish `minisign.pub` as a trust root.

## Design note

We keep the core engine dependency-free to maximize survivability.
Crypto verification is pluggable; where possible, use `minisign` CLI.



## 1.0.0 invariants

- No accounts, no API keys, no monetization.
- Index integrity is expressed as: meta.json → head_sha256 + SHA256SUMS.
- Minisign signing is optional and MUST remain offline.
