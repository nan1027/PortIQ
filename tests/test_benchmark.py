from src.benchmark import build_profile_benchmark, validate_restriction_audit
from src.models import Client


def test_benchmark_compares_restricted_and_unrestricted_within_profile():
    clients = [
        Client("C1", "moderate", {"EQ_TECH"}),
        Client("C2", "moderate", set()),
    ]
    history = [
        {"month": 1, "client_id": "C1", "portfolio_value": 101000.0},
        {"month": 2, "client_id": "C1", "portfolio_value": 102000.0},
        {"month": 1, "client_id": "C2", "portfolio_value": 100500.0},
        {"month": 2, "client_id": "C2", "portfolio_value": 101000.0},
    ]

    result = build_profile_benchmark(history, clients)

    assert len(result) == 2
    assert {row["restriction_status"] for row in result} == {
        "Restricted", "Unrestricted"
    }
    assert all(row["profile"] == "moderate" for row in result)
    assert all(row["accounts"] == 1 for row in result)


def test_restriction_audit_detects_no_breaches():
    clients = [Client("C1", "moderate", {"EQ_TECH"})]
    audit = [{
        "client_id": "C1",
        "target_weights": {"EQ_INDEX": 0.4, "BOND_GOV": 0.6},
        "post_trade_weights": {"EQ_INDEX": 0.4, "BOND_GOV": 0.6},
    }]

    result = validate_restriction_audit(audit, clients)

    assert result == {
        "restricted_client_decisions": 1,
        "target_restriction_breaches": 0,
        "post_trade_restriction_breaches": 0,
        "passed": True,
    }


def test_restriction_audit_flags_target_and_post_trade_breaches():
    clients = [Client("C1", "moderate", {"EQ_TECH"})]
    audit = [{
        "client_id": "C1",
        "target_weights": {"EQ_TECH": 0.1, "BOND_GOV": 0.9},
        "post_trade_weights": {"EQ_TECH": 0.1, "BOND_GOV": 0.9},
    }]

    result = validate_restriction_audit(audit, clients)

    assert result["target_restriction_breaches"] == 1
    assert result["post_trade_restriction_breaches"] == 1
    assert result["passed"] is False
