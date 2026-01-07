from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple, Any

# Deterministic, conservative scoring.
# This is NOT truth. It is a *risk hint* with explicit, auditable signals.
# ONETOO never claims authority — only publishes evidence.


@dataclass(frozen=True)
class TrustSignal:
    name: str
    weight: float


SIGNALS: Dict[str, TrustSignal] = {
    # Presence / integrity
    "has_manifest": TrustSignal("has_manifest", 0.10),
    "has_hash": TrustSignal("has_hash", 0.20),

    # Cryptographic evidence
    "has_signature_ref": TrustSignal("has_signature_ref", 0.10),
    "signature_verified": TrustSignal("signature_verified", 0.45),

    # Temporal / archival hints (publisher-supplied or derived)
    "has_published_ts": TrustSignal("has_published_ts", 0.05),
    "has_previous": TrustSignal("has_previous", 0.03),
    "archival_claim": TrustSignal("archival_claim", 0.07),
}


def score(signals: Dict[str, Any]) -> float:
    s = 0.0
    for k, v in signals.items():
        if k not in SIGNALS:
            continue
        if v is True:
            s += SIGNALS[k].weight
    # clamp and round
    s = max(0.0, min(1.0, s))
    return round(s, 4)


def profile_from_signals(sig_verified: bool | None, has_archival: bool) -> str:
    if sig_verified is True and has_archival:
        return "Archival"
    if sig_verified is True:
        return "Verified"
    return "Core"


def compute_trust(signals: Dict[str, Any]) -> Tuple[str, float]:
    """Return (profile, score)."""
    sig_verified = signals.get("signature_verified")
    has_archival = bool(signals.get("archival_claim"))
    prof = profile_from_signals(sig_verified, has_archival)
    return prof, score(signals)
