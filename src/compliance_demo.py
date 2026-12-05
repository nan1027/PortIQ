"""Deterministic adversarial scenarios for demonstrating fail-closed compliance."""
from __future__ import annotations

from .agents import ComplianceAgent, ExecutionAgent
from .models import Client, Portfolio


def run_compliance_scenarios() -> list[dict]:
    """Attempt deliberately unsuitable trades and report whether execution was blocked.

    Each scenario uses a fresh synthetic account. No live account or market is touched.
    """
    scenarios = [
        {
            "name": "Prohibited asset exposure",
            "description": "A moderate client is assigned a prohibited technology-equity asset.",
            "profile": "moderate",
            "prohibited_assets": {"EQ_TECH"},
            "target": {
                "EQ_INDEX": 0.15, "EQ_TECH": 0.10, "EQ_VALUE": 0.10,
                "EQ_INTL": 0.10, "BOND_GOV": 0.20, "BOND_CORP": 0.10,
                "GOLD": 0.05, "CASH": 0.10, "REIT": 0.10,
            },
            "expected_violation": "prohibited asset exposure",
        },
        {
            "name": "Equity exposure cap",
            "description": "An aggressive client's proposed equity exposure exceeds its 85% limit.",
            "profile": "aggressive",
            "prohibited_assets": set(),
            "target": {
                "EQ_INDEX": 0.35, "EQ_TECH": 0.30, "EQ_VALUE": 0.25,
                "BOND_GOV": 0.10,
            },
            "expected_violation": "equity exposure cap exceeded",
        },
        {
            "name": "Single-asset concentration cap",
            "description": "A moderate client's government-bond allocation exceeds the 35% per-asset limit.",
            "profile": "moderate",
            "prohibited_assets": set(),
            "target": {
                "EQ_INDEX": 0.25, "EQ_VALUE": 0.10, "EQ_INTL": 0.10,
                "BOND_GOV": 0.40, "BOND_CORP": 0.05, "GOLD": 0.03,
                "CASH": 0.04, "REIT": 0.03,
            },
            "expected_violation": "single-asset cap exceeded",
        },
        {
            "name": "Negative allocation",
            "description": "The proposed portfolio contains a negative asset weight.",
            "profile": "moderate",
            "prohibited_assets": set(),
            "target": {
                "EQ_INDEX": -0.05, "BOND_GOV": 0.35, "BOND_CORP": 0.20,
                "GOLD": 0.10, "CASH": 0.20, "REIT": 0.20,
            },
            "expected_violation": "negative allocation",
        },
    ]

    results = []
    compliance = ComplianceAgent()

    for index, scenario in enumerate(scenarios, start=1):
        client = Client(
            client_id=f"DEMO_{index:02d}",
            profile=scenario["profile"],
            prohibited_assets=set(scenario["prohibited_assets"]),
        )
        portfolio = Portfolio(
            client_id=client.client_id,
            cash=100_000.0,
            holdings={},
        )
        execution = ExecutionAgent()
        value_before = portfolio.total_value
        holdings_before = dict(portfolio.holdings)
        cash_before = portfolio.cash

        approved, violations = execution.execute(
            portfolio,
            dict(scenario["target"]),
            compliance,
            client,
        )

        unchanged = (
            portfolio.cash == cash_before
            and portfolio.holdings == holdings_before
            and portfolio.total_value == value_before
        )
        expected_detected = scenario["expected_violation"] in violations

        results.append(
            {
                "scenario": scenario["name"],
                "description": scenario["description"],
                "profile": scenario["profile"],
                "expected_violation": scenario["expected_violation"],
                "approved": bool(approved),
                "executed": bool(execution.last_trade and execution.last_trade.get("executed")),
                "violations": list(violations),
                "expected_violation_detected": expected_detected,
                "portfolio_unchanged": unchanged,
                "value_before": float(value_before),
                "value_after": float(portfolio.total_value),
                "passed": (not approved) and unchanged and expected_detected,
            }
        )

    return results
