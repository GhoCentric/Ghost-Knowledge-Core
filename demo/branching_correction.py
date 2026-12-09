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

print("INITIAL BRANCH")
a_old = w.observe(
    "npc_a", "suspect_001",
    details={"shirt_color": "blue", "direction": "west"},
)
b_old = w.report("npc_a", "npc_b", a_old)
c_old = w.report("npc_a", "npc_c", a_old)
print("NPC_B CURRENT:", [i["details"] for i in w.view("npc_b", current_only=True).items])
print("NPC_C CURRENT:", [i["details"] for i in w.view("npc_c", current_only=True).items])

print("\nSOURCE CORRECTS LOCALLY")
a_new = w.observe(
    "npc_a", "suspect_001",
    details={"shirt_color": "gray"},
    supersedes_fields={a_old: ["shirt_color"]},
)
assert w.view("npc_b", current_only=True).has("shirt_color", "blue")
assert w.view("npc_c", current_only=True).has("shirt_color", "blue")
print("B_AND_C_REMAIN_STALE=PASS")

print("\nHOST SENDS CORRECTION ONLY TO NPC_B")
b_new = w.report(
    "npc_a", "npc_b", a_new,
    details={"shirt_color": "gray"},
    supersedes_fields={b_old: ["shirt_color"]},
)
assert b_new

b = w.view("npc_b", current_only=True)
c = w.view("npc_c", current_only=True)
print("NPC_B CURRENT:", [i["details"] for i in b.items])
print("NPC_C CURRENT:", [i["details"] for i in c.items])
assert b.has("shirt_color", "gray")
assert not b.has("shirt_color", "blue")
assert b.has("direction", "west")
assert c.has("shirt_color", "blue")
assert not c.has("shirt_color", "gray")
assert c.has("direction", "west")
print("BRANCH_ISOLATION=PASS")

print("\nINDEPENDENT HISTORIES")
print("NPC_B HISTORY:")
for item in w.view("npc_b", include_status=True).items:
    print(" ", item["id"], item["details"], "superseded_fields=", item["superseded_fields"])
print("NPC_C HISTORY:")
for item in w.view("npc_c", include_status=True).items:
    print(" ", item["id"], item["details"], "superseded_fields=", item["superseded_fields"])
assert [i["id"] for i in w.view("npc_c", current_only=True).items] == [c_old]
print("HISTORY_BRANCH_INDEPENDENCE=PASS")

restored = KnowledgeWorld.restore(w.snapshot())
assert restored.snapshot() == w.snapshot()
assert restored.view("npc_b", current_only=True).has("shirt_color", "gray")
assert restored.view("npc_c", current_only=True).has("shirt_color", "blue")
print("SNAPSHOT_BRANCH_ISOLATION=PASS")
print("BRANCHING_CORRECTION_DEMO=PASS")
print("LLM_CALLS=0")
