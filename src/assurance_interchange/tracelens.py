"""TraceLens ESB adapter. Native verification is always delegated to TraceLens."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from assurance_interchange.validator import ContractError, schema_root, validate_document


def _require_supported_manifest_version(manifest: dict[str, Any]) -> None:
    if manifest["bundle_version"] != "1":
        raise ContractError(
            "unsupported TraceLens bundle version for the v1 manifest binding: "
            f"{manifest['bundle_version']}"
        )


def verify_and_bind_esb(path: str | Path) -> dict[str, Any]:
    """Verify an ESB with TraceLens and return a validated, non-mutating AIC binding."""

    try:
        from google.protobuf.json_format import MessageToDict
        from tracelens_core import canonical
        from tracelens_core.generated.tlp.v2 import tlp_pb2
        from tracelens_sandbox.bundle import BundleReader
    except ImportError as exc:
        raise RuntimeError(
            "TraceLens packages are required; run this adapter with the TraceLens environment"
        ) from exc

    esb_path = Path(path)
    raw = esb_path.read_bytes()
    with BundleReader(esb_path) as reader:
        manifest = MessageToDict(reader.manifest, preserving_proto_field_name=True)
        # Construction of BundleReader has already verified the signature, TTL, and content index.
        # Bind the linked v1 descriptor only to an artifact that actually declares that version.
        _require_supported_manifest_version(manifest)
        manifest_bytes = canonical.canonicalize(manifest)
        scope_value = {
            "source_project": manifest["source_project"],
            "source_env": manifest["source_env"],
        }
        scope_digest = hashlib.sha256(
            b"aic-tracelens-project-environment-scope-v1\x00"
            + canonical.canonicalize(scope_value)
        ).hexdigest()
        scope_schema = schema_root() / "tracelens-project-environment-scope.schema.json"
        manifest_schema = tlp_pb2.BundleManifest.DESCRIPTOR.file.serialized_pb
        binding = {
            "binding_version": "0.1",
            "artifact_ref": {
                "ref_version": "0.1",
                "authority_uri": "urn:tracelens",
                "kind_uri": "urn:tracelens:artifact:execution-snapshot-bundle:v1",
                "native_id": manifest["trace_id"],
                "schema": {
                    "uri": "urn:tracelens:schema:bundle-manifest:v1",
                    "version": manifest["bundle_version"],
                    "digest_profile": "sha256-protobuf-file-descriptor-v1",
                    "digest": hashlib.sha256(manifest_schema).hexdigest(),
                },
                "content": {
                    "digest": hashlib.sha256(raw).hexdigest(),
                    "digest_profile": "sha256-raw-bytes-v1",
                    "media_type": "application/vnd.tracelens.esb+zip",
                    "size_bytes": len(raw),
                },
                "scope_ref": {
                    "authority_uri": "urn:tracelens",
                    "scope_type_uri": "urn:aic:adapter:tracelens:scope:project-environment:v1",
                    "schema_ref": {
                        "uri": "https://assurance-interchange.dev/schema/v0.1/tracelens-project-environment-scope.schema.json",
                        "version": "1",
                        "digest_profile": "sha256-raw-bytes-v1",
                        "digest": hashlib.sha256(scope_schema.read_bytes()).hexdigest(),
                    },
                    "scope_digest": scope_digest,
                },
            },
            "native_verification": {
                "verifier_uri": "urn:tracelens:verifier:esb:v1",
                "bundle_version": manifest["bundle_version"],
                "trace_id": manifest["trace_id"],
                "manifest_digest_profile": "sha256-rfc8785-json-v1",
                "manifest_digest": hashlib.sha256(manifest_bytes).hexdigest(),
                "signature_valid": True,
                "content_index_valid": True,
                "ttl_valid": True,
            },
            "wrapped_without_mutation": True,
        }
    validate_document(binding, "tracelens-esb-binding")
    return binding
