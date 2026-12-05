import numpy as np
import pytest

from src.agents import AllocationAgent, ComplianceAgent, ExecutionAgent
from src.config import ASSETS
from src.models import Client, Portfolio


def _stress_parameters():
    names = list(ASSETS)
    # Strongly different expected returns and a high-volatility covariance.
    expected = np.array([
        0.035 if ASSETS[name]["class"] == "equity" else 0.002
        for name in names
    ], dtype=float)
    vols = np.array([
        0.12 if ASSETS[name]["class"] == "equity" else 0.025
        for name in names
    ])
    corr = np.full((len(names), len(names)), 0.25)
    np.fill_diagonal(corr, 1.0)
    covariance = np.outer(vols, vols) * corr
    return expected, covariance


@pytest.mark.parametrize("profile", ["conservative", "moderate", "aggressive", "income"])
def test_all_profiles_remain_suitable_under_stress_parameters(profile):
    expected, covariance = _stress_parameters()
    client = Client(f"STRESS_{profile}", profile)
    target = AllocationAgent().propose_optimized(client, expected, covariance)

    ok, errors = ComplianceAgent().validate(client, target)
    assert ok, errors
    assert abs(sum(target.values()) - 1.0) < 1e-7
    assert all(np.isfinite(value) and value >= 0 for value in target.values())


def test_unknown_client_profile_fails_closed_in_compliance():
    client = Client("UNKNOWN", "ultra-risky")
    ok, errors = ComplianceAgent().validate(client, {"CASH": 1.0})
    assert not ok
    assert errors == ["unknown client risk profile"]


def test_unknown_client_profile_fails_closed_in_optimizer():
    expected, covariance = _stress_parameters()
    client = Client("UNKNOWN", "ultra-risky")
    with pytest.raises(ValueError, match="Unknown client risk profile"):
        AllocationAgent().propose_optimized(client, expected, covariance)


@pytest.mark.parametrize("portfolio", [
    Portfolio("BAD_NAN", float("nan"), {}),
    Portfolio("BAD_NEG_CASH", -1.0, {"BOND_GOV": 2.0}),
    Portfolio("BAD_NEG_HOLDING", 10.0, {"BOND_GOV": -1.0}),
    Portfolio("BAD_UNKNOWN", 10.0, {"NOT_AN_ASSET": 1.0}),
    Portfolio("BAD_INF", 10.0, {"BOND_GOV": float("inf")}),
])
def test_corrupted_existing_portfolio_is_not_executed(portfolio):
    client = Client(portfolio.client_id, "moderate")
    before_cash = portfolio.cash
    before_holdings = dict(portfolio.holdings)
    execution = ExecutionAgent()

    ok, errors = execution.execute(
        portfolio, {"CASH": 1.0}, ComplianceAgent(), client
    )

    assert not ok
    assert errors == ["invalid existing portfolio state"]
    if isinstance(before_cash, float) and np.isnan(before_cash):
        assert np.isnan(portfolio.cash)
    else:
        assert portfolio.cash == before_cash
    assert portfolio.holdings == before_holdings
    assert execution.last_trade["transaction_cost"] == 0.0


def test_valid_portfolio_can_rebalance_away_from_previously_prohibited_asset():
    client = Client("CLEANUP", "moderate", prohibited_assets={"GOLD"})
    portfolio = Portfolio("CLEANUP", 0.0, {"GOLD": 100.0})
    ok, errors = ExecutionAgent().execute(
        portfolio,
        {"EQ_INDEX": 0.25, "EQ_VALUE": 0.10, "EQ_INTL": 0.10,
         "BOND_GOV": 0.20, "BOND_CORP": 0.10, "CASH": 0.15, "REIT": 0.10},
        ComplianceAgent(), client
    )
    assert ok, errors
    assert "GOLD" not in portfolio.holdings
    assert portfolio.cash > 0
