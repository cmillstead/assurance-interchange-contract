# Assurance Interchange Contract

This repository is the neutral, contract-only home of Assurance Interchange Contract (AIC) v0.1.
It lets TraceLens, Architecture Genome, Agent Lifespan Lab, and Incident-to-Policy Governor exchange
exact artifact references and assurance metadata without sharing a database, runtime, deployment,
or domain authority.

`CONTRACT.md` is normative. `schemas/`, `fixtures/`, and `vectors/` are the executable K0 v0.1
subset of the broader Phase 0 program. A K0 PASS means that exact suite and corpus passed; it does
not satisfy the Phase 0 completion gate. The Python package is a development-only reference validator, not an approved product
runtime dependency, network kernel, or source of product semantics. The K1 extraction threshold
remains unmet until two real consumers need the same runtime mechanics.

## Quick start

```bash
python -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/pytest
.venv/bin/aic conformance
```

The default conformance command loads immutable golden adoption profiles for all four participants,
so every receipt-admission vector runs even without live repository paths. Each `--adoption` value
validates and overrides the matching golden profile.

Validate a participant profile or an AIC document:

```bash
aic validate adoption-profile path/to/ASSURANCE_ADOPTION.json
aic validate assurance-envelope path/to/envelope.json
```

Validate a real TraceLens ESB using TraceLens' own verifier, then validate the AIC binding:

```bash
PYTHONPATH=src:../ai-execution-platform/packages/tracelens-core/src:\
../ai-execution-platform/packages/tracelens-sandbox/src \
../ai-execution-platform/.venv/bin/python -m assurance_interchange.cli \
  verify-tracelens ../ai-execution-platform/examples/golden/openai.esb
```

The command never rewrites the ESB. TraceLens remains authoritative for its signature, TTL,
content index, TLP identity, and replay meaning; AIC records the result and exact raw-byte digest.

## Repository adoption

Each participant keeps one `ASSURANCE_ADOPTION.json` at its root. The shared conformance command
can check any number of repositories without importing their code:

```bash
aic conformance \
  --adoption ../ai-execution-platform/ASSURANCE_ADOPTION.json \
  --adoption ../architecture-genome/ASSURANCE_ADOPTION.json \
  --adoption ../agent-lifespan-lab/ASSURANCE_ADOPTION.json \
  --adoption ../incident-to-policy-governor/ASSURANCE_ADOPTION.json
```

An adoption profile declares what a product produces and accepts. It does not grant trust,
authority, or network access. All participants remain usable when this repository is absent.
