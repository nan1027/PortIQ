
import numpy as np


def calculate_performance_metrics(
    portfolio_values: list[float],
    risk_free_rate: float = 0.02,
    periods_per_year: int = 12
) -> dict:

    values = np.asarray(portfolio_values, dtype=float)

    if len(values) < 2:
        raise ValueError("At least two portfolio values are required.")

    if not np.all(np.isfinite(values)) or np.any(values <= 0):
        raise ValueError("Portfolio values must be finite and positive.")

    if periods_per_year <= 0:
        raise ValueError("Periods per year must be positive.")

    monthly_returns = values[1:] / values[:-1] - 1

    periods = len(monthly_returns)

    total_return = values[-1] / values[0] - 1

    cagr = (values[-1] / values[0]) ** (
        periods_per_year / periods
    ) - 1

    annualized_volatility = (
        np.std(monthly_returns, ddof=1) *
        np.sqrt(periods_per_year)
        if periods > 1 else 0.0
    )

    excess_returns = monthly_returns - (
        risk_free_rate / periods_per_year
    )

    if np.std(monthly_returns, ddof=1) > 0 if periods > 1 else False:
        sharpe_ratio = (
            np.mean(excess_returns) /
            np.std(monthly_returns, ddof=1)
        ) * np.sqrt(periods_per_year)
    else:
        sharpe_ratio = 0.0

    running_peak = np.maximum.accumulate(values)

    drawdowns = (values - running_peak) / running_peak

    max_drawdown = abs(float(np.min(drawdowns)))

    historical_var_95 = max(
        0.0,
        -float(np.percentile(monthly_returns, 5))
    )

    return {
        "total_return": float(total_return),
        "cagr": float(cagr),
        "annualized_volatility": float(annualized_volatility),
        "sharpe_ratio": float(sharpe_ratio),
        "max_drawdown": float(max_drawdown),
        "historical_var_95": float(historical_var_95)
    }
