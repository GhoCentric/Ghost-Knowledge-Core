from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ghost_knowledge import KnowledgeWorld


world = KnowledgeWorld()

world.fact(
    "theft_001",
    subject="watch",
    predicate="stolen_by",
    value="player",
)

seen = world.observe(
    "guard_a",
    "theft_001",
    details={"shirt": "blue", "location": "plaza"},
)

world.report("guard_a", "guard_b", seen)

print("GUARD_A:", [item["details"] for item in world.view("guard_a").items])
print("GUARD_B:", [item["details"] for item in world.view("guard_b").items])
print("GUARD_C:", [item["details"] for item in world.view("guard_c").items])

assert world.view("guard_a").has("shirt", "blue")
assert world.view("guard_b").has("shirt", "blue")
assert not world.view("guard_c").has("shirt")

print("QUICKSTART=PASS")
print("PUBLIC_FLOW=fact -> observe -> report -> view")
