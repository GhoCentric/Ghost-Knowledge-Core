# Research evidence and limitations

Ghost Knowledge Core is a host-controlled, deterministic per-actor knowledge
layer. This index summarizes research, not commercial validation or a claim
that Ghost beats every alternative. Production behavior remains governed by
[`PRODUCT_CONTRACT.txt`](../PRODUCT_CONTRACT.txt).

| Investigation | Finding | Interpretation |
| --- | --- | --- |
| DIY burden and correction parity | The hardened DIY and flattened DIY reached 54/54 substantive current-state correction parity; legacy migration was excluded. | Correction behavior can be reproduced; the flattened candidate was structurally smaller than the full core. Do not treat the size difference as a product advantage. |
| Residual complexity attribution | Persistence/restore accounted for most of the remaining structural difference. | Investigate separable state assurance, not additional NPC behavior. |
| Split-cost validation | Strict validation was separable from normal runtime paths and detected 10/10 injected corruptions missed by shallow restore. | Shallow control was deliberately weak. |
| Credible validator adversarial benchmark | 47/47 corruptions rejected by both semantic validators; basic restore 0/47; all accepted seven valid snapshots. | Detection parity, not a Ghost win. Some mutations are compound; valid corpus is small and agreement is not proof. |

Sources: [roadmap](../docs/ROADMAP.md), [benchmark design](../docs/CREDIBLE_VALIDATOR_ADVERSARIAL_BENCHMARK.md), and checkpoint
[`259a176`](https://github.com/GhoCentric/Ghost-Knowledge-Core/commit/259a1760bebb867e88cfe8306c297c2c9a7d88ba).
The following measurements were reported in the author's Termux v4 run;
they are a transcription of that run, not a new benchmark.

| Selected validator metrics | Ghost strict | Credible |
| --- | ---: | ---: |
| Nonblank noncomment lines | 194 | 202 |
| AST statements | 192 | 200 |
| Decision nodes | 86 | 97 |
| Median latency, 10 actors (ns) | 111328 | 125390 |
| Median latency, 100 actors (ns) | 780430 | 886446 |
| Median latency, 1000 actors (ns) | 7466211 | 8650899 |

Ghost timing was strict verification of a reconstructed world; credible timing
was validation of a snapshot. These are not matched end-to-end workloads.
Complexity measures selected functions, not the entire integration burden.
The reported v4 run had 340 regression tests passing and 519/519 research
statements, 200/200 branches covered. Coverage is not proof of correctness.

## Reproduce the existing studies

From repository root (Python with pytest and coverage installed):

```sh
python -m pytest -q tests
python -m research.credible_validator_benchmark_experiment
python -m coverage run --branch -m pytest -q tests/test_credible_validator_benchmark.py
python -m coverage report --include='research/credible_validator_benchmark.py,research/credible_validator_benchmark_experiment.py' --fail-under=100 -m
```

## Open questions

- Can a separately specified contract judge Ghost and competitors without assuming Ghost is correct?
- Can a native C# implementation satisfy the same properties without Python or HTTP?
- Can players understand and interact with information transfer, and can external developers integrate the layer easily?

Developer comments supplied by the project owner suggest information custody,
interruptible communication, native-runtime adoption and visible information
travel are relevant. These are qualitative signals, not verified credentials,
purchase intent or measured product demand. Existing integration and licensing
constraints still apply. See the [engine boundary](../docs/ENGINE_INTEGRATION.md).

Stage 1 formal contract scope is documented in
[`docs/FORMAL_CONTRACT_STAGE1.md`](../docs/FORMAL_CONTRACT_STAGE1.md).


## Formal contract research

Stage 1 ([specification](../docs/FORMAL_CONTRACT_STAGE1.md),
[recorded result](formal_contract_stage1_result.json)) evaluated 24 bounded
snapshots against 12 selected obligations: one expected accept, 23 expected
rejects; both frozen validators matched the expected classifications. This
is not universal proof or proof of superior detection.

Stage 2 ([specification](../docs/FORMAL_CONTRACT_STAGE2.md),
[recorded result](formal_contract_stage2_result.json)) expands the finite model
into 5,526 cases across provenance, corrections and equivalence. Expected labels
and the independent checker are compared exactly; validator disagreements are
recorded without a winner gate. Full evidence is saved outside the repository
by the experiment script. See the roadmap for the permanent promotion policy
and the complementary formal, computational, developer and gameplay tracks.

## Formal contract evidence

- [Stage 1](../docs/FORMAL_CONTRACT_STAGE1.md): 24 bounded cases, both validators
  agreed with expected classification; 12 selected obligations.
- [Stage 2](../docs/FORMAL_CONTRACT_STAGE2.md): 5,526 states (275 expected-valid),
  credible validator 5,526 agreements; Ghost 5,510 agreements and 16 unexpected
  missing-indirect-source KeyErrors. Neither falsely accepted or falsely
  rejected a state in the corpus. See [preserved witnesses](formal_contract_stage2_result.json).
- [Stage 3](../docs/FORMAL_CONTRACT_STAGE3.md): bounded public transition and
  history adjudication; [result](formal_contract_stage3_result.json). Reproduce
  the independent model checks with `python -m pytest -q tests/test_formal_contract_stage3.py`.
  Full trace adjudication is executed by the Stage 3 Termux experiment script;
  committed disagreements include exact replay prefixes. These results do not
  authorize production promotion or demonstrate commercial value.

## Hardening adjudication

Stage 3 reported 8 public-operation traces yielding unrestorable whole/field overlap states (2,711/2,719 operation agreements). Stage 2 preserved 16 missing-indirect-ancestor exceptions. [Component contract draft](../docs/COMPONENT_CONTRACTS.md), [work ledger](work_ledger_hardening_v1.json), and [candidate evidence](hardening_adjudication_result.json) compare isolated proposals. No production promotion or independent reviewer approval is implied.

## Hardening regression forensics

[Forensic design](../docs/HARDENING_FORENSICS.md), [v2 result](hardening_forensics_result.json) and [v2 ledger](work_ledger_hardening_v2.json) preserve repair isolation and regression attribution without changing production or prior evidence.

Hardening v3 separates historical complexity reproduction from live structural
attribution; see [qualification protocol](../docs/HARDENING_QUALIFICATION_V3.md)
and the v3 result/ledger. Candidate qualification does not authorize promotion.

### Independent review Cycle 1 / chronology integrity v1

See `docs/INDEPENDENT_REVIEW_CYCLE1.md`, `docs/CHRONOLOGY_INTEGRITY_V1.md`,
`research/independent_review_cycle1_manifest.json` and the new result/ledger.
The review exposed inherited chronology, equivalence and payload integrity
weaknesses despite previous bounded conformance. This cycle investigates
necessary precedence constraints only; other findings remain open. Full raw
verification and adjudication evidence is retained externally by hash.
