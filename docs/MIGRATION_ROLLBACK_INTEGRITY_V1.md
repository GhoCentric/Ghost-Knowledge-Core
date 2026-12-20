# Migration and rollback integrity v1 — research only

Targets IR-013. The actual v0.0.12 release commit
f8eef2a844aa271c90e5e3f6fbbc3f4e97c8a94e, core blob
5ce07a9eda3fc3d7808adf6cd9e993881fde115f, is independently pinned.
The release already emits v4. Its source is read directly from Git and
hash-checked before execution. The six frozen v4 implementations are also
independently hash-pinned. Generate authentic *release-format fixtures* by
executing public operations on the release code; these are not recovered
saves from real players. Inventory core revisions reachable from the pinned
main HEAD, preserving each exact source and identified version. The
inventory does not cover missing objects, external backups, other repos or
unreachable commits. Unreviewed historical sources are not executed; any
identified earlier format requires separate qualification. No genuine
historical v1-v3 player save or reviewed v1-v3 generator is supplied here.

## Protocol

Each of seven producers emits 13 v4 scenarios: plain, partial relay,
delivery retry, independent conflict, whole and partial correction,
multi-field and sequential field corrections, field-then-whole,
whole-then-field, same-event overlap, equivalent delivery and mixed
different-target correction. Serialize each through JSON. Preserve operations,
status, exact state and actor views. Cross every producer with every consumer
(637 rows), including self-restore, then continue accepted loads using
explicit report, retry, relay and observation. Match against uninterrupted
producer continuation, including IDs, snapshot, counters and full/current
views with status and provenance. Roll the progressed save back to its
producer; preserve rejected restores and all observed compatibility classes.
A producer may emit state it cannot subsequently restore. No policy winner
is required.

Simulate a deployment separately: start from a real release-generated save
after a partial correction, load into each candidate, request a whole
correction, continue, and attempt return to both the release and baseline.
Also test self-restore and exact restoration of the untouched starting
backup. Record the number of records since backup; falling back to it is
not a lossless rollback of subsequent progress. No actual software
deployment or player save is changed.

For legacy v1-v3, use five deliberately reconstructed legacy-shaped envelopes
and seven extension-bearing synthetic envelopes. Record normalization
against an independent description of the currently implemented migration,
erased nonempty correction/equivalence relations, and continued self-restore.
Synthetic extension erasure establishes present behavior, not historical data
loss unless genuine historical schema evidence later establishes legitimacy.
No generic migration policy, version increment, downgrade conversion or
production rollback procedure is approved here.

All raw saves, row outcomes, Git history inventory and source hashes remain
external evidence. Committed summary and ledger retain exact hashes, policy
counts, deployment witnesses, and the history inventory. Repeat evidence
bytewise; require exact controls without claiming universal compatibility.
The complete current regression and 100% new research model coverage are
gates. Production, historical evidence and release tag remain protected.
