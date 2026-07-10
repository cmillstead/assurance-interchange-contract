"""Schema loading, structural validation, and small cross-field K0 checks."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError
from referencing import Registry, Resource

SCHEMA_NAMES = {
    "artifact-ref": "artifact-ref.schema.json",
    "assurance-envelope": "assurance-envelope.schema.json",
    "typed-reference": "typed-reference.schema.json",
    "capability-assessment": "capability-assessment.schema.json",
    "capability-receipt": "capability-receipt.schema.json",
    "assurance-receipt-header": "assurance-receipt-header.schema.json",
    "attestation": "attestation.schema.json",
    "conversion-receipt": "conversion-receipt.schema.json",
    "adoption-profile": "adoption-profile.schema.json",
    "tracelens-esb-binding": "tracelens-esb-binding.schema.json",
}

_ASSURANCE_RANK = {"DECLARED_ONLY": 0, "EXERCISED": 1, "VERIFIED": 2}
_REQUIRED_RANK = {"DECLARED": 0, "EXERCISED": 1, "VERIFIED": 2}
_URI_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:[^\s]+$")
_RFC3339_RE = re.compile(
    r"^(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})[Tt]"
    r"(?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2})"
    r"(?:\.\d+)?(?:[Zz]|(?P<offset_sign>[+-])(?P<offset_hour>\d{2}):"
    r"(?P<offset_minute>\d{2}))$"
)


def _is_uri(value: object) -> bool:
    return not isinstance(value, str) or _URI_RE.fullmatch(value) is not None


def _is_datetime(value: object) -> bool:
    if not isinstance(value, str):
        return True
    match = _RFC3339_RE.fullmatch(value)
    if match is None:
        return False
    try:
        date(int(match["year"]), int(match["month"]), int(match["day"]))
    except ValueError:
        return False
    if int(match["hour"]) > 23 or int(match["minute"]) > 59:
        return False
    # RFC 3339 permits second 60 for an inserted leap second.
    if int(match["second"]) > 60:
        return False
    if match["offset_hour"] is not None:
        if int(match["offset_hour"]) > 23 or int(match["offset_minute"]) > 59:
            return False
    return True


_FORMAT_CHECKER = FormatChecker()
_FORMAT_CHECKER.checks("uri")(_is_uri)
_FORMAT_CHECKER.checks("date-time")(_is_datetime)


class ContractError(ValueError):
    """A document is structurally valid JSON but violates an AIC K0 rule."""


def contract_root() -> Path:
    return Path(__file__).resolve().parents[2]


def schema_root() -> Path:
    return contract_root() / "schemas" / "v0.1"


def _load_schemas() -> tuple[dict[str, dict[str, Any]], Registry]:
    schemas: dict[str, dict[str, Any]] = {}
    registry = Registry()
    for path in sorted(schema_root().glob("*.schema.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        schemas[path.name] = schema
        registry = registry.with_resource(schema["$id"], Resource.from_contents(schema))
    return schemas, registry


def validate_document(document: Any, schema_name: str) -> None:
    """Validate one document and enforce K0 rules not expressible in JSON Schema."""

    if schema_name not in SCHEMA_NAMES:
        raise ContractError(f"unknown schema name: {schema_name}")
    schemas, registry = _load_schemas()
    validator = Draft202012Validator(
        schemas[SCHEMA_NAMES[schema_name]],
        registry=registry,
        format_checker=_FORMAT_CHECKER,
    )
    try:
        validator.validate(document)
    except ValidationError as exc:
        location = "/".join(str(part) for part in exc.absolute_path) or "<root>"
        raise ContractError(f"{location}: {exc.message}") from exc
    _semantic_checks(document, schema_name)


def _semantic_checks(document: dict[str, Any], schema_name: str) -> None:
    if schema_name == "assurance-receipt-header":
        subject_scope = document["certified_subject_ref"]["scope_ref"]
        if subject_scope != document["scope_ref"]:
            raise ContractError("certified subject and receipt scopes differ")
        result_scope = document["operation_result_ref"]["scope_ref"]
        if result_scope != document["scope_ref"]:
            raise ContractError("operation result and receipt scopes differ")
    elif schema_name == "capability-receipt":
        assessments = document["assessments"]
        for index, assessment in enumerate(assessments):
            actual = _ASSURANCE_RANK[assessment["assurance"]]
            required = _REQUIRED_RANK[assessment["required_assurance"]]
            if actual < required and document["result"] == "COMPLETE":
                raise ContractError(
                    f"assessments/{index}: declared assurance cannot satisfy a COMPLETE result"
                )
            if assessment["availability"] != "SUPPORTED" and document["result"] == "COMPLETE":
                raise ContractError(
                    f"assessments/{index}: unavailable capability cannot satisfy a COMPLETE result"
                )
    elif schema_name == "adoption-profile":
        accepted = [item["profile_uri"] for item in document["accepts_receipts"]]
        if len(accepted) != len(set(accepted)):
            raise ContractError("duplicate accepted receipt profile")
        produced = [item["kind_uri"] for item in document["produces"]]
        if len(produced) != len(set(produced)):
            raise ContractError("duplicate produced artifact kind")
    elif schema_name == "tracelens-esb-binding":
        artifact = document["artifact_ref"]
        native = document["native_verification"]
        if artifact["authority_uri"] != "urn:tracelens":
            raise ContractError("TraceLens binding has the wrong artifact authority")
        if artifact["kind_uri"] != "urn:tracelens:artifact:execution-snapshot-bundle:v1":
            raise ContractError("TraceLens binding has the wrong artifact kind")
        if artifact.get("native_id") != native["trace_id"]:
            raise ContractError("TraceLens artifact native ID and verified trace ID differ")
        if artifact["content"]["digest_profile"] != "sha256-raw-bytes-v1":
            raise ContractError("TraceLens ESB content digest must name the raw archive bytes")


def load_json(path: str | Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractError(f"cannot read JSON from {path}: {exc}") from exc


def validate_file(path: str | Path, schema_name: str) -> None:
    validate_document(load_json(path), schema_name)


def admit_receipt(receipt: dict[str, Any], adoption: dict[str, Any]) -> None:
    """Apply a consumer's explicit receipt-profile allowlist."""

    validate_document(receipt, "assurance-receipt-header")
    validate_document(adoption, "adoption-profile")
    accepted = {item["profile_uri"] for item in adoption["accepts_receipts"]}
    if receipt["receipt_profile_uri"] not in accepted:
        raise ContractError(
            f"receipt profile is not accepted by {adoption['participant_uri']}: "
            f"{receipt['receipt_profile_uri']}"
        )
