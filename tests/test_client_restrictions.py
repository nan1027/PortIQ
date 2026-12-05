
from src.simulation import SimulationOrchestrator, build_clients


def test_client_restrictions_are_deterministic_and_profile_aware():
    first = build_clients(50)
    second = build_clients(50)

    assert [
        (client.client_id, client.profile, client.prohibited_assets)
        for client in first
    ] == [
        (client.client_id, client.profile, client.prohibited_assets)
        for client in second
    ]

    restricted = [client for client in first if client.prohibited_assets]
    unrestricted = [client for client in first if not client.prohibited_assets]

    assert len(restricted) == 25
    assert len(unrestricted) == 25
    assert all(len(client.prohibited_assets) == 1 for client in restricted)

    # Every risk profile must contain both restricted and unrestricted clients.
    for profile in {client.profile for client in first}:
        statuses = {
            bool(client.prohibited_assets)
            for client in first
            if client.profile == profile
        }
        assert statuses == {True, False}


def test_simulation_never_proposes_or_executes_prohibited_assets():
    simulation = SimulationOrchestrator()
    history = simulation.run()
    summary = simulation.summary(history)

    assert summary["restricted_clients"] == 25
    assert summary["account_months"] == 50 * 24
    assert summary["rejected_rebalances"] == 0

    restricted_ids = {
        client.client_id: client.prohibited_assets
        for client in simulation.clients
        if client.prohibited_assets
    }
    restricted_audit = [
        row for row in simulation.audit_log
        if row["client_id"] in restricted_ids
    ]

    assert len(restricted_audit) == 25 * 24

    for row in restricted_audit:
        for asset in restricted_ids[row["client_id"]]:
            assert row["target_weights"].get(asset, 0.0) <= 1e-8
            assert row["post_trade_weights"].get(asset, 0.0) <= 1e-8

        assert row["approved"] is True
        assert row["executed"] is True
