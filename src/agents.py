import numpy as np

from .config import ASSETS, PROFILES, TOLERANCE, TRANSACTION_COST_RATE
from .models import Portfolio, Client
from .optimizer import optimize_portfolio


class MarketDataAgent:
    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)
        self.history = []

    def monthly_returns(self):
        returns = {
            name: float(self.rng.normal(
                meta["annual_return"] / 12,
                meta["annual_vol"] / np.sqrt(12)
            ))
            for name, meta in ASSETS.items()
        }
        self.history.append(returns)
        return returns

    def estimate_parameters(self):
        assets = list(ASSETS)
        prior_mean = np.array([ASSETS[a]["annual_return"] / 12 for a in assets])
        prior_variance = np.array([(ASSETS[a]["annual_vol"] ** 2) / 12 for a in assets])
        if not self.history:
            return prior_mean, np.diag(prior_variance)

        observations = np.array([[row[a] for a in assets] for row in self.history])
        sample_mean = observations.mean(axis=0)
        blend = min(len(observations) / 12.0, 0.75)
        expected_returns = (1.0 - blend) * prior_mean + blend * sample_mean

        if len(observations) >= 2:
            sample_cov = np.atleast_2d(np.cov(observations, rowvar=False, ddof=1))
            diagonal = np.diag(np.diag(sample_cov))
            covariance = 0.5 * sample_cov + 0.5 * diagonal
        else:
            covariance = np.diag(prior_variance)

        covariance = covariance + np.eye(len(assets)) * 1e-10
        return expected_returns, covariance


class PortfolioAnalysisAgent:
    def analyze(self, portfolio: Portfolio):
        weights = portfolio.weights()
        equity = sum(
            w for a, w in weights.items()
            if a in ASSETS and ASSETS[a]["class"] == "equity"
        )
        return {
            "total_value": portfolio.total_value,
            "weights": weights,
            "equity_exposure": equity
        }


class AllocationAgent:
    def propose(self, client: Client):
        raw = dict(PROFILES[client.profile]["target"])
        total = sum(raw.values())
        return {asset: weight / total for asset, weight in raw.items()}

    def propose_optimized(self, client, expected_returns, covariance_matrix):
        if client.profile not in PROFILES:
            raise ValueError(f"Unknown client risk profile: {client.profile}")
        assets = list(ASSETS)
        equity_assets = {
            asset for asset, metadata in ASSETS.items()
            if metadata["class"] == "equity"
        }
        profile = PROFILES[client.profile]
        risk_aversion = {
            "conservative": 8.0,
            "moderate": 4.0,
            "aggressive": 2.0,
            "income": 6.0
        }[client.profile]

        return optimize_portfolio(
            assets=assets,
            expected_returns=expected_returns,
            covariance_matrix=covariance_matrix,
            equity_assets=equity_assets,
            equity_cap=profile["equity_cap"],
            single_asset_cap=profile["single_asset_cap"],
            risk_aversion=risk_aversion,
            prohibited_assets=client.prohibited_assets
        )


class ComplianceAgent:
    def validate(self, client: Client, proposed_weights):
        violations = []
        if client.profile not in PROFILES:
            return False, ["unknown client risk profile"]
        profile = PROFILES[client.profile]

        if not isinstance(proposed_weights, dict):
            return False, ["invalid allocation"]
        if not proposed_weights:
            return False, ["empty allocation"]

        numeric_weights = {}
        for asset, value in proposed_weights.items():
            try:
                weight = float(value)
            except (TypeError, ValueError, OverflowError):
                violations.append("non-numeric allocation")
                continue
            if not np.isfinite(weight):
                violations.append("non-finite allocation")
                continue
            numeric_weights[asset] = weight

        if len(numeric_weights) != len(proposed_weights):
            return False, list(dict.fromkeys(violations))

        if any(w < -TOLERANCE for w in numeric_weights.values()):
            violations.append("negative allocation")
        if abs(sum(numeric_weights.values()) - 1.0) > TOLERANCE:
            violations.append("weights do not sum to 1")
        if any(a not in ASSETS for a in numeric_weights):
            violations.append("unknown asset")
        if any(a in client.prohibited_assets and w > TOLERANCE
               for a, w in numeric_weights.items()):
            violations.append("prohibited asset exposure")
        if any(w > profile["single_asset_cap"] + TOLERANCE
               for w in numeric_weights.values()):
            violations.append("single-asset cap exceeded")

        equity = sum(
            w for a, w in numeric_weights.items()
            if a in ASSETS and ASSETS[a]["class"] == "equity"
        )
        if equity > profile["equity_cap"] + TOLERANCE:
            violations.append("equity exposure cap exceeded")

        return not violations, list(dict.fromkeys(violations))


