import hashlib
import os
from pathlib import Path

import pytest

from assurance_interchange.tracelens import _require_supported_manifest_version, verify_and_bind_esb
from assurance_interchange.validator import ContractError


def test_manifest_version_must_match_bound_schema() -> None:
    with pytest.raises(ContractError, match="unsupported TraceLens bundle version"):
        _require_supported_manifest_version({"bundle_version": "2"})


def test_real_tracelens_esb_is_verified_without_mutation() -> None:
    raw_path = os.environ.get("AIC_TRACELENS_ESB")
    if not raw_path:
        pytest.skip("set AIC_TRACELENS_ESB when running in the TraceLens environment")
    path = Path(raw_path)
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    binding = verify_and_bind_esb(path)
    after = hashlib.sha256(path.read_bytes()).hexdigest()
    assert binding["artifact_ref"]["content"]["digest"] == before == after
    assert (
        binding["artifact_ref"]["schema"]["digest"]
        != binding["native_verification"]["manifest_digest"]
    )
    assert "artifact_revision" not in binding["artifact_ref"]
    assert binding["wrapped_without_mutation"] is True
    assert binding["native_verification"]["signature_valid"] is True
