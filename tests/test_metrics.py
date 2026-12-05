
import pytest

from src.metrics import calculate_performance_metrics


def test_metrics_return_expected_keys():
    result = calculate_performance_metrics(
        [100000, 102000, 104000, 103000]
    )

    expected = {
        "total_return",
        "cagr",
        "annualized_volatility",
        "sharpe_ratio",
        "max_drawdown",
        "historical_var_95"
    }

    assert set(result.keys()) == expected


def test_maximum_drawdown():
    result = calculate_performance_metrics(
        [100, 120, 90, 110]
    )

    assert result["max_drawdown"] == pytest.approx(0.25)


def test_total_return():
    result = calculate_performance_metrics(
        [100, 110, 120]
    )

    assert result["total_return"] == pytest.approx(0.20)


def test_invalid_portfolio_values():
    with pytest.raises(ValueError):
        calculate_performance_metrics([100, 0])


def test_insufficient_data():
    with pytest.raises(ValueError):
        calculate_performance_metrics([100])
