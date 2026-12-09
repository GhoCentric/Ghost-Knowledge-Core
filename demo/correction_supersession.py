from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ghost_knowledge import KnowledgeWorld


def show(title, view):
    print(title)
    for item in view.items:
        status = "CURRENT" if item.get("current", True) else f"SUPERSEDED_BY={item['superseded_by']}"
        source = "direct observation" if item.get("source_actor") is None else f"report from {item['source_actor']}"
        print(f"  {item['id']} [{status}] via {source}: {item['details']}")
    if not view.items:
        print("  nothing")


def main():
    w = KnowledgeWorld()
    w.fact(
        "theft_001",
        subject="watch_17",
        predicate="taken_by",
        value="player",
        metadata={"actual_shirt_color": "navy_blue"},
    )

    obs_a = w.observe("npc_a", "theft_001", details={"shirt_color": "blue"})
    obs_b = w.observe("npc_b", "theft_001", details={"shirt_color": "gray"})
    rep_a = w.report("npc_a", "police", obs_a)
    rep_b = w.report("npc_b", "police", obs_b)

    print("CONFLICT IS NOT CORRECTION")
    show("POLICE HISTORY", w.view("police", include_status=True))
    print("  both witness accounts remain current because the host has not superseded either one")

    direct = w.observe(
        "police",
        "theft_001",
        details={"shirt_color": "navy_blue", "basis": "direct_police_observation"},
        supersedes=[rep_a, rep_b],
    )

    print("\nHOST EXPLICITLY SUPERSEDES BOTH OLDER DESCRIPTIONS")
    show("POLICE HISTORY", w.view("police", include_status=True))
    show("POLICE CURRENT VIEW", w.view("police", current_only=True, include_status=True))

    truth = w.truth("theft_001")
    assert truth["metadata"]["actual_shirt_color"] == "navy_blue"
    assert [item["id"] for item in w.view("police", current_only=True).items] == [direct]

    restored = KnowledgeWorld.restore(w.snapshot())
    assert restored.snapshot() == w.snapshot()
    assert restored.view("police", current_only=True).items == w.view("police", current_only=True).items

    print("\nIMPORTANT")
    print("  conflicting reports did not overwrite each other automatically")
    print("  Knowledge Core did not decide blue vs gray")
    print("  host explicitly declared the later direct observation as superseding both older records")
    print("  superseded records remain in history/provenance")
    print("  no confidence score, belief decay, or behavior decision was introduced")
    print("\nCORRECTION_SUPERSESSION_DEMO=PASS")
    print("SNAPSHOT_ROUNDTRIP=PASS")
    print("LLM_CALLS=0")


if __name__ == "__main__":
    main()
