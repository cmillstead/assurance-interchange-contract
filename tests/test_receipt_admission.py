import copy

import pytest

from assurance_interchange.validator import (
    ContractError,
    admit_receipt,
    contract_root,
    load_json,
)


def test_receipt_admission_vectors_cover_positive_and_negative_paths() -> None:
    root = contract_root()
    fixture_root = root / "fixtures" / "v0.1"
    receipt_template = load_json(fixture_root / "valid" / "assurance-receipt-header.json")
    profiles = {
        profile["participant_uri"]: profile
        for profile in (
            load_json(path) for path in sorted((fixture_root / "adoptions").glob("*.json"))
        )
    }
    vectors = load_json(root / "vectors" / "v0.1" / "receipt-admission.json")

    assert {case["admitted"] for case in vectors["cases"]} == {True, False}
    for case in vectors["cases"]:
        receipt = copy.deepcopy(receipt_template)
        receipt["receipt_profile_uri"] = case["receipt_profile_uri"]
        if case["admitted"]:
            admit_receipt(receipt, profiles[case["consumer_uri"]])
        else:
            with pytest.raises(ContractError, match="not accepted"):
                admit_receipt(receipt, profiles[case["consumer_uri"]])
