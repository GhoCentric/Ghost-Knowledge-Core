from demo.witness_dispatch_officer import run_scenario


def test_witness_dispatch_officer_integration_proof():
    result = run_scenario()

    assert result["pass"] is True
    assert all(result["gates"].values())
    assert result["forbidden_vehicle_forward"]["ok"] is False

    officer_a = result["final"]["officer_a"]
    officer_b = result["final"]["officer_b"]

    assert any(item.get("shirt") == "gray" for item in officer_a)
    assert any(item.get("shirt") == "gray" for item in officer_b)
    assert any(item.get("vehicle") == "red_sedan" for item in officer_a)
    assert not any("vehicle" in item for item in officer_b)
