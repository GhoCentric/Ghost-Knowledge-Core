from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ghost_knowledge import KnowledgeWorld

w = KnowledgeWorld()
w.fact(
    "theft_001",
    subject="suspect",
    predicate="description",
    value={"shirt_color": "navy", "direction": "west"},
)

old_a = w.observe(
    "npc_a",
    "theft_001",
    details={"shirt_color": "blue", "direction": "west"},
)
old_b = w.report("npc_a", "npc_b", old_a)

new_a = w.observe(
    "npc_a",
    "theft_001",
    details={"shirt_color": "gray"},
    supersedes_fields={old_a: ["shirt_color"]},
)

to_c = w.report("npc_a", "npc_c", new_a)
via_c = w.report(
    "npc_c",
    "npc_b",
    to_c,
    details={"shirt_color": "gray"},
    supersedes_fields={old_b: ["shirt_color"]},
)

print("AFTER INDIRECT CORRECTION")
print("NPC_B CURRENT:", [item["details"] for item in w.view("npc_b", current_only=True).items])

late_direct = w.report(
    "npc_a",
    "npc_b",
    new_a,
    details={"shirt_color": "gray"},
    supersedes_fields={old_b: ["shirt_color"]},
)

print("\nLATE DIRECT DELIVERY")
print("NPC_B CURRENT:", [item["details"] for item in w.view("npc_b", current_only=True).items])
history = w.view("npc_b", include_status=True).items
for item in history:
    print(
        " ",
        item["id"],
        item["details"],
        "source=", item.get("source_actor"),
        "equivalent_to=", item.get("equivalent_to"),
        "current=", item.get("current"),
    )

retry = w.report(
    "npc_a",
    "npc_b",
    new_a,
    details={"shirt_color": "gray"},
    supersedes_fields={old_b: ["shirt_color"]},
)
assert retry == late_direct
assert [item["details"] for item in w.view("npc_b", current_only=True).items] == [
    {"direction": "west"},
    {"shirt_color": "gray"},
]
assert any(item["id"] == late_direct and item["equivalent_to"] == via_c for item in history)

restored = KnowledgeWorld.restore(w.snapshot())
assert restored.snapshot() == w.snapshot()

print("\nOUT_OF_ORDER_CORRECTION=PASS")
print("LATE_DELIVERY_PROVENANCE_PRESERVED=PASS")
print("NO_DUPLICATE_CURRENT_STATE=PASS")
print("LATE_DELIVERY_RETRY_IDEMPOTENT=PASS")
print("SNAPSHOT_ROUNDTRIP=PASS")
print("LLM_CALLS=0")
