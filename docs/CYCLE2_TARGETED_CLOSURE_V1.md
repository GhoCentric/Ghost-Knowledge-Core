# Cycle 2 targeted closure v1 — isolated research checkpoint

The independent Cycle 2 review is preserved verbatim in
`docs/INDEPENDENT_REVIEW_CYCLE2.md`; its verification ZIP is preserved in the
external evidence directory and pinned by the work ledger. This checkpoint
does not promote the candidate, replace the production core, modify the old
candidate, or claim independent reviewer approval.

## Narrow changes to the prospective V5 candidate

- C2-001: restore checks ordinary report identity on actor, source, typed
  payload, exact whole correction list and field correction mapping (list
  order retained, object key order ignored). Typed hash keys preserve Python
  numeric equality, distinguish booleans and compare nested JSON recursively.
  No silent deduplication or merging independent source IDs.
- C2-002: when the only corrected pair is shared with the same ordinary source,
  and there are no whole edges, the sole possible redundant request would
  return the original ID before equivalence handling. Reject that impossible
  marker. Different sources, proper subsets, mixed whole + field replacements,
  and corrections whose other fields are absent from the replacement payload
  remain possible. Restrict-first uniqueness is a required precondition.
  This is a narrow existence condition, not proof of all histories.
- C2-003: parse positive canonical ASCII decimal IDs using minimum six digits.
  Enforce contiguous per-kind sequence using unique canonical IDs, counts and
  max counters; do not silently prune or reuse IDs. Tests exercise allocator
  and parser boundaries for both kinds using deliberately synthetic counters;
  no million-record memory or latency qualification is claimed.
- C2-004: authoritative nested values must be built-in finite JSON
  dict/list/string/bool/int/float/null, with plain string keys. The
  public outer Mapping convenience for details/metadata is normalized to
  a dict before checking nested values. Existing typed-comparator helper
  semantics remain available for compatibility with frozen tests. Arbitrary
  cyclic or hostile Python objects, extreme nesting and resource exhaustion
  are outside the direct API's decoded-JSON contract. No general hostile
  input security guarantee. C2-011 raw file screen has a separate, explicit
  policy; no public network integration is authorized.

## Copy-only V4 migration screen (research utility)

Fresh native V5 worlds are the prospective preview target. For V4 copies,
`research.cycle2_preview_migration.copy_v4(source, destination)` reads at most
8 MiB + 1 byte (an explicitly proposed tool-input limit, not a core memory
budget), accepts strict UTF-8 JSON with unique object keys and finite
numbers, requires literal integer version 4, restores through the new
candidate, and checks that canonical JSON changes only the version.
It refuses existing destinations, including the source itself. Use only
under exclusive file ownership. Retain original immutable bytes and SHA-256
externally. Inspect output and record the returned source/output digests.
An I/O failure is not success; a newly created incomplete destination may need
manual disposal. Never overwrite an original save, never relabel a modern
save, and never silently erase incompatible records.

From a disposable checkout (not a packaged or released API):

```python
from research.cycle2_preview_migration import copy_v4
print(copy_v4("original-v4.json", "screened-v5-copy.json"))
```

Old readers cannot load V5 directly. Rollback is restoration of the
untouched original V4 backup, which does not retain post-backup progress.
Require operator consent before discarding later progress. Synthetic V1–V3
normalization remains exercised internally for frozen compatibility, but
is not offered by this migration screen and authentic legacy support is
unqualified. No reverse converter, no implicit downgrade. The V5 schema
version remains 5; tighter validation may reject previously accepted
invalid V5 states. No candidate has been publicly released.

## Qualification and stopping conditions

Preserve the original witness failures, positive/negative controls,
original direct and native tests, frozen semantic/chronology raw hashes,
and matched five-profile workload replay. Coverage gates apply to the
static candidate and small migration utility, not the uninstrumented
research runners. Original native V5 only differs from the V4-era test
suite at the three known literal version assertions; no skip or waiver
of any new failure. All targeted semantic checks must remain exact.
Timed workload results are contextual telemetry, not a budget or speed
winner. The preview needs separately agreed pilot limits and a correctly
versioned package/example. C2-005/006/007 bridge qualification, optional
cache ownership C2-008, actual Unity/C# and commercial value are still
pending, not silently repaired. Independent follow-up and explicit owner
authorization remain required before distribution.

Research checkpoint only; production core, public API, current package,
tags and release are unchanged.