class ExecutionAgent:
    def __init__(self, transaction_cost_rate=TRANSACTION_COST_RATE):
        if not np.isfinite(transaction_cost_rate) or not 0 <= transaction_cost_rate < 1:
            raise ValueError("Transaction cost rate must be finite and in [0, 1).")
        self.transaction_cost_rate = float(transaction_cost_rate)
        self.trade_history = []
        self.last_trade = None

    def execute(self, portfolio, target_weights, compliance, client):
        # Fail closed on corrupted portfolio state before calculating turnover.
        try:
            cash = float(portfolio.cash)
            holdings = portfolio.holdings
            valid_state = (
                isinstance(holdings, dict)
                and np.isfinite(cash)
                and cash >= 0.0
                and all(
                    asset in ASSETS
                    and np.isfinite(float(value))
                    and float(value) >= 0.0
                    for asset, value in holdings.items()
                )
            )
        except (TypeError, ValueError, OverflowError, AttributeError):
            valid_state = False

        if not valid_state:
            violations = ["invalid existing portfolio state"]
            self.last_trade = {
                "executed": False, "turnover": 0.0,
                "traded_notional": 0.0, "transaction_cost": 0.0,
                "violations": violations
            }
            self.trade_history.append(self.last_trade.copy())
            return False, violations

        approved, violations = compliance.validate(client, target_weights)
        if not approved:
            self.last_trade = {
                "executed": False, "turnover": 0.0,
                "transaction_cost": 0.0, "violations": violations
            }
            self.trade_history.append(self.last_trade.copy())
            return False, violations

        total_before = float(portfolio.total_value)
        if not np.isfinite(total_before) or total_before <= 0:
            violations = ["portfolio value must be positive and finite"]
            self.last_trade = {
                "executed": False, "turnover": 0.0,
                "transaction_cost": 0.0, "violations": violations
            }
            self.trade_history.append(self.last_trade.copy())
            return False, violations

        current_weights = portfolio.weights()
        all_assets = set(current_weights) | set(target_weights)
        turnover = 0.5 * sum(
            abs(float(target_weights.get(asset, 0.0)) -
                float(current_weights.get(asset, 0.0)))
            for asset in all_assets
        )
        traded_notional = turnover * total_before
        transaction_cost = traded_notional * self.transaction_cost_rate
        investable_value = total_before - transaction_cost

        new_holdings = {
            asset: investable_value * float(weight)
            for asset, weight in target_weights.items()
            if asset != "CASH" and float(weight) > 0
        }
        new_cash = investable_value * float(target_weights.get("CASH", 0.0))

        # Mutate portfolio only after all checks and calculations succeed.
        portfolio.holdings = new_holdings
        portfolio.cash = new_cash
        self.last_trade = {
            "executed": True,
            "turnover": float(turnover),
            "traded_notional": float(traded_notional),
            "transaction_cost": float(transaction_cost),
            "value_before": total_before,
            "value_after": float(portfolio.total_value),
            "violations": []
        }
        self.trade_history.append(self.last_trade.copy())
        return True, []


class ReportingAgent:
    def snapshot(self, month, client, portfolio):
        return {
            "month": month,
            "client_id": client.client_id,
            "profile": client.profile,
            "portfolio_value": portfolio.total_value,
            "equity_exposure": PortfolioAnalysisAgent().analyze(portfolio)["equity_exposure"]
        }
