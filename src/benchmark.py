"""Risk-profile-aware benchmarking for the PortIQ synthetic simulation."""
from __future__ import annotations

from collections import defaultdict

from .config import INITIAL_CAPITAL
from .metrics import calculate_performance_metrics


def build_profile_benchmark(history: list[dict], clients: list) -> list[dict]:
    """Compare restricted and unrestricted clients within each risk profile.

    Metrics are calculated per account first and then averaged within each
    profile/restriction group. This avoids pooling monthly returns across
    accounts and makes the comparison less confounded by profile mix.
    """
    rows_by_client = defaultdict(list)
    for row in history:
        rows_by_client[row["client_id"]].append(row)

    groups = defaultdict(list)
    for client in clients:
        rows = sorted(
            rows_by_client.get(client.client_id, []),
            key=lambda row: row["month"],
        )
        if len(rows) < 2:
            continue

        values = [INITIAL_CAPITAL] + [
            float(row["portfolio_value"]) for row in rows
        ]
        metrics = calculate_performance_metrics(values)
        key = (client.profile, bool(client.prohibited_assets))
        groups[key].append((client, metrics, values[-1]))

    result = []
    metric_names = (
        "total_return",
        "cagr",
        "annualized_volatility",
        "sharpe_ratio",
        "max_drawdown",
        "historical_var_95",
    )

    for (profile, restricted), accounts in sorted(groups.items()):
        record = {
            "profile": profile,
            "restriction_status": "Restricted" if restricted else "Unrestricted",
            "accounts": len(accounts),
            "average_ending_value": sum(item[2] for item in accounts) / len(accounts),
        }
        for metric in metric_names:
            record[f"average_{metric}"] = (
                sum(item[1][metric] for item in accounts) / len(accounts)
            )
        result.append(record)

    return result


def validate_restriction_audit(audit_log: list[dict], clients: list) -> dict:
    """Count audited prohibited-asset exposures in targets and post-trade holdings."""
    restrictions = {
        client.client_id: set(client.prohibited_assets)
        for client in clients
        if client.prohibited_assets
    }
    restricted_decisions = 0
    target_breaches = 0
    post_trade_breaches = 0

    for row in audit_log:
        prohibited = restrictions.get(row["client_id"], set())
        if not prohibited:
            continue
        restricted_decisions += 1
        target = row.get("target_weights", {})
        post_trade = row.get("post_trade_weights", {})
        if any(float(target.get(asset, 0.0)) > 1e-8 for asset in prohibited):
            target_breaches += 1
        if any(float(post_trade.get(asset, 0.0)) > 1e-8 for asset in prohibited):
            post_trade_breaches += 1

    return {
        "restricted_client_decisions": restricted_decisions,
        "target_restriction_breaches": target_breaches,
        "post_trade_restriction_breaches": post_trade_breaches,
        "passed": target_breaches == 0 and post_trade_breaches == 0,
    }
