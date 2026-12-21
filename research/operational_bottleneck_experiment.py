"""Matched operational attribution. Timing never controls checkpoint promotion."""
import gc
import json
import os
import platform
import sys
from dataclasses import asdict
from pathlib import Path

from ghost_knowledge import KnowledgeWorld as Protected
from research.release_candidate_v5 import KnowledgeWorld as V5
from research.operational_gameplay import PROFILES, run, fingerprint, timing, FRAME_ALLOCATION_NS, FRAME_TOTAL_NS, SAVE_REFERENCE_NS
from research.operational_bottleneck import measured_run, CACHE_CAPACITY

MODES = {
    "protected_direct": (Protected, False),
    "v5_direct": (V5, False),
    "v5_coalesced": (V5, True),
}
RUNTIME = ("observe", "correction", "report", "retry", "relay", "view_build", "view_reuse", "has")


def summarize(rows):
    frames=[v for row in rows for v in row["telemetry"]["frames_ns"]]
    wall=[v for row in rows for v in row["telemetry"]["wall_frames_ns"]]
    cps=[v for row in rows for v in row["telemetry"]["checkpoints"]]
    ops={}
    for row in rows:
        for cat,op in row["attribution"]["operations"].items():
            ops.setdefault(cat,[]).extend(op["samples_ns"])
    total=sum(sum(v) for k,v in ops.items() if k in RUNTIME)
    breakdown={k:dict(count=len(v),total_ns=sum(v),**timing(v,FRAME_ALLOCATION_NS),
                      runtime_share=sum(v)/total if k in RUNTIME else None)
               for k,v in sorted(ops.items())}
    return dict(engine_wrapper_frame=timing(frames,FRAME_ALLOCATION_NS),
                whole_frame_reference=timing(frames,FRAME_TOTAL_NS),
                harness_wall_frame=timing(wall,FRAME_TOTAL_NS),
                save_encode=timing([c["save_encode_ns"] for c in cps],SAVE_REFERENCE_NS),
                decode_restore=timing([c["decode_restore_ns"] for c in cps],SAVE_REFERENCE_NS),
                operations=breakdown, runtime_attributed_ns=total,
                max_cache_entries=max(x["attribution"]["max_cache_entries"] for x in rows),
                max_cached_items=max(x["attribution"]["max_cached_items"] for x in rows))


def main(e, previous):
    old={x["profile"]["name"]:x for x in previous["profiles"]}
    results=[]
    for i,p in enumerate(PROFILES):
        expected=old[p.name]["semantic"]
        assert asdict(p)==old[p.name]["profile"]
        rows=[]
        order=list(MODES)
        order=order[i%len(order):]+order[:i%len(order)]
        # Uninstrumented reference quantifies adapter/timer overhead; not a matched winner.
        gc.collect()
        print("RUN",p.name,"plain_v5_reference",flush=True)
        plain=run(V5,p)
        assert plain["semantic"]==expected
        for phase,variants in (("timing_1",order),("timing_2",order[::-1])):
            for variant in variants:
                model,reuse=MODES[variant]
                gc.collect()
                print("RUN",p.name,phase,variant,flush=True)
                result=measured_run(model,p,reuse)
                assert result["semantic"]==expected,(p.name,phase,variant)
                rows.append(dict(variant=variant,phase=phase,**result))
        # Memory comparison is deliberately separate and only on the large/hot cases.
        memory=[]
        if p.hotspot or p.population==10000:
            for variant in ("v5_direct","v5_coalesced"):
                model,reuse=MODES[variant]
                gc.collect()
                print("RUN",p.name,"memory",variant,flush=True)
                result=measured_run(model,p,reuse,memory=True)
                assert result["semantic"]==expected
                memory.append(dict(variant=variant,semantic=result["semantic"],memory=result["memory"],
                                   max_cache_entries=result["attribution"]["max_cache_entries"],
                                   max_cached_items=result["attribution"]["max_cached_items"]))
        summaries={mode:summarize([r for r in rows if r["variant"]==mode]) for mode in MODES}
        a,b=summaries["v5_direct"],summaries["v5_coalesced"]
        def view_count(x):
            return x["operations"]["view_build"]["count"]
        ratios=dict(coalesced_frame_p95_over_direct=b["engine_wrapper_frame"]["p95_ns"]/a["engine_wrapper_frame"]["p95_ns"],
                    coalesced_wall_p95_over_direct=b["harness_wall_frame"]["p95_ns"]/a["harness_wall_frame"]["p95_ns"],
                    direct_over_plain_p95=a["engine_wrapper_frame"]["p95_ns"]/plain["telemetry"]["budget_1ms"]["p95_ns"],
                    core_view_builds_avoided=view_count(a)-view_count(b))
        row=dict(profile=asdict(p),semantic=expected,semantic_sha256=fingerprint(expected),plain=plain,
                 runs=rows,memory=memory,summary=summaries,ratios=ratios)
        results.append(row)
        (e/"partial_results.json").write_text(json.dumps(results,sort_keys=True,indent=2)+"\n")
        display={m:dict(p95_ms=v["engine_wrapper_frame"]["p95_ns"]/1e6,
                        wall_p95_ms=v["harness_wall_frame"]["p95_ns"]/1e6,
                        runtime_share={k:x["runtime_share"] for k,x in v["operations"].items() if k in RUNTIME},
                        view_builds=view_count(v),cache_entries=v["max_cache_entries"]) for m,v in summaries.items()}
        print("PROFILE="+p.name+" PRIOR_SEMANTIC_PARITY=PASS "+json.dumps(dict(modes=display,ratios=ratios),sort_keys=True),flush=True)
    (e/"bottleneck_raw.json").write_text(json.dumps(results,sort_keys=True,indent=2)+"\n")
    (e/"environment.json").write_text(json.dumps(dict(python=sys.version,platform=platform.platform(),machine=platform.machine(),timer="perf_counter_ns",cpu_count=os.cpu_count()),sort_keys=True,indent=2)+"\n")
    print("ALL_PRIOR_WORKLOADS_EXACT=PASS",flush=True)


if __name__=="__main__":
    main(Path(os.environ["EVIDENCE"]),json.loads(Path("research/operational_gameplay_qualification_v1_result.json").read_text()))
