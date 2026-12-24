# Independent review request — Stage 4 comparative maintenance and mutation study

Review the Stage 4 sibling checkpoint and this mutation checkpoint together. Treat all author claims as hypotheses; do not modify production or authorize release. Start by verifying the manifests, original fixture hashes and exact source archive. Reproduce the frozen acceptance and mutation artifacts using the supplied runner. Record environment, commands, outcomes and mismatches; do not silently regenerate expected results.

## Technical review questions

1. Does the frozen acceptance contract match the product contract at the pinned research parent? Are ownership, lifetime, provenance, local withdrawal, faction policies, retries and trusted same-version restore correctly represented?
2. Is the conventional comparator competent and matched? Are the shared host changes correctly counted once, with reusable backend complexity, strict-validator differences and tests/tooling separated? Are original workload measurements and paired ratios interpreted correctly?
3. Does each mutant actually violate the declared contract? Independently construct counterexamples and challenge the witness. Verify that the frozen suite, not the new witness, detected each fault. Check assertion classification, error treatment, controls and denominators.
4. Investigate potential common-mode bugs, missing runtime branches, oracle omissions and backend-specific defects not addressed by shared-host mutants. For persistence, distinguish rejecting a valid snapshot from silently accepting a damaged state; design adversarial checks that would expose the latter without weakening the production contract.
5. Challenge the product inference: these five requests required no backend-specific Stage 4 additions, actual human developer effort was not measured, and the shared-host mutant trials cannot distinguish backend reliability. Identify a bounded future experiment that might reveal real architectural differentiation, without weakening the conventional alternative.

## Requested deliverable

Provide severity-ranked findings with precise source/fixture references, independent reproduction evidence, counterexamples where justified, methodology limitations, and a bounded verdict. Separate demonstrated defects from hypotheses, coverage limits and design trade-offs. Include both positive and negative evidence. No manufactured criticisms, no aggregate winner, no production promotion. Independent review is pending until an outside reviewer actually completes this work.
