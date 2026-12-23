# Stage 2A — fact-scoped query bottleneck and candidate comparison

Read-only research based on exact Stage 2 checkpoint and evidence. No commit,
push, production change, game change, distribution, or aggregate winner.

Hypothesis: copying every world record on each fact-specific query is the
dominant scope cost. Three Ghost alternatives and the unchanged conventional
ledger are compared: frozen snapshot pass; public sidecar record-to-fact map
maintained on all adapter operations and rebuilt after validated restore;
native optional fact_id filter before current-view row materialization. The
native candidate still builds actor-local supersession indexes; no persistent
native index, schema change, or additional data in the output. Valid unknown
fact returns empty results; no actor receives another actor's knowledge or
world truth. Sidecar is single-owner and requires all writes via its adapter.
Out-of-band mutations and concurrent writers excluded. Both alternatives must
match the exact Stage 2 oracle, inherited Stage 1 extended scenarios, and the
native candidate must replay the unchanged public demo contract. Explicit
tests cover projection flags, invalid identifiers, equivalence, whole/partial
correction, restore, rejection, retries and detached payloads.

Two frozen scenarios; eight rotated repetitions per implementation (64 runs).
Four deterministic scale profiles, four rotated repetitions per implementation
(64 runs). Three records per source actor, up to 1536 records; distributed and
hub fan-out into one recipient; same 32 queries per profile and backend.
Scale comparison checks current payload and record identity; full history and
provenance checked by prior scenarios. Separate snapshot/view/filter split
(16 attribution runs) and separate traced allocation passes (16). Timings
exclude oracle checks, are wall-clock Python calls, not gameplay FPS. Build
includes fixture/label bookkeeping for every backend; restore excludes fresh
constructor in scale and in the frozen Stage 2 runner. Traced memory includes fixture bookkeeping, not RSS
or isolated backend heap. Source AST counts for added modules and native
method changes are software artifact proxies, not human effort. No claim of
global superiority or optimality. Coverage requires the new adapter modules
and both modified native view functions; the entire native package is not
requalified by this targeted study. Prior production and game remain frozen.
