from pathlib import Path
import sys

# Allow this demo to run directly from the unpacked product folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ghost_knowledge import KnowledgeError, KnowledgeWorld


def show(world, actor):
    print(actor.upper())
    items = world.view(actor).as_dict()["items"]
    if not items:
        print("  knows: nothing")
    for item in items:
        src = item.get("source_actor")
        route = "direct observation" if src is None else f"report from {src}"
        print(f"  via {route}: {item['details']}")


world = KnowledgeWorld()
world.fact("theft_001", subject="watch_17", predicate="taken_by", value="player")
obs_a = world.observe("npc_a", "theft_001", details={"shirt": "blue", "location": "display_case"})
obs_b = world.observe("npc_b", "theft_001", details={"shirt": "gray", "location": "display_case"})

# Independent conflicting accounts reach police without overwrite.
rep_a = world.report("npc_a", "police", obs_a, details={"shirt": "blue"})
world.report("npc_b", "police", obs_b, details={"shirt": "gray"})
print("CONFLICTING ACCOUNTS")
show(world, "police")

# Partial information can shrink but never regrow.
rep_dispatch = world.report("police", "dispatch", rep_a)
rep_unit = world.report("dispatch", "unit_7", rep_dispatch)
print("\nPARTIAL RELAY")
show(world, "unit_7")

# Save/restore in the middle of the chain, then continue.
world = KnowledgeWorld.restore(world.snapshot())
rep_backup = world.report("unit_7", "backup", rep_unit)
print("\nAFTER MID-CHAIN RESTORE")
show(world, "backup")

# Returning the same lineage to an earlier actor must still fail after restore.
try:
    world.report("backup", "npc_a", rep_backup)
except KnowledgeError:
    print("\nRETURN_TO_ORIGIN_BLOCKED=PASS")
else:
    raise AssertionError("cycle survived restore boundary")

assert world.truth("theft_001")["value"] == "player"
print("HOST_TRUTH_REMAINS_SEPARATE=PASS")
print("UGLY_CHAIN_DEMO=PASS")
print("LLM_CALLS=0")
