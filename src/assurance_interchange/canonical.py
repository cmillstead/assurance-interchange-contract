"""AIC v0.1 canonicalization and domain-separated digest helpers."""

from __future__ import annotations

import hashlib
from typing import Any

import rfc8785

_DOMAINS = {
    "envelope": b"aic-envelope-v1\x00",
    "scope": b"aic-scope-v1\x00",
    "receipt": b"aic-receipt-v1\x00",
    "attestation": b"aic-attestation-v1\x00",
    "conversion": b"aic-conversion-v1\x00",
}


def canonical_bytes(value: Any) -> bytes:
    """Return RFC 8785 canonical JSON bytes."""

    return rfc8785.dumps(value)


def digest(value: Any, *, domain: str) -> str:
    """Return a lowercase SHA-256 hex digest with the AIC v0.1 domain prefix."""

    try:
        prefix = _DOMAINS[domain]
    except KeyError as exc:
        raise ValueError(f"unknown AIC digest domain: {domain}") from exc
    return hashlib.sha256(prefix + canonical_bytes(value)).hexdigest()
