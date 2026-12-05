from copy import deepcopy
from src.config import PROFILES, TOLERANCE
from src.models import Client, Portfolio
from src.agents import ComplianceAgent, ExecutionAgent
from src.simulation import SimulationOrchestrator

def test_all_profile_targets_pass_compliance():
    checker = ComplianceAgent()
    for profile, config in PROFILES.items():
        client = Client("C1", profile)
        ok, errors = checker.validate(client, config["target"])
        assert ok, errors

def test_rejected_execution_does_not_mutate_portfolio():
    client = Client("C1", "conservative", prohibited_assets={"EQ_INDEX"})
    portfolio = Portfolio("C1", 50.0, {"BOND_GOV": 50.0})
    before = deepcopy(portfolio)
    bad_target = {"EQ_INDEX": 0.8, "CASH": 0.2}
    ok, _ = ExecutionAgent().execute(portfolio, bad_target, ComplianceAgent(), client)
    assert not ok
    assert portfolio == before

def test_simulation_covers_50_accounts_for_24_months_and_no_rejections():
    sim = SimulationOrchestrator(client_count=50, months=24, seed=7)
    history = sim.run()
    assert len(history) == 50 * 24
    assert len(sim.audit_log) == 50 * 24
    assert all(row["approved"] for row in sim.audit_log)
    for portfolio in sim.portfolios.values():
        assert portfolio.cash >= -TOLERANCE
        assert all(value >= -TOLERANCE for value in portfolio.holdings.values())
        assert abs(sum(portfolio.weights().values()) - 1.0) < 1e-6
