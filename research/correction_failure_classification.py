"""Classify the 27 DIY failures from the full correction-invariant audit.

Classification is deliberately conservative:
- COMPATIBILITY_BLOCKED means the first observed failure is exact surface
  compatibility (message/id/etc). It does NOT grant substantive parity because
  later assertions in that production test may not have executed.
"""

from __future__ import annotations

from collections import Counter

BEHAVIOR = "BEHAVIORAL_SEMANTICS"
INTEGRITY = "FAIL_CLOSED_INTEGRITY"
PERSISTENCE = "PERSISTENCE_MIGRATION"
COMPAT = "EXACT_COMPATIBILITY_BLOCKED"

ROWS = [
    ("tests/test_supersession.py::test_restore_migrates_v1_snapshot_to_unsuperseded_v2_records", PERSISTENCE, "v1 snapshot migration absent"),
    ("tests/test_supersession.py::test_restore_rejects_multiple_superseders_and_supersession_cycle", INTEGRITY, "supersession cycle accepted on restore"),
    ("tests/test_supersession.py::test_restore_rejects_nonmapping_and_bad_supersedes_shapes_and_self_supersession", INTEGRITY, "malformed supersedes shape is not rejected with the production contract"),
    ("tests/test_partial_supersession.py::test_partial_supersession_rejects_bad_targets_and_duplicate_field_replacement", INTEGRITY, "malformed live supersedes_fields can escape as raw AttributeError"),
    ("tests/test_partial_supersession.py::test_restore_rejects_malformed_field_supersession_graph", INTEGRITY, "malformed field graph validation differs"),
    ("tests/test_partial_supersession.py::test_live_field_supersession_index_fails_closed_on_duplicate_internal_corruption", COMPAT, "duplicate corruption is rejected, but exact error contract differs; later assertions may be blocked"),
    ("tests/test_partial_supersession.py::test_live_partial_supersession_rejects_cross_fact_and_fully_superseded_target", COMPAT, "cross-fact rejection occurs, but exact error contract differs; later assertions may be blocked"),
    ("tests/test_partial_supersession.py::test_restore_rejects_nonmapping_field_supersession_container", INTEGRITY, "malformed container raises raw AttributeError rather than controlled fail-closed error"),
    ("tests/test_partial_supersession.py::test_restore_rejects_missing_field_supersession_target", INTEGRITY, "missing field-supersession target accepted"),
    ("tests/test_partial_supersession.py::test_restore_rejects_field_supersession_actor_mismatch", INTEGRITY, "actor-mismatched field edge accepted on restore"),
    ("tests/test_partial_supersession.py::test_restore_rejects_field_supersession_fact_mismatch", INTEGRITY, "fact-mismatched field edge accepted on restore"),
    ("tests/test_partial_supersession.py::test_restore_rejects_partial_self_supersession", INTEGRITY, "partial self-supersession accepted on restore"),
    ("tests/test_partial_supersession.py::test_restore_rejects_partial_supersession_of_fully_superseded_record", INTEGRITY, "partial edge targeting fully superseded record accepted"),
    ("tests/test_partial_supersession.py::test_restore_rejects_duplicate_partial_replacement_of_same_field", COMPAT, "duplicate field replacement rejected but exact error contract differs"),
    ("tests/test_out_of_order_delivery.py::test_restore_rejects_invalid_equivalent_delivery_metadata", COMPAT, "missing equivalent target is rejected but exact error contract differs"),
    ("tests/test_out_of_order_delivery.py::test_redundant_correction_helper_falls_through_to_normal_validation_for_bad_targets", COMPAT, "bad ownership is rejected but exact error contract differs"),
    ("tests/test_out_of_order_delivery.py::test_redundant_correction_requires_matching_value_and_exact_semantic_payload", BEHAVIOR, "expanded semantic payload is incorrectly accepted as redundant/equivalent"),
    ("tests/test_out_of_order_delivery.py::test_redundant_correction_fails_closed_if_live_semantic_target_is_internally_corrupted", INTEGRITY, "internally corrupted semantic target can bypass expected fail-closed behavior"),
    ("tests/test_out_of_order_delivery.py::test_restore_rejects_equivalent_marker_on_observation_and_cross_actor_target", COMPAT, "observation-equivalence misuse is rejected but exact error contract differs; cross-actor check may be blocked"),
    ("tests/test_out_of_order_delivery.py::test_restore_rejects_equivalent_delivery_cross_fact_marker_before_provenance_validation", COMPAT, "cross-fact marker is rejected but exact error contract differs"),
    ("tests/test_actor_local_corrections.py::test_field_correction_validation_is_actor_local_and_still_fail_closed", COMPAT, "actor-local corruption is detected but exact error contract differs"),
    ("tests/test_fast_paths.py::test_plain_report_skips_global_supersession_indexes", COMPAT, "record-id numbering differs; behavioral fast-path assertion is blocked"),
    ("tests/test_fast_paths.py::test_actor_local_view_still_fails_closed_on_duplicate_field_supersession", COMPAT, "corruption is rejected but exact error contract differs"),
    ("tests/test_fast_paths.py::test_real_field_correction_still_detects_global_duplicate_field_corruption", COMPAT, "corruption is rejected but exact error contract differs"),
    ("tests/test_snapshots_restore.py::test_restore_rejects_bad_supersession_graph_shapes", INTEGRITY, "missing whole-supersession target accepted on restore"),
    ("tests/test_snapshots_restore.py::test_restore_rejects_same_target_full_and_partial_in_one_record", INTEGRITY, "same target can be fully and partially superseded by one record"),
    ("tests/test_validation.py::test_supersession_rejects_unknown_duplicate_nonlist_cross_actor_and_cross_fact_targets", INTEGRITY, "live supersedes container/target validation is incomplete"),
]


def build_result():
    counts = Counter(category for _, category, _ in ROWS)
    return {
        "audit": "correction_failure_classification_v1",
        "failed_invariants": len(ROWS),
        "counts": dict(counts),
        "rows": [
            {"nodeid": nodeid, "category": category, "reason": reason}
            for nodeid, category, reason in ROWS
        ],
        "rules": [
            "A compatibility-blocked test is not counted as substantive DIY parity.",
            "A raw Python exception where Ghost fails closed is an integrity failure.",
            "Migration/version handling is separated from current-state integrity.",
            "No production or DIY implementation change is authorized by classification.",
        ],
    }


if __name__ == "__main__":
    import json
    print(json.dumps(build_result(), indent=2, sort_keys=True))
