"""Command-line interface for AIC K0 validation."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys

from assurance_interchange.tracelens import verify_and_bind_esb
from assurance_interchange.validator import (
    SCHEMA_NAMES,
    ContractError,
    admit_receipt,
    contract_root,
    load_json,
    validate_file,
)


def _conformance(adoptions: list[str]) -> int:
    root = contract_root()
    fixture_root = root / "fixtures" / "v0.1"
    manifest = load_json(fixture_root / "manifest.json")
    for case in manifest["cases"]:
        path = fixture_root / case["path"]
        if case["valid"]:
            validate_file(path, case["schema"])
            continue
        try:
            validate_file(path, case["schema"])
        except ContractError as exc:
            expected_error = case.get("expected_error")
            if expected_error is None or expected_error in str(exc):
                continue
            raise ContractError(
                f"invalid fixture failed for the wrong reason: {case['path']}: {exc}"
            ) from exc
        raise ContractError(f"invalid fixture was accepted: {case['path']}")

    actual_contract_digest = hashlib.sha256((root / "CONTRACT.md").read_bytes()).hexdigest()
    profiles: dict[str, dict[str, object]] = {}
    for path in sorted((fixture_root / "adoptions").glob("*.json")):
        validate_file(path, "adoption-profile")
        adoption = load_json(path)
        if adoption["contract"]["digest"] != actual_contract_digest:
            raise ContractError(f"contract digest mismatch in golden adoption profile: {path}")
        profiles[adoption["participant_uri"]] = adoption
    for path in adoptions:
        validate_file(path, "adoption-profile")
        adoption = load_json(path)
        if adoption["contract"]["digest"] != actual_contract_digest:
            raise ContractError(f"contract digest mismatch in adoption profile: {path}")
        profiles[adoption["participant_uri"]] = adoption

    admission_vectors = load_json(root / "vectors" / "v0.1" / "receipt-admission.json")
    receipt_template = load_json(fixture_root / "valid" / "assurance-receipt-header.json")
    for case in admission_vectors["cases"]:
        adoption = profiles.get(case["consumer_uri"])
        if adoption is None:
            raise ContractError(f"receipt admission vector has no consumer profile: {case}")
        receipt = copy.deepcopy(receipt_template)
        receipt["receipt_profile_uri"] = case["receipt_profile_uri"]
        try:
            admit_receipt(receipt, adoption)
            actual = True
        except ContractError as exc:
            if "receipt profile is not accepted" not in str(exc):
                raise
            actual = False
        if actual is not case["admitted"]:
            raise ContractError(f"receipt admission vector failed: {case}")
    return len(profiles)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aic")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate")
    validate.add_argument("schema", choices=sorted(SCHEMA_NAMES))
    validate.add_argument("path")
    conform = commands.add_parser("conformance")
    conform.add_argument("--adoption", action="append", default=[])
    trace = commands.add_parser("verify-tracelens")
    trace.add_argument("path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            validate_file(args.path, args.schema)
            print(f"PASS {args.schema}: {args.path}")
        elif args.command == "conformance":
            profile_count = _conformance(args.adoption)
            print(
                f"PASS AIC K0 conformance ({profile_count} participant profiles; "
                f"{len(args.adoption)} live overrides)"
            )
        else:
            print(json.dumps(verify_and_bind_esb(args.path), indent=2, sort_keys=True))
    except (ContractError, RuntimeError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
