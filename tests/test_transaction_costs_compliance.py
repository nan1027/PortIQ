import numpy as np
import pytest

from src.agents import AllocationAgent, ComplianceAgent, ExecutionAgent, MarketDataAgent
from src.config import ASSETS
from src.models import Client, Portfolio
from src.simulation import SimulationOrchestrator


def test_optimizer_excludes_client_prohibited_assets_at_source():
    market = MarketDataAgent(seed=51)
    for _ in range(5):
        market.monthly_returns()
    expected, covariance = market.estimate_parameters()

    client = Client("RESTRICTED", "moderate", prohibited_assets={"GOLD", "EQ_TECH"})
    weights = AllocationAgent().propose_optimized(client, expected, covariance)

    assert weights["GOLD"] == pytest.approx(0.0, abs=1e-10)
    assert weights["EQ_TECH"] == pytest.approx(0.0, abs=1e-10)
    ok, violations = ComplianceAgent().validate(client, weights)
    assert ok, violations


def test_optimizer_reports_infeasible_restrictions():
    market = MarketDataAgent(seed=52)
    expected, covariance = market.estimate_parameters()
    # With only one permitted non-equity asset capped at 35%, a 60% equity
    # cap cannot make the remaining 40% non-equity allocation feasible.
    prohibited = set(ASSETS) - {"EQ_INDEX", "CASH"}
    client = Client("TOO_RESTRICTED", "moderate", prohibited_assets=prohibited)

    with pytest.raises(ValueError, match="infeasible"):
        AllocationAgent().propose_optimized(client, expected, covariance)


def test_execution_deducts_transaction_cost_and_records_turnover():
    client = Client("COST", "moderate")
    portfolio = Portfolio("COST", 100_000.0)
    target = {"EQ_INDEX": 0.25, "EQ_VALUE": 0.10, "EQ_INTL": 0.10,
              "BOND_GOV": 0.20, "BOND_CORP": 0.10, "GOLD": 0.05,
              "CASH": 0.10, "REIT": 0.10}
    execution = ExecutionAgent(transaction_cost_rate=0.001)

    ok, errors = execution.execute(portfolio, target, ComplianceAgent(), client)

    assert ok, errors
    assert execution.last_trade["turnover"] == pytest.approx(0.90)
    assert execution.last_trade["transaction_cost"] == pytest.approx(90.0)
    assert portfolio.total_value == pytest.approx(99_910.0)
    assert execution.last_trade["value_after"] == pytest.approx(99_910.0)


def test_rejected_trade_does_not_change_portfolio_or_charge_cost():
    client = Client("REJECT", "moderate", prohibited_assets={"EQ_INDEX"})
    portfolio = Portfolio("REJECT", 50.0, {"BOND_GOV": 50.0})
    before = (portfolio.cash, dict(portfolio.holdings))
    execution = ExecutionAgent()

    ok, errors = execution.execute(
        portfolio, {"EQ_INDEX": 0.2, "CASH": 0.8},
        ComplianceAgent(), client
    )

    assert not ok
    assert "prohibited asset exposure" in errors
    assert (portfolio.cash, portfolio.holdings) == before
    assert execution.last_trade["transaction_cost"] == 0.0


@pytest.mark.parametrize("weights, expected_error", [
    ({"EQ_INDEX": float("nan"), "CASH": 1.0}, "non-finite allocation"),
    ({"EQ_INDEX": -0.1, "CASH": 1.1}, "negative allocation"),
    ({"EQ_INDEX": "not-a-number", "CASH": 1.0}, "non-numeric allocation"),
])
def test_compliance_rejects_adversarial_weight_values(weights, expected_error):
    ok, errors = ComplianceAgent().validate(Client("BAD", "moderate"), weights)
    assert not ok
    assert expected_error in errors


def test_simulation_reports_costs_and_turnover():
    sim = SimulationOrchestrator(client_count=8, months=4, seed=61)
    history = sim.run()
    summary = sim.summary(history)

    assert summary["approved_rebalances"] == 32
    assert summary["rejected_rebalances"] == 0
    assert summary["total_transaction_costs"] > 0
    assert 0 <= summary["average_one_way_turnover"] <= 1
    assert all(row["transaction_cost"] >= 0 for row in sim.audit_log)
