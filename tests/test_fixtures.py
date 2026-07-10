import pytest

from assurance_interchange.validator import ContractError, contract_root, load_json, validate_file


def test_fixture_manifest() -> None:
    root = contract_root() / "fixtures" / "v0.1"
    for case in load_json(root / "manifest.json")["cases"]:
        path = root / case["path"]
        if case["valid"]:
            validate_file(path, case["schema"])
        else:
            with pytest.raises(ContractError) as error:
                validate_file(path, case["schema"])
            assert case["expected_error"] in str(error.value)
