from src.simulation import SimulationOrchestrator


def test_audit_log_contains_decision_and_before_after_state():
    sim = SimulationOrchestrator(client_count=8, months=3, seed=91)
    sim.run()

    assert len(sim.audit_log) == 24
    required = {
        "month", "client_id", "profile", "prohibited_assets",
        "approved", "executed", "violations", "target_weights",
        "pre_trade_weights", "post_trade_weights",
        "portfolio_value_before", "portfolio_value_after",
        "turnover", "traded_notional", "transaction_cost"
    }
    for record in sim.audit_log:
        assert required.issubset(record)
        assert record["approved"] == record["executed"]
        assert abs(sum(record["post_trade_weights"].values()) - 1.0) < 1e-7
        assert record["transaction_cost"] >= 0.0


def test_same_seed_produces_same_financial_results_and_audit_decisions():
    first = SimulationOrchestrator(client_count=12, months=8, seed=1234)
    second = SimulationOrchestrator(client_count=12, months=8, seed=1234)

    history_a = first.run()
    history_b = second.run()
    summary_a = first.summary(history_a)
    summary_b = second.summary(history_b)

    # Runtime is not part of summary; all model outputs should match exactly.
    assert summary_a == summary_b
    assert first.audit_log == second.audit_log
    assert history_a == history_b


def test_audit_records_are_snapshots_not_live_portfolio_references():
    sim = SimulationOrchestrator(client_count=4, months=2, seed=77)
    sim.run()
    saved = dict(sim.audit_log[0]["post_trade_weights"])

    sim.portfolios[sim.clients[0].client_id].cash += 123.0
    assert sim.audit_log[0]["post_trade_weights"] == saved
