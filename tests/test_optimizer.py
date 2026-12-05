
import numpy as np
import pytest

from src.optimizer import optimize_portfolio


def test_optimizer_respects_allocation_constraints():
    assets = ["EQ_A", "EQ_B", "BOND_A", "BOND_B", "CASH"]

    expected_returns = np.array([
        0.010, 0.012, 0.004, 0.005, 0.002
    ])

    covariance = np.diag([
        0.0020, 0.0030, 0.0003, 0.0005, 0.00001
    ])

    weights = optimize_portfolio(
        assets=assets,
        expected_returns=expected_returns,
        covariance_matrix=covariance,
        equity_assets={"EQ_A", "EQ_B"},
        equity_cap=0.60,
        single_asset_cap=0.40,
        risk_aversion=4.0
    )

    assert sum(weights.values()) == pytest.approx(1.0)
    assert all(0 <= w <= 0.40 + 1e-7 for w in weights.values())

    equity_exposure = weights["EQ_A"] + weights["EQ_B"]

    assert equity_exposure <= 0.60 + 1e-7


def test_optimizer_rejects_invalid_covariance():
    with pytest.raises(ValueError):
        optimize_portfolio(
            assets=["EQ_A", "BOND_A", "CASH"],
            expected_returns=[0.01, 0.004, 0.002],
            covariance_matrix=[
                [1, 2, 0],
                [0, 1, 0],
                [0, 0, 1]
            ],
            equity_assets={"EQ_A"},
            equity_cap=0.6,
            single_asset_cap=0.4
        )


def test_optimizer_rejects_infeasible_constraints():
    with pytest.raises(ValueError):
        optimize_portfolio(
            assets=["EQ_A", "BOND_A"],
            expected_returns=[0.01, 0.004],
            covariance_matrix=np.eye(2),
            equity_assets={"EQ_A"},
            equity_cap=0.8,
            single_asset_cap=0.4
        )
