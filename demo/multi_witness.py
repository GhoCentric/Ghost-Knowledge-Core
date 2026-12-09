from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ghost_knowledge import KnowledgeError, KnowledgeWorld


def show(world, actor):
    print(f"\n{actor.upper()}")
    items = world.view(actor).items
    if not items:
        print("  knows: nothing about the theft")
        return
    for item in items:
        if item["kind"] == "observation":
            origin = "direct observation"
        else:
            origin = f"report from {item['source_actor']}"
        print(f"  via {origin}: {item['details']}")


def main():
    world = KnowledgeWorld()
    world.fact(
        "theft_001",
        subject="watch_17",
        predicate="taken_by",
        value="player",
        metadata={"actual_shirt_color": "navy_blue"},
    )

    # The host game's perception system supplies three different experiences
    # of the same underlying theft. Knowledge Core preserves them as-is.
    obs_a = world.observe(
        "npc_a",
        "theft_001",
        details={"saw_theft": True, "shirt_color": "blue", "location": "display_case"},
    )
    obs_b = world.observe(
        "npc_b",
        "theft_001",
        details={"saw_theft": True, "shirt_color": "gray", "location": "display_case"},
    )
    world.observe(
        "npc_c",
        "theft_001",
        details={"saw_theft": False, "heard_alarm": True},
    )

    print("MULTI-WITNESS THEFT")
    for actor in ("npc_a", "npc_b", "npc_c"):
        show(world, actor)

    print("\nHOST BEHAVIOR DECISIONS (outside Knowledge Core)")
    print("  npc_a chooses to call police")
    print("  npc_b chooses not to report yet")
    print("  npc_c tells security only that an alarm sounded")

    # Only actions chosen by the host game become report() calls.
    police_a = world.report(
        "npc_a",
        "police",
        obs_a,
        details={"saw_theft": True, "shirt_color": "blue"},
    )
    obs_c = world.view("npc_c").items[0]["id"]
    world.report("npc_c", "security", obs_c, details={"heard_alarm": True})

    show(world, "police")
    show(world, "security")

    print("\nLATER: police interviews npc_b")
    world.report(
        "npc_b",
        "police",
        obs_b,
        details={"saw_theft": True, "shirt_color": "gray"},
    )
    show(world, "police")

    print("\nIMPORTANT")
    print("  one world event: theft_001")
    print("  independent witness payloads remain different: blue vs gray")
    print("  npc_b reported only when the host game chose that behavior")
    print("  Knowledge Core did not decide which shirt color was correct")
    print("  authoritative host truth remains separate:", world.truth("theft_001"))

    # The report lineage cannot be sent back into its own chain.
    try:
        world.report("police", "npc_a", police_a)
    except KnowledgeError:
        print("  provenance telephone-loop prevention: PASS")
    else:
        raise AssertionError("cycle prevention failed")

    restored = KnowledgeWorld.restore(world.snapshot())
    assert restored.snapshot() == world.snapshot()
    print("\nMULTI_WITNESS_DEMO=PASS")
    print("SNAPSHOT_ROUNDTRIP=PASS")
    print("LLM_CALLS=0")


if __name__ == "__main__":
    main()
