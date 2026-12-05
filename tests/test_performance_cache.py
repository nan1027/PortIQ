from src.simulation import SimulationOrchestrator


def test_optimizer_is_cached_per_profile_and_month():
    sim = SimulationOrchestrator(client_count=8, months=6, seed=23)
    original = sim.allocation.propose_optimized
    calls = {"count": 0}

    def counted(client, expected_returns, covariance):
        calls["count"] += 1
        return original(client, expected_returns, covariance)

    sim.allocation.propose_optimized = counted
    history = sim.run()

    # Eight clients cycle through four profiles; one solve per profile/month.
    assert calls["count"] == 4 * 6
    assert len(history) == 8 * 6
    assert all(row["approved"] for row in sim.audit_log)


def test_different_prohibited_asset_sets_get_separate_cache_entries():
    sim = SimulationOrchestrator(client_count=4, months=1, seed=24)
    # Make two otherwise identical-profile clients have different restrictions.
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

    # The distinct prohibited-asset sets must not share a cache entry.
    assert calls["count"] == len({
        (c.profile, tuple(sorted(c.prohibited_assets)))
        for c in sim.clients
    })
