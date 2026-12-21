# Cycle 2: bounded preview, gameplay scaling, targeted optimization

Research checkpoint only, parent edd38931a8f24908fc6809490b880fa8a430742c.
Production implementation, production distribution, public package version and original tests remain unchanged.

- Preview: independently reviewed bounded Python candidate, qualified private wheel.
- Usability: 192 cases, 384 executions, no oracle disagreement; commercial value unproven.
- Scaling: 19 profiles / 152 matched executions; history overhead stayed comparatively stable in the observed range.
- Optimization: 19 profiles / 304 runs; five differential groups, protected 402 regressions, candidate native and facade 127 each, seven preview tests; exact candidate API and modified core function coverage. This is not a fresh whole-core coverage claim.
- Median combined/original ratios: runtime 0.656, CPU 0.656, serialization 0.242, restore 0.587. Timings are device/workload-specific; no winner or promotion.
- Candidate works within the bounded single-owner sequential preview contract. Public snapshots remain detached; optimized serialization borrows internal state synchronously. No new concurrency or hostile-object guarantees.
- Conventional comparator trusts self-produced saves; not feature-equivalent untrusted save validation.

The ZIP stores reproducibility source/test files and the combined candidate, not an installable wheel or package release. The diffs show the optimized changes. Gzip files preserve the original result bytes. Qualification ledgers retain hashes for raw artifacts stored on the owner's device. Raw terminal logs, third-party review archives, wheels, temporary workspaces and backups remain local, not in Git. The original phase script hashes are in the summary. The harness is infrastructure only.

Next: independent targeted optimization adjudication; re-evaluate integrity and performance including save/restore and concentrated views. Then return to bounded gameplay integration and developer-value evaluation. No production promotion or package distribution is authorized.
