# ONETOO AI Search — Index Format (v1)

This is a **stable** on-disk format designed for:

- Static hosting
- Deterministic builds
- Easy mirroring
- Offline verification

## Directory

```
index/
  meta.json
  artifacts.jsonl
  tokens.json
  postings/
    aa.json
    ab.json
    ...
```

### `meta.json`

Minimal index metadata:

- `format_version`: `"1"`
- `created_utc`: ISO8601
- `build`: deterministic build info (tool version, git commit if available)
- `artifact_count`
- `token_count`

### `artifacts.jsonl`

One JSON object per line:

```json
{
  "id": "sha256:....",
  "url": "https://example.org/doc",
  "title": "Document title",
  "language": "en",
  "publisher": {
    "id": "example.org",
    "manifest_url": "https://example.org/.well-known/trust-manifest.json",
    "keys_url": "https://example.org/.well-known/key-history.json"
  },
  "artifact": {
    "sha256": "....",
    "content": {
      "mime": "text/plain",
      "text": "..."
    },
    "signatures": [
      {"type":"minisign","url":"https://example.org/doc.minisig","verified": null}
    ]
  },
  "trust": {
    "profile": "Core|Verified|Archival",
    "signals": [],
    "score": 0.0
  },
  "timestamps": {
    "published": "2026-01-01T00:00:00Z",
    "indexed": "2026-01-07T00:00:00Z"
  },
  "version": {
    "publisher_version": "v1",
    "previous": null
  }
}
```

### `tokens.json`

A list of all tokens sorted ascending:

```json
["ai","archival","trust","web",...]
```

### `postings/*.json`

Each file stores postings for tokens with a given prefix to keep files small.

Example `postings/tr.json`:

```json
{
  "trust": [["sha256:abc...", 3], ["sha256:def...", 1]],
  "true": [["sha256:xyz...", 2]]
}
```

The integer is raw term frequency.

## Invariants

- `artifacts.jsonl` ordering is deterministic:
  1) by publisher id, 2) by url, 3) by sha256
- `tokens.json` is sorted and unique
- postings are consistent with token list

See `spec/TRUST_INVARIANTS.md`.


## Governance adjunct files (reference, optional)

```
index/
  accepted.jsonl      # deterministic accepted set (currently == artifacts.jsonl but explicit)
  incidents.jsonl     # append-only incident/retraction notes
  SHA256SUMS          # sealing manifest
  SHA256SUMS.minisig  # optional minisign signature
```

- These files are **not required** for searching, but are part of the "Holy Grail" archival package.
- `accepted.jsonl` exists so downstream mirrors can choose to consume only accepted records, without interpreting policy.
