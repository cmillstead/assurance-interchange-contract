import json

from assurance_interchange.canonical import canonical_bytes, digest
from assurance_interchange.validator import contract_root


def test_golden_vectors() -> None:
    vectors = json.loads(
        (contract_root() / "vectors" / "v0.1" / "canonicalization.json").read_text()
    )["vectors"]
    for vector in vectors:
        assert canonical_bytes(vector["value"]).decode() == vector["canonical_utf8"]
        assert digest(vector["value"], domain=vector["domain"]) == vector["digest"]


def test_domain_separation() -> None:
    value = {"same": "bytes"}
    assert digest(value, domain="envelope") != digest(value, domain="receipt")
