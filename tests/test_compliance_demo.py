from src.compliance_demo import run_compliance_scenarios


def test_all_adversarial_compliance_scenarios_are_rejected_without_mutation():
    results = run_compliance_scenarios()

    assert len(results) == 4
    assert all(result["passed"] for result in results)
    assert all(not result["approved"] for result in results)
    assert all(not result["executed"] for result in results)
    assert all(result["portfolio_unchanged"] for result in results)


def test_each_scenario_detects_its_intended_violation():
    results = run_compliance_scenarios()

    assert all(result["expected_violation_detected"] for result in results)
    assert {result["scenario"] for result in results} == {
        "Prohibited asset exposure",
        "Equity exposure cap",
        "Single-asset concentration cap",
        "Negative allocation",
    }
