# Stage 2B — narrow native overhead investigation

Native fact-scoped preview candidate selected as research baseline by owner.
No production, demo or GitHub change. Reconstruct the exact Stage 2A native
filter, verify all prior evidence and compare against unchanged conventional.

Profile the native baseline separately; CProfile includes the inspection
runner and fixture costs, not just engine costs. Two independent narrow
patches, and their combination: (1) eliminate redundant scalar identifier
checks and known-empty correction serialization; calculate exact compact JSON
byte size for at most 255 plain string-to-string entries (one dict node plus
two nodes per entry, <=512); all other input retains original validation.
(2) copy exact flat string maps via a new dict, share only immutable plain
string values internally, retain deep copies for nested/other payloads.
No state schema, record identity, ownership, provenance, supersession,
resource limits, validation requirements or public signatures changed.
Full restore verification remains enabled. No unsafe trusted-load shortcut.
Boundary tests compare acceptance and rejection messages, encoded byte and
node limits, Unicode, escaping, nested fallback, mutation detachment,
correction and retry behavior. A locally rejected initial 511-entry fast
path was corrected to 255 before this experiment; it is not a candidate.

Repeat exact Stage2A inspection and scale workload, including 32 query calls
per scaling profile. Five rotations across five implementations, 50 stage
and 100 scaling runs, 4 separate profiled runs, 20 separate traced memory
passes. Timings are device-specific; Python wall time not FPS. Memory includes
fixture bookkeeping. Target coverage of changed combined functions (identical
changes to the independent ablations) and harness adapter new module, not
whole-package release qualification. No requirement to beat conventional by
relaxing a contract; rankings are measurements, not success gates. Stop on
semantic, scope, or verification failures.
