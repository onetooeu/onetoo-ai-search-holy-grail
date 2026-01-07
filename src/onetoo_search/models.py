from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class Publisher:
    """A TFWS publisher identity.

    - `id` is the stable publisher identifier (usually a domain).
    - `manifest_url` points to a TFWS trust-manifest (or equivalent).
    - `keys_url` points to a minisign public key file (optional).
    """
    id: str
    manifest_url: str
    keys_url: Optional[str] = None


@dataclass
class SignatureRef:
    """Reference to a signature proof.

    For this 1.0.0 release we support minisign as an *optional* verifier.
    The engine MUST work even if verification is unavailable (no binary).
    """
    type: str = "minisign"
    url: Optional[str] = None          # URL to `.minisig`
    value: Optional[str] = None        # inline signature text (optional)
    verified: Optional[bool] = None    # True/False/None (unknown)


@dataclass(frozen=True)
class ArtifactContent:
    mime: str
    text: str


@dataclass
class ArtifactRecord:
    """The atomic unit of truth in ONETOO AI Search.

    This record is designed to be:
    - append-only (history by `previous`)
    - independently verifiable (hash + signature refs)
    - usable as a proof bundle for AI grounding
    """
    id: str
    source_url: str
    title: str
    publisher: Publisher
    sha256: str
    content: ArtifactContent
    signatures: List[SignatureRef] = field(default_factory=list)

    # Trust layer (deterministic, policy-driven, not opinion-driven)
    profile: str = "Core"
    trust_signals: Dict[str, Any] = field(default_factory=dict)
    trust_score: float = 0.0

    # Timestamps (publisher-supplied or derived)
    published: str = ""
    indexed: str = ""

    # Versioning / history
    publisher_version: str = "v1"
    previous: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_url": self.source_url,
            "title": self.title,
            "publisher": {
                "id": self.publisher.id,
                "manifest_url": self.publisher.manifest_url,
                "keys_url": self.publisher.keys_url,
            },
            "artifact": {
                "sha256": self.sha256,
                "content": {"mime": self.content.mime, "text": self.content.text},
                "signatures": [s.__dict__ for s in self.signatures],
            },
            "trust": {"profile": self.profile, "signals": self.trust_signals, "score": self.trust_score},
            "timestamps": {"published": self.published, "indexed": self.indexed},
            "version": {"publisher_version": self.publisher_version, "previous": self.previous},
        }
