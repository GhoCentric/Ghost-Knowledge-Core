from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ghost_knowledge import KnowledgeWorld

w = KnowledgeWorld()
w.fact(
    "theft_001",
    subject="watch_17",
    predicate="taken_by",
    value="player",
    metadata={"actual_shirt_color": "navy_blue", "actual_direction": "west"},
)

witness = w.observe(
    "npc_a",
    "theft_001",
    details={"shirt_color": "blue", "direction": "west"},
)
old_report = w.report("npc_a", "police", witness)

print("ORIGINAL POLICE RECORD")
print(w.view("police", current_only=True).items[0]["details"])

correction = w.observe(
    "police",
    "theft_001",
    details={"shirt_color": "gray"},
    supersedes_fields={old_report: ["shirt_color"]},
)

print("\nAFTER PARTIAL CORRECTION")
for item in w.view("police", current_only=True, include_status=True).items:
    print(f"{item['id']}: {item['details']}")

history = {item["id"]: item for item in w.view("police", include_status=True).items}
assert history[old_report]["details"] == {"shirt_color": "blue", "direction": "west"}
assert history[old_report]["current_details"] == {"direction": "west"}
assert history[old_report]["superseded_fields"] == {"shirt_color": correction}

current = w.view("police", current_only=True).items
assert current[0]["details"] == {"direction": "west"}
assert current[1]["details"] == {"shirt_color": "gray"}

print("\nIMPORTANT")
print("  shirt_color: blue -> superseded by gray")
print("  direction: west -> remains current")
print("  original record -> preserved in history")
print("  Knowledge Core did not infer or arbitrate anything")
print("PARTIAL_SUPERSESSION_DEMO=PASS")
print("LLM_CALLS=0")
