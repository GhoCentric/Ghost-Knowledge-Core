"""Run identical profiles in alternating order; separate traced memory from timing."""
import gc
import importlib.util
import json
import os
import platform
import sys
from dataclasses import asdict
from pathlib import Path
from research.operational_gameplay import PROFILES, run, fingerprint, timing, FRAME_ALLOCATION_NS, FRAME_TOTAL_NS, SAVE_REFERENCE_NS
from research.release_candidate_v5 import KnowledgeWorld as V5
from ghost_knowledge import KnowledgeWorld as Baseline

e=Path(os.environ["EVIDENCE"])
spec=importlib.util.spec_from_file_location("operational_actual_release", e/"release_core.py")
module=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=module
spec.loader.exec_module(module)
models={"protected_baseline":Baseline,"v5":V5,"release_v0_0_12":module.KnowledgeWorld}
results=[]
for idx,p in enumerate(PROFILES):
    expected=None
    runs=[]
    order=["protected_baseline","v5"]
    if idx%2: order.reverse()
    for phase,variants in (("timing_1",order),("timing_2",list(reversed(order))),("memory",order),("historical_reference",["release_v0_0_12"])):
        for variant in variants:
            gc.collect()
            print(f"RUN profile={p.name} phase={phase} variant={variant}",flush=True)
            out=run(models[variant],p,memory=phase=="memory")
            if expected is None: expected=out["semantic"]
            assert out["semantic"]==expected,(p.name,phase,variant,"semantic mismatch")
            data=dict(variant=variant,phase=phase,semantic=out["semantic"])
            if phase=="memory":
                data["memory"]=out["memory"]
                data["snapshot_sizes"]=[dict(frame=x["frame"],snapshot_bytes=x["snapshot_bytes"]) for x in out["telemetry"]["checkpoints"]]
            else:
                data["telemetry"]=out["telemetry"]
            runs.append(data)
            (e/"partial_results.json").write_text(json.dumps(results+[dict(profile=asdict(p),runs=runs)],sort_keys=True,indent=2)+"\n")
    summary={}
    for variant in models:
        timed=[x["telemetry"] for x in runs if x["variant"]==variant and x["phase"]!="memory"]
        mem=next((x for x in runs if x["variant"]==variant and x["phase"]=="memory"),None)
        frames=[v for t in timed for v in t["frames_ns"]]
        wall=[v for t in timed for v in t["wall_frames_ns"]]
        cps=[x for t in timed for x in t["checkpoints"]]
        summary[variant]=dict(engine_frame_1ms=timing(frames,FRAME_ALLOCATION_NS),
                              engine_frame_60hz=timing(frames,FRAME_TOTAL_NS),
                              harness_wall_frame=timing(wall,FRAME_TOTAL_NS),
                              save_encode=timing([x["save_encode_ns"] for x in cps],SAVE_REFERENCE_NS),
                              decode_restore=timing([x["decode_restore_ns"] for x in cps],SAVE_REFERENCE_NS),
                              build_ns=[t["build_ns"] for t in timed],memory=mem["memory"] if mem is not None else None,
                              snapshot_sizes=[dict(frame=x["frame"],snapshot_bytes=x["snapshot_bytes"]) for x in timed[0]["checkpoints"]])
    row=dict(profile=asdict(p),semantic=expected,semantic_sha256=fingerprint(expected),
             summary=summary,runs=runs)
    results.append(row)
    display={v:dict(p95_ms=x["engine_frame_1ms"]["p95_ns"]/1e6,
                    above_1ms=x["engine_frame_1ms"]["above_reference"],
                    above_60hz=x["engine_frame_60hz"]["above_reference"],
                    final_snapshot_bytes=x["snapshot_sizes"][-1]["snapshot_bytes"],
                    final_traced_live_bytes=x["memory"][-1]["traced_live_bytes"] if x["memory"] else None,
                    traced_peak_bytes=x["memory"][-1]["traced_peak_bytes"] if x["memory"] else None)
             for v,x in summary.items()}
    print("PROFILE="+p.name+" SEMANTIC_REPEAT=PASS "+json.dumps(display,sort_keys=True),flush=True)
(e/"workload_raw.json").write_text(json.dumps(results,sort_keys=True,indent=2)+"\n")
(e/"environment.json").write_text(json.dumps(dict(python=sys.version,platform=platform.platform(),machine=platform.machine(),timer="perf_counter_ns",cpu_count=os.cpu_count()),sort_keys=True,indent=2)+"\n")
print("ALL_MATCHED_WORKLOADS=PASS",flush=True)
