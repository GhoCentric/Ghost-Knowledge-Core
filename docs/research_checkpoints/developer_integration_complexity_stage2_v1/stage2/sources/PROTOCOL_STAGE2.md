# Stage 2 — bounded developer maintenance changes
Starting point: exact Stage 1 expanded adapters, including the optimized
preview unchanged. Two scripted changes: dynamically register a second fact
with overlapping field names and independently query actor-local current
information by fact; change a directed faction communication rule at runtime
and verify that previous information remains until a permitted correction.
Policy is shared host code, not part of Ghost. Both architectures may reuse
their existing implementation. Fact query uses the supported detached Ghost
snapshot because the current public actor view omits fact identity. No private
Ghost access; the returned result includes only the actor's visible records.
A maintained host-side index is an alternative architecture not evaluated.
Conventional uses its existing record index. These are simple candidate changes,
not a proof of optimal implementations. Both get the same explicit scenarios,
field correction, rejections, exact backend save/restore and history checking.
The host's live policy is retained during backend restore; full host persistence
is out of scope. All facts/actors/values are bounded strings, trusted saves.
Nine alternating paired repetitions per scenario. Code growth counts added
subclass modules AND inherited Stage 1 adapter totals, reports shared policy
separately. Ghost library already exists; measured separately in Stage 1.
No human authoring time, general maintenance burden, FPS, hostile input,
migration, or commercial inference. No aggregate winner. Target coverage
requires all lines and branches of the three new adapter/policy files.
Stage 1 evidence and test-only repository repair are checkpointed first;
Stage 2 results remain private pending adjudication.
