import numpy as np
from scipy.optimize import minimize


def _fill_with_cap(indices, budget, cap, output):
    """Allocate a budget across indices without exceeding the per-asset cap."""
    remaining = float(budget)
    available = list(indices)
    while available and remaining > 1e-10:
        share = remaining / len(available)
        saturated = []
        for index in available:
            room = cap - output[index]
            addition = min(share, room)
            output[index] += addition
            remaining -= addition
            if room <= share + 1e-10:
                saturated.append(index)
        if not saturated and remaining > 1e-10:
            # Floating-point remainder after equal distribution.
            index = available[-1]
            addition = min(remaining, cap - output[index])
            output[index] += addition
            remaining -= addition
        available = [i for i in available if i not in saturated]
    if remaining > 1e-7:
        raise ValueError("Allocation constraints are infeasible.")
    return output


def optimize_portfolio(
    assets,
    expected_returns,
    covariance_matrix,
    equity_assets,
    equity_cap,
    single_asset_cap,
    risk_aversion=4.0,
    prohibited_assets=None
):
    """
    Long-only mean-variance optimizer.

    Returns and covariance are monthly. Prohibited assets receive a hard
    zero-weight bound inside the optimizer, not merely a post-hoc rejection.
    """
    n = len(assets)
    mu = np.asarray(expected_returns, dtype=float)
    cov = np.asarray(covariance_matrix, dtype=float)
    prohibited = set(prohibited_assets or ())

    if n == 0 or len(set(assets)) != n or mu.shape != (n,) or cov.shape != (n, n):
        raise ValueError("Invalid asset list or matrix dimensions.")
    if not np.all(np.isfinite(mu)) or not np.all(np.isfinite(cov)):
        raise ValueError("Inputs must contain finite values.")
    if not np.allclose(cov, cov.T, atol=1e-10):
        raise ValueError("Covariance matrix must be symmetric.")
    if np.linalg.eigvalsh(cov).min() < -1e-8:
        raise ValueError("Covariance matrix must be positive semidefinite.")
    if not 0 < equity_cap <= 1:
        raise ValueError("Invalid equity exposure cap.")
    if not 0 < single_asset_cap <= 1:
        raise ValueError("Invalid single asset cap.")
    if not np.isfinite(risk_aversion) or risk_aversion <= 0:
        raise ValueError("Risk aversion must be positive and finite.")
    if not set(equity_assets).issubset(set(assets)):
        raise ValueError("Unknown equity asset.")
    if not prohibited.issubset(set(assets)):
        raise ValueError("Unknown prohibited asset.")

    equity_indices = [i for i, a in enumerate(assets) if a in equity_assets]
    non_equity_indices = [i for i, a in enumerate(assets) if a not in equity_assets]
    allowed_equity = [i for i in equity_indices if assets[i] not in prohibited]
    allowed_non_equity = [i for i in non_equity_indices if assets[i] not in prohibited]

    equity_capacity = len(allowed_equity) * single_asset_cap
    non_equity_capacity = len(allowed_non_equity) * single_asset_cap
    max_feasible = min(equity_cap, equity_capacity) + non_equity_capacity
    if max_feasible < 1.0 - 1e-10:
        raise ValueError("Constraints are infeasible with the prohibited assets.")

    # Construct a feasible starting point: use as much non-equity as possible
    # while keeping the equity allocation at or below its cap.
    equity_budget = max(0.0, 1.0 - non_equity_capacity)
    if equity_budget > equity_cap:
        raise ValueError("Constraints are infeasible with the prohibited assets.")
    non_equity_budget = 1.0 - equity_budget

    initial = np.zeros(n, dtype=float)
    _fill_with_cap(allowed_non_equity, non_equity_budget, single_asset_cap, initial)
    _fill_with_cap(allowed_equity, equity_budget, single_asset_cap, initial)

    def objective(weights):
        return -float(np.dot(weights, mu)) + risk_aversion * float(weights @ cov @ weights)

    constraints = [
        {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
        {"type": "ineq", "fun": lambda w: equity_cap - np.sum(w[equity_indices])},
    ]
    bounds = [
        (0.0, 0.0) if asset in prohibited else (0.0, single_asset_cap)
        for asset in assets
    ]

    result = minimize(
        objective, initial, method="SLSQP", bounds=bounds,
        constraints=constraints, options={"maxiter": 1000, "ftol": 1e-12}
    )
    if not result.success:
        raise RuntimeError(f"Optimization failed: {result.message}")

    weights = np.asarray(result.x, dtype=float)
    if (not np.all(np.isfinite(weights))
            or np.min(weights) < -1e-7
            or abs(float(weights.sum()) - 1.0) > 1e-6
            or float(weights[equity_indices].sum()) > equity_cap + 1e-6
            or any(weights[i] > single_asset_cap + 1e-6 for i in range(n))
            or any(weights[i] > 1e-8 for i, a in enumerate(assets) if a in prohibited)):
        raise RuntimeError("Optimizer returned a solution outside hard constraints.")

    weights = np.maximum(weights, 0.0)
    weights /= weights.sum()
    return {asset: float(weight) for asset, weight in zip(assets, weights)}
