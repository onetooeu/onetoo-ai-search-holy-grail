# Trust invariants (non-negotiable)

These constraints define the “physics” of ONETOO AI Search.

## 1) No hidden trust

- A result **must not** be considered “Verified” unless a verifier can produce a positive check.
- If verification is unavailable, status remains `unknown`, not “assumed valid”.

## 2) Proof bundles are first-class

Every artifact must carry:

- content hash
- signature references (or explicit `none`)
- publisher manifest reference

## 3) Append-only history

- Artifacts may be superseded (`version.previous`) but must not be deleted from the index.
- Incidents (retractions, key compromise) are added as new records.

## 4) Deterministic scoring

Trust score is computed deterministically from explicit signals only.

No:
- popularity
- click data
- personalization

## 5) Free forever

The ecosystem must remain usable without accounts, keys, quotas, or payments.

Any feature that requires gatekeeping is out-of-scope.
