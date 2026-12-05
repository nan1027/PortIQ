from src.agents import AllocationAgent, ComplianceAgent, MarketDataAgent
from src.models import Client
from src.config import PROFILES

def test_allocation_agent_normalizes_every_profile():
    agent = AllocationAgent()
    for profile in PROFILES:
        weights = agent.propose(Client("C1", profile))
        assert abs(sum(weights.values()) - 1.0) < 1e-9

def test_prohibited_asset_is_rejected():
    client = Client("C1", "moderate", prohibited_assets={"EQ_INDEX"})
    ok, errors = ComplianceAgent().validate(client, {"EQ_INDEX": .2, "CASH": .8})
    assert not ok
    assert "prohibited asset exposure" in errors

def test_market_data_is_reproducible_for_same_seed():
    a = MarketDataAgent(seed=123).monthly_returns()
    b = MarketDataAgent(seed=123).monthly_returns()
    assert a == b
