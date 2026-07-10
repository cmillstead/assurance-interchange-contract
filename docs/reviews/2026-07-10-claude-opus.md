# Claude Opus frontier review — 2026-07-10

## Review boundary

Claude Opus reviewed the public, source-only snapshot at commit `1be74a3` in
`cmillstead/aic-frontier-review-temp`. The review was split into bounded passes over the reference
validator, schemas, CLI/fixtures/tests, normative contract, TraceLens adapter, and participant
adoption boundaries. No local model or same-model reviewer was substituted.

This record classifies every substantive finding. Accepted findings were fixed before the
canonical repositories were committed.

## Accepted and fixed

| Finding | Resolution |
|---|---|
| Date-time checker accepted non-RFC 3339 forms and globally replaced `Z`. | Added a strict RFC 3339 parser and a negative timestamp fixture in both implementations. |
| Default `aic conformance` silently skipped receipt-admission vectors without supplied profiles. | Added immutable golden profiles for all participants; live profiles override them. Missing vector consumers now fail. |
| Receipt-admission tests had no vector-driven positive path. | Tests now execute every positive and negative admission vector through `admit_receipt`. |
| Invalid fixtures could pass by failing for an unintended reason. | Each negative fixture now declares and verifies its expected error substring. |
| The published K0 corpus was narrower than the broader Phase 0 suite and completion wording. | The contract, README, and adoption schema now define K0 PASS as corpus-specific and insufficient for Phase 0 completion. |
| `DECLARED` requirements versus `DECLARED_ONLY` assessments lacked an explicit mapping. | Documented the deliberate vocabulary distinction and total comparison order. |
| Advisory references omitted authorization from the forbidden uses. | Added authorization explicitly. |
| Governor required a VERIFIED TraceLens replay receipt while TraceLens marked the producer only `SPECIFIED`. | Made the dependency optional until a qualifying producer is implemented. |
| TraceLens bundle version and the locally linked v1 descriptor could be paired without an explicit equality check. | The adapter now rejects any declared bundle version other than `1`, with a direct unit test. |

## Rejected with evidence

| Finding | Rationale |
|---|---|
| Semantic checks could raise unhandled `KeyError`. | JSON Schema validation always precedes semantic checks; all accessed fields are recursively required, and rank maps cover the schema enums. |
| Requirement `DECLARED` and assessment `DECLARED_ONLY` were an enum defect. | They represent different concepts by design. The missing documentation was fixed instead. |
| Optional attestation expiry was unsafe. | Expiry is intentionally consumer-policy-controlled; freshness, maximum age, rotation, and revocation are separate admissibility checks. |
| Envelopes lacked an embedded integrity binding. | AIC deliberately uses detached attestations over canonical envelope digests to avoid self-hash cycles. |
| `VERIFIED` plus `UNSUPPORTED` was incoherent. | Assurance describes assessment quality; availability describes the result. A verified unsupported capability is meaningful, while COMPLETE already requires SUPPORTED. |
| TraceLens verification booleans were fabricated because the adapter did not call `reader.verify()`. | TraceLens has no such method: `BundleReader.__init__` verifies Ed25519 signature, TTL, and every content-index member and raises on failure before the adapter can emit a binding. |
| The canonical JSON manifest digest was a lossy substitute for the signed object. | TraceLens itself signs the same `MessageToDict` RFC 8785 representation without the signature field. The AIC digest profile explicitly names canonical JSON; it does not claim raw protobuf bytes. |
| The adapter lacked native-verification negative tests. | The claim depended on the incorrect assumption above. TraceLens's native suite exercises fail-closed construction; the adapter cannot emit after constructor failure. The accepted version-binding path received its own negative test. |

## Verification required after fixes

- neutral reference tests and lint;
- default and four-live-profile K0 conformance;
- Architecture Genome independent K0 verifier and full test suite;
- TraceLens native bundle verification tests;
- real signed ESB adapter test with before/after raw archive digest equality;
- final scoped diff and whitespace review in every repository.
