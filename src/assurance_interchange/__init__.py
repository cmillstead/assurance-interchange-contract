"""Assurance Interchange Contract v0.1 reference validator."""

from assurance_interchange.canonical import canonical_bytes, digest
from assurance_interchange.validator import ContractError, validate_document

__all__ = ["ContractError", "canonical_bytes", "digest", "validate_document"]
__version__ = "0.1.0"
