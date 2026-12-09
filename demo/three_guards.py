from pathlib import Path
import sys

# Allow this demo to run directly from the unpacked product folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ghost_knowledge import KnowledgeWorld


def print_view(world, actor):
    view = world.view(actor)
    print(f"\n{actor.upper()}")
    if not view.items:
        print("  knows: nothing about the incident")
        return
    for item in view.items:
        origin = "direct observation" if item["kind"] == "observation" else f"report from {item['source_actor']}"
        print(f"  via {origin}: {item['details']}")


def main():
    world = KnowledgeWorld()
    world.fact("incident_001", subject="vault", predicate="entered_by", value="player")

    # Guard A directly sees only a red-jacketed person enter the east vault corridor.
    seen = world.observe(
        "guard_a",
        "incident_001",
        details={"suspect_description": "red_jacket", "location": "east_vault_corridor"},
    )

    # A radios B only the description and location A actually possesses.
    world.report("guard_a", "guard_b", seen)

    # Guard C received no observation and no report.
    for actor in ("guard_a", "guard_b", "guard_c"):
        print_view(world, actor)

    print("\nHOST TRUTH (not in any actor view):")
    print(" ", world.truth("incident_001"))

    print("\nMISINFORMATION DEMO")
    world.fact("movement_001", subject="player", predicate="moved_to", value="east_exit")
    mistaken = world.observe("guard_a", "movement_001", details={"reported_direction": "west_exit"})
    world.report("guard_a", "guard_b", mistaken)
    print("  actual host truth: east_exit")
    print("  guard_b received: west_exit")
    print("  guard_c still received: nothing")

    # Save/restore should be exact.
    restored = KnowledgeWorld.restore(world.snapshot())
    assert restored.snapshot() == world.snapshot()
    print("\nSNAPSHOT_ROUNDTRIP=PASS")
    print("LLM_CALLS=0")


if __name__ == "__main__":
    main()
