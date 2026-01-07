from __future__ import annotations
import hashlib
import re
from dataclasses import dataclass
from typing import Iterable, List

TOKEN_RE = re.compile(r"[a-z0-9]{2,}", re.IGNORECASE)

def sha256_bytes(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()

def tokenize(text: str) -> List[str]:
    # deterministic, language-agnostic, minimal
    if not text:
        return []
    return [m.group(0).lower() for m in TOKEN_RE.finditer(text)]

@dataclass(frozen=True)
class BuildInfo:
    tool: str
    version: str
