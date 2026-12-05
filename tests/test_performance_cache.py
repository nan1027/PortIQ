
from src.simulation import SimulationOrchestrator


def test_optimizer_is_cached_per_profile_and_restriction_group():
    sim = SimulationOrchestrator(client_count=8, months=6, seed=23)
    original = sim.allocation.propose_optimized
    calls = {"count": 0}

    def counted(client, expected_returns, covariance):
        calls["count"] += 1
        return original(client, expected_returns, covariance)

    sim.allocation.propose_optimized = counted
    history = sim.run()

    # Four profiles, each with restricted and unrestricted clients.
    # One optimization per unique configuration per month.
    assert calls["count"] == 8 * 6
    assert len(history) == 8 * 6
    assert all(row["approved"] for row in sim.audit_log)


def test_different_prohibited_asset_sets_get_separate_cache_entries():
    sim = SimulationOrchestrator(client_count=4, months=1, seed=24)

    # Two otherwise identical-profile clients have different restrictions.
    sim.clients[0].profile = "moderate"
    sim.clients[1].profile = "moderate"
    sim.clients[0].prohibited_assets = set()
    sim.clients[1].prohibited_assets = {"GOLD"}

    original = sim.allocation.propose_optimized
    calls = {"count": 0}

    def counted(client, expected_returns, covariance):
        calls["count"] += 1
        return original(client, expected_returns, covariance)

    sim.allocation.propose_optimized = counted
    sim.run()

    # Every distinct profile/restriction combination gets its own cache entry.
    expected_cache_keys = {
        (client.profile, tuple(sorted(client.prohibited_assets)))
        for client in sim.clients
    }
    assert calls["count"] == len(expected_cache_keys)
