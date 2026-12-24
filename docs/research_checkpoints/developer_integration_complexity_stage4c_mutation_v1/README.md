# Developer integration complexity — Stage 4C mutation checkpoint

This is an additive research-only checkpoint, not production promotion, commercial validation, or independent certification.

- Frozen Stage 4A specification and 71 acceptance steps unchanged; parent checkpoint: `fd8d9878495415b6e350afc53356c6934f60a31f`.
- 13 single-fault variants across ten predeclared categories, each applied to shared host source and tested against both backends. All 26 qualified backend-fault trials were detected by the unchanged frozen acceptance runner. Zero unexpected scenario errors.
- Direct contract witnesses confirmed manifestations of each defect separately; these were authored by the same development workflow, not independent human reviewers, and were not counted as frozen-suite kills.
- One algebraically equivalent control passed on both backends. One syntactically invalid control was excluded before execution; neither is in the scored denominator.
- Combined restoration detected 11/13 mutations per backend; categories and scenario counts overlap. Three persistence faults were detected by the existing valid-save roundtrip rejection, not by silent corrupted-state analysis.
- No backend-specific defect sensitivity, exhaustive fault detection, developer-effort reduction, or product superiority is established. No winner.
- The initial v1 phone script stopped during Phase 0 because of a generated newline escape; v2 fixed only that packaging fault and used the unchanged mutation plan. The failed attempt remains private on the owner's device.
- Historical qualification receipts preserve their original private-stage authorization flags; this checkpoint is a later research-publication authorization.

## Reproduce offline

From a complete checkout containing this directory and its Stage 4 sibling, run:

```bash
python -B docs/research_checkpoints/developer_integration_complexity_stage4c_mutation_v1/reproduce_mutation.py
```

The runner hash-verifies both checkpoints and the frozen source bundle, reruns the original 71 steps and supplemental tests, regenerates two native trace digest sets, then recreates the 13 mutants and two controls in fresh isolated directories. It compares all 47 regenerated mutation artifacts with the original retained bytes and checks the two native traces. No Git changes, telemetry collection, or external network calls are made during this reproduction. A changed Python version may produce diagnostic metadata differences; report any mismatch rather than replacing historic results.

The full original private manifest and selection ledger preserve provenance. The 57 selected files include original raw results and diffs, exact tooling, source pins, native digest evidence and qualification. The remaining three files (local run log, JUnit XML and full repository tree inventory) are not published. Full baseline regression was 402/402 on the owner's device. The evidence does not constitute an independent review.

See REVIEW_REQUEST.md for the proposed independent review scope.
