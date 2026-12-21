"""Reconcile against the frozen targeted corpus, preserve remaining version boundaries."""
import json
import sys
from pathlib import Path
from research import targeted_repair_experiment as prior
from research.compatibility_reconciliation import candidate_module
from research.migration_integrity_experiment import legacy_cases, legacy_row, load, RELEASE_SHA
from research.structural_integrity_experiment import canonical, digest
from research.runtime_boundary_experiment import metrics


def run(out, release_path, candidate_path):
    # Reuse the exact prior runner in this isolated invocation, not its old
    # outcome summaries. No modified expectations or dropped coordinates.
    previous_factory = prior.candidate_module
    try:
        prior.candidate_module = candidate_module
        prior.run(out, release_path, candidate_path)
    finally:
        prior.candidate_module = previous_factory
    release_text = release_path.read_text()
    assert digest(release_text.encode()) == RELEASE_SHA
    release = load(release_text, 'reconciliation_release')
    base = Path('ghost_knowledge/core.py').read_text()
    m = candidate_module(base, candidate_path)
    legacy = []
    for name, family, s in legacy_cases(release):
        row = legacy_row(name, family, 'reconciled', m, s)
        row['supplied_snapshot'] = s
        legacy.append(row)
    prior_result = json.loads(Path('research/targeted_repair_qualification_v1_result.json').read_text())
    result = json.loads(out.read_text())
    rows = [json.loads(line) for line in out.with_suffix('.jsonl').open()]
    # A state engine may identify redundant deliveries by source, target and
    # typed payload rather than retaining every request subset. This proposed
    # semantics is not a release decision; the information loss stays visible.
    identities = []
    for row in rows:
        if row['family'] == 'collision':
            histories = row['histories']
            targets = [h['snapshot']['records'][h['id']]['equivalent_to'] for h in histories]
            identities.append(dict(late=row['late'], distinct_requests=row['distinct_requests'],
                                   distinct_snapshots=row['distinct_snapshots'], targets=targets,
                                   report_ids=[h['id'] for h in histories],
                                   proposed_semantic_class_consistent=len(set(targets))==1 and targets[0] is not None,
                                   exact_request_identity_preserved=row['distinct_snapshots']==row['distinct_requests']))
    # Conservative deployment disposition: any equivalent delivery requires
    # a version-aware rollback path, not direct v4 downgrade. Absence of
    # this witness is NOT a certificate that arbitrary rollback is safe.
    rollback = [dict(plain_first=r['plain_first'],
                     direct_release_continuation_difference=r['release_continuation_diff'],
                     rollback_screen='blocked_equivalent_delivery' if any(
                         x['equivalent_to'] is not None for x in r['candidate_snapshot']['records'].values())
                     else 'not_certified',
                     snapshot_sha256=digest(canonical(r['candidate_snapshot']).encode()))
                for r in result['rollback_delivery']]
    report=dict(experiment='compatibility_hot_path_reconciliation_v1',
                targeted_replay=result, prior_result_sha256=digest(Path('research/targeted_repair_qualification_v1_result.json').read_bytes()),
                counts_exact=result['counts']==prior_result['counts'],
                chronology_exact=result['chronology']==prior_result['chronology'],
                legacy=legacy,identity=identities,rollback_screen=rollback,
                new_helper_metrics=metrics(Path('research/compatibility_reconciliation.py').read_text()),
                prior_helper_metrics=metrics(Path('research/targeted_repair.py').read_text()),
                shared_dependencies=result['dependency_metrics'],
                limitations=['Legacy fixtures are synthetic, not genuine old saves.',
                             'Exact request identity would require additional persisted information; no schema change authorized.',
                             'Rollback screening is a proposed deployment rule, not an implemented release migration guard.',
                             'Native-first validation catches only bounded malformed structure faults; not universal resource safety.',
                             'Coverage, actual unchanged tests and timing assessed separately.'],
                winner=None,production_authorized=False)
    report['legacy_gate']=len(legacy)==12 and all(
        x['restore']['status']=='accepted' and x['restore']['input_unchanged']
        and x['normalized_exact'] and x['continuation_exact'] and
        x['restore']['erased_relations']==x['expected_erasure'] for x in legacy)
    report['identity_proposal_gate']=len(identities)==2 and all(
        x['proposed_semantic_class_consistent'] and not x['exact_request_identity_preserved']
        and len(set(x['report_ids']))==1 for x in identities)
    report['rollback_screen_gate']=len(rollback)==2 and sum(
        x['direct_release_continuation_difference'] for x in rollback)==1 and all(
        x['rollback_screen']=='blocked_equivalent_delivery' for x in rollback)
    out.with_suffix('.reconciliation.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print('LEGACY_SYNTHETIC_GATE='+str(report['legacy_gate']))
    print('IDENTITY_PROPOSAL='+canonical(identities))
    print('ROLLBACK_SCREEN='+canonical(rollback))
    print('PRIOR_COUNTS_EXACT='+str(report['counts_exact'])+' PRIOR_CHRONOLOGY_EXACT='+str(report['chronology_exact']))


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
