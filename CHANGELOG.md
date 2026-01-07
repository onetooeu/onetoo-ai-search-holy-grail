## 1.0.7 (2026-01-07)

- New: `make-manifest` CLI command to generate a TFWS-style manifest + publishers registry from a directory (e.g. `.well-known`).
- New: `onetoo_search.manifest` module with a deterministic, cross-platform manifest builder.
- Compat: accept both `tags` and `tag_list` keyword args; keep legacy `write_manifest_bundle(...)` call shape for older scripts.
- Tests: add coverage for manifest CLI -> build-index pipeline.

## 1.0.6 (2026-01-07)


## 1.0.5
- Fix pytest collection on Windows (tests package + absolute imports)
- Add missing data_file helper in conftest
- Fix deterministic build test (remove placeholder)

- Fix: robust __version__ resolution in CLI.
- Fix: align package __version__ with pyproject.
- Tests: add manifest-format, version-meta, file-url normalization, and determinism coverage.

## [1.0.2] - 2026-01-07
- Fix: ingest accepts directory-style manifests (url/text/hash/signatures) and TFWS-style manifests.
- Fix: build metadata version now reflects package version.
- Add: run_local.py wrapper to run CLI without editable install.

# Changelog

## 1.0.4
- Fix Windows file:// URI normalization (file://C:/ and file:////C:/ variants)
- Make tests independent of current working directory (use repo-root paths)
- Ship ZIP with project root at archive root (no extra nesting)


## 1.0.1 — Windows + registry hardening

- Fix: support Windows `file:///C:/...` paths (Git Bash friendly)
- Improve: accept both publishers registry formats: `[...]` and `{ "publishers": [...] }`

## 1.0.0 — Holy Grail Full House

- Completed TFWS-style ingestion pipeline (http(s)+file)
- Deterministic index format + integrity head
- Accepted set + incident log (read-only reference)
- Seal command (SHA256SUMS, optional minisign)
- CLI + API hardened, versions aligned
- Expanded tests

## 0.1.0 — Prototype

- Initial proof-bundle search prototype
