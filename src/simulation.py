from .config import CLIENT_COUNT, MONTHS, INITIAL_CAPITAL, SEED, PROFILES
from .models import Client, Portfolio
from .agents import (
    MarketDataAgent, PortfolioAnalysisAgent, AllocationAgent,
    ComplianceAgent, ExecutionAgent, ReportingAgent
)
from .metrics import calculate_performance_metrics


def build_clients(client_count=CLIENT_COUNT):
    """Create a deterministic client set with suitability restrictions.

    Every second synthetic client receives one profile-aware prohibited asset.
    The restrictions are intentionally modest so each profile retains a
    feasible investment universe under the configured allocation constraints.
    """
    profiles = list(PROFILES)
    prohibited_by_profile = {
        "conservative": "EQ_INDEX",
        "moderate": "EQ_TECH",
        "aggressive": "EQ_TECH",
        "income": "EQ_INDEX",
    }

    clients = []
    for i in range(client_count):
        profile = profiles[i % len(profiles)]
        prohibited_assets = set()
        cycle_index = i // len(profiles)
        profile_index = i % len(profiles)
        if (cycle_index + profile_index) % 2 == 0:
            prohibited_assets.add(prohibited_by_profile[profile])

        clients.append(
            Client(
                f"CLIENT_{i+1:03d}",
                profile,
                prohibited_assets=prohibited_assets,
            )
        )
    return clients


class SimulationOrchestrator:
    def __init__(self, client_count=CLIENT_COUNT, months=MONTHS, seed=SEED):
        if client_count <= 0:
            raise ValueError("client_count must be positive.")
        if months <= 0:
            raise ValueError("months must be positive.")

        self.client_count, self.months, self.seed = client_count, months, seed
        self.market = MarketDataAgent(seed)
        self.analysis = PortfolioAnalysisAgent()
        self.allocation = AllocationAgent()
        self.compliance = ComplianceAgent()
        self.execution = ExecutionAgent()
        self.reporting = ReportingAgent()
        self.clients = build_clients(client_count)
        self.portfolios = {
            c.client_id: Portfolio(c.client_id, INITIAL_CAPITAL)
            for c in self.clients
        }
        self.audit_log = []
        self.allocation_history = []

    def run(self):
        history = []
        for month in range(1, self.months + 1):
            expected_returns, covariance = self.market.estimate_parameters()
            allocation_cache = {}
            for client in self.clients:
                portfolio = self.portfolios[client.client_id]
                current_weights = dict(portfolio.weights())
                value_before_decision = float(portfolio.total_value)
                cache_key = (
                    client.profile,
                    tuple(sorted(client.prohibited_assets))
                )
                if cache_key not in allocation_cache:
                    try:
                        allocation_cache[cache_key] = (
                            self.allocation.propose_optimized(
                                client, expected_returns, covariance
                            ), []
                        )
                    except (ValueError, RuntimeError) as exc:
                        allocation_cache[cache_key] = (None, [str(exc)])
                target, proposal_errors = allocation_cache[cache_key]
                if target is None:
                    approved, violations = False, proposal_errors
                    trade = {
                        "executed": False, "turnover": 0.0,
                        "traded_notional": 0.0, "transaction_cost": 0.0
                    }
                else:
                    approved, violations = self.execution.execute(
                        portfolio, dict(target), self.compliance, client
                    )
                    trade = dict(self.execution.last_trade or {})
                post_trade_weights = dict(portfolio.weights())
                self.audit_log.append({
                    "month": month,
                    "client_id": client.client_id,
                    "profile": client.profile,
                    "prohibited_assets": sorted(client.prohibited_assets),
                    "approved": approved,
                    "executed": bool(trade.get("executed", False)),
                    "violations": list(violations),
                    "target_weights": dict(target) if target is not None else {},
                    "pre_trade_weights": dict(current_weights),
                    "post_trade_weights": post_trade_weights,
                    "portfolio_value_before": float(trade.get("value_before", value_before_decision)),
                    "portfolio_value_after": float(trade.get("value_after", portfolio.total_value)),
                    "turnover": float(trade.get("turnover", 0.0)),
                    "traded_notional": float(trade.get("traded_notional", 0.0)),
                    "transaction_cost": float(trade.get("transaction_cost", 0.0))
                })
                self.allocation_history.append({
                    "month": month,
                    "client_id": client.client_id,
                    "weights": dict(target) if target is not None else {},
                    "approved": approved
                })
            # Decisions use only prior observations; current-month returns
            # are realized after the rebalance.
            returns = self.market.monthly_returns()
            for client in self.clients:
                portfolio = self.portfolios[client.client_id]
                for asset, value in list(portfolio.holdings.items()):
                    portfolio.holdings[asset] = max(
                        0.0, value * (1.0 + returns[asset])
                    )
                portfolio.cash *= (1.0 + returns["CASH"])
                history.append(
                    self.reporting.snapshot(month, client, portfolio)
                )
        return history

    def summary(self, history):
        ending = [self.portfolios[c.client_id].total_value for c in self.clients]
        account_metrics = []
        for client in self.clients:
            account_history = [
                row["portfolio_value"] for row in history
                if row["client_id"] == client.client_id
            ]
            account_metrics.append(
                calculate_performance_metrics([INITIAL_CAPITAL] + account_history)
            )
        metric_names = [
            "total_return", "cagr", "annualized_volatility",
            "sharpe_ratio", "max_drawdown", "historical_var_95"
        ]
        average_metrics = {
            name: round(
                sum(item[name] for item in account_metrics) / len(account_metrics),
                4
            )
            for name in metric_names
        }
        executed = [row for row in self.audit_log if row["executed"]]
        total_costs = sum(row["transaction_cost"] for row in self.audit_log)
        average_turnover = (
            sum(row["turnover"] for row in executed) / len(executed)
            if executed else 0.0
        )
        restricted_clients = sum(
            1 for client in self.clients if client.prohibited_assets
        )
        return {
            "clients": self.client_count,
            "months": self.months,
            "account_months": len(history),
            "starting_capital_per_account": INITIAL_CAPITAL,
            "ending_total_assets": round(sum(ending), 2),
            "ending_average_account_value": round(sum(ending) / len(ending), 2),
            "rejected_rebalances": sum(1 for row in self.audit_log if not row["approved"]),
            "approved_rebalances": sum(1 for row in self.audit_log if row["approved"]),
            "restricted_clients": restricted_clients,
            "total_transaction_costs": round(total_costs, 2),
            "average_one_way_turnover": round(average_turnover, 6),
            "average_account_metrics": average_metrics
        }
