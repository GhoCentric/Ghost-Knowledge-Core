from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ghost_knowledge import KnowledgeWorld

w = KnowledgeWorld()
w.fact(
    "suspect_001",
    subject="suspect",
    predicate="description",
    value={"shirt_color": "navy", "direction": "west"},
)

print("INITIAL COMMUNICATION")
a_old = w.observe(
    "npc_a",
    "suspect_001",
    details={"shirt_color": "blue", "direction": "west"},
)
b_old = w.report("npc_a", "npc_b", a_old)
print("NPC_B CURRENT:", [i["details"] for i in w.view("npc_b", current_only=True).items])

print("\nSOURCE GETS LOCAL CORRECTION")
a_new = w.observe(
    "npc_a",
    "suspect_001",
    details={"shirt_color": "gray"},
    supersedes_fields={a_old: ["shirt_color"]},
)
print("NPC_A CURRENT:", [i["details"] for i in w.view("npc_a", current_only=True).items])
print("NPC_B STILL CURRENT:", [i["details"] for i in w.view("npc_b", current_only=True).items])
assert w.view("npc_b", current_only=True).has("shirt_color", "blue")
assert not w.view("npc_b", current_only=True).has("shirt_color", "gray")
print("NO_MAGIC_PROPAGATION=PASS")

print("\nHOST EXPLICITLY COMMUNICATES CORRECTION TO NPC_B")
b_new = w.report(
    "npc_a",
    "npc_b",
    a_new,
    details={"shirt_color": "gray"},
    supersedes_fields={b_old: ["shirt_color"]},
)
print("NPC_B CURRENT:", [i["details"] for i in w.view("npc_b", current_only=True).items])
print("NPC_B HISTORY:")
for item in w.view("npc_b", include_status=True).items:
    print(" ", item["id"], item["details"], "superseded_fields=", item["superseded_fields"])
assert w.view("npc_b", current_only=True).has("direction", "west")
assert w.view("npc_b", current_only=True).has("shirt_color", "gray")
assert not w.view("npc_b", current_only=True).has("shirt_color", "blue")
assert b_new

restored = KnowledgeWorld.restore(w.snapshot())
assert restored.snapshot() == w.snapshot()
print("\nDOWNSTREAM_CORRECTION_DEMO=PASS")
print("SNAPSHOT_ROUNDTRIP=PASS")
print("LLM_CALLS=0")
