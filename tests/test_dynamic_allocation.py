import numpy as np

from src.agents import MarketDataAgent, AllocationAgent, ComplianceAgent
from src.config import ASSETS
from src.models import Client
from src.simulation import SimulationOrchestrator


def test_market_parameter_estimates_have_valid_shapes_and_values():
    market = MarketDataAgent(seed=21)
    for _ in range(8):
        market.monthly_returns()
    expected, covariance = market.estimate_parameters()

    assert expected.shape == (len(ASSETS),)
    assert covariance.shape == (len(ASSETS), len(ASSETS))
    assert np.all(np.isfinite(expected))
    assert np.all(np.isfinite(covariance))
    assert np.allclose(covariance, covariance.T, atol=1e-10)
    assert np.linalg.eigvalsh(covariance).min() >= -1e-8


def test_optimized_allocation_passes_profile_compliance():
    market = MarketDataAgent(seed=9)
    for _ in range(12):
        market.monthly_returns()
    expected, covariance = market.estimate_parameters()

    allocator = AllocationAgent()
    checker = ComplianceAgent()
    for profile in ("conservative", "moderate", "aggressive", "income"):
        client = Client("TEST", profile)
        weights = allocator.propose_optimized(client, expected, covariance)
        approved, errors = checker.validate(client, weights)
        assert approved, errors
        assert abs(sum(weights.values()) - 1.0) < 1e-7


def test_integrated_simulation_uses_optimizer_and_completes_accounts():
    sim = SimulationOrchestrator(client_count=8, months=6, seed=17)
    history = sim.run()

    assert len(history) == 48
    assert len(sim.allocation_history) == 48
    assert all(row["approved"] for row in sim.allocation_history)
    assert all(
        abs(sum(row["weights"].values()) - 1.0) < 1e-7
        for row in sim.allocation_history
    )
