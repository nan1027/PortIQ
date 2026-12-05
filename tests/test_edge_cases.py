from src.agents import ComplianceAgent
from src.models import Client

def test_empty_allocation_is_rejected():
    ok, errors = ComplianceAgent().validate(Client("C1", "moderate"), {})
    assert not ok
    assert "empty allocation" in errors

def test_unknown_asset_is_rejected():
    ok, errors = ComplianceAgent().validate(
        Client("C1", "moderate"), {"NOT_AN_ASSET": 1.0})
    assert not ok
    assert "unknown asset" in errors

def test_weights_not_summing_to_one_are_rejected():
    ok, errors = ComplianceAgent().validate(
        Client("C1", "moderate"), {"EQ_INDEX": 0.2, "CASH": 0.2})
    assert not ok
    assert "weights do not sum to 1" in errors
