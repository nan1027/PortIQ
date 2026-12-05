from __future__ import annotations

import json
from datetime import datetime

import pandas as pd
import streamlit as st

from src.config import ASSETS, CLIENT_COUNT, MONTHS
from src.simulation import SimulationOrchestrator
from src.benchmark import build_profile_benchmark, validate_restriction_audit


st.set_page_config(
    page_title="PortIQ | Autonomous Portfolio Management",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --portiq-orange: #ff8a24;
        --portiq-gold: #f5bd4f;
        --portiq-bg: #0c0e13;
        --portiq-border: rgba(255, 171, 74, 0.19);
    }
    .stApp {
        background:
            radial-gradient(ellipse at 85% 0%, rgba(255,138,36,.09), transparent 34%),
            radial-gradient(ellipse at 0% 35%, rgba(245,189,79,.045), transparent 28%),
            var(--portiq-bg);
    }
    [data-testid="stHeader"] { background: rgba(12,14,19,.86); }
    .block-container { max-width: 1500px; padding-top: 1.25rem; padding-bottom: 3rem; }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg,#191c24 0%,#11141b 100%);
        border-right: 1px solid var(--portiq-border);
    }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg,rgba(31,35,45,.98),rgba(20,23,30,.98));
        border: 1px solid var(--portiq-border);
        border-radius: 15px;
        padding: 17px 18px;
        box-shadow: 0 8px 24px rgba(0,0,0,.16);
        min-height: 112px;
    }
    [data-testid="stMetricLabel"] { color:#c1c5ce !important; font-size:.83rem !important; }
    [data-testid="stMetricValue"] { color:#fff4e5 !important; font-weight:750; letter-spacing:-.035em; }
    [data-testid="stMetricDelta"] { color:var(--portiq-gold) !important; }
    [data-testid="stTabs"] [role="tablist"] { gap:7px; border-bottom:1px solid rgba(255,255,255,.08); }
    [data-testid="stTabs"] button[role="tab"] {
        border-radius:10px 10px 0 0; padding:11px 15px; color:#b9bec8; font-weight:600;
    }
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color:#ffc16a; border-bottom:3px solid var(--portiq-orange);
        background:rgba(255,138,36,.075);
    }
    .stButton > button, .stDownloadButton > button {
        border:1px solid rgba(255,164,65,.48); border-radius:10px;
        background:linear-gradient(110deg,#ff8a24,#f5bd4f);
        color:#1a1712; font-weight:750;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color:#ffd18a; color:#17130e; filter:brightness(1.08);
        transform:translateY(-1px);
    }
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border:1px solid rgba(255,171,74,.14); border-radius:12px; overflow:hidden;
    }
    [data-testid="stAlert"] { border-radius:12px; }
    .portiq-hero {
        overflow:hidden; padding:27px 30px 25px; margin:0 0 22px 0;
        border-radius:20px; border:1px solid rgba(255,166,68,.28);
        background:
          radial-gradient(circle at 88% 15%,rgba(255,188,79,.19),transparent 28%),
          linear-gradient(115deg,#24202a 0%,#1a1d26 54%,#292019 100%);
        box-shadow:0 14px 40px rgba(0,0,0,.22);
    }
    .portiq-eyebrow {
        color:#ffc16a; text-transform:uppercase; letter-spacing:.19em;
        font-size:.70rem; font-weight:800; margin-bottom:.55rem;
    }
    .portiq-hero h1 {
        margin:0; color:#fff4e6; font-size:clamp(2rem,4vw,3rem);
        line-height:1.08; font-weight:850;
    }
    .portiq-hero p { margin:10px 0 0; color:#c3c5cc; max-width:760px; font-size:.98rem; }
    .portiq-chip {
        display:inline-block; margin-top:17px; padding:6px 11px;
        border:1px solid rgba(255,190,91,.35); border-radius:999px;
        color:#ffd18a; background:rgba(255,160,55,.09);
        font-size:.72rem; font-weight:700; letter-spacing:.06em;
    }
    .portiq-section-label {
        color:#ffc16a; font-size:.75rem; font-weight:800;
        text-transform:uppercase; letter-spacing:.14em; margin:4px 0 10px;
    }
    .small-muted { color:#a7adba; font-size:.88rem; }
    hr { border-color:rgba(255,255,255,.09) !important; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def run_simulation(run_number: int):
    """Run a fresh deterministic simulation and cache its serializable outputs."""
    simulation = SimulationOrchestrator()
    history = simulation.run()
    summary = simulation.summary(history)

    # Convert agent-owned objects into plain data before returning from cache.
    clients = [
        {
            "client_id": client.client_id,
            "profile": client.profile,
            "prohibited_assets": sorted(client.prohibited_assets),
            "cash": float(simulation.portfolios[client.client_id].cash),
            "holdings": dict(simulation.portfolios[client.client_id].holdings),
            "total_value": float(simulation.portfolios[client.client_id].total_value),
            "weights": dict(simulation.portfolios[client.client_id].weights()),
        }
        for client in simulation.clients
    ]
    return (
        summary,
        pd.DataFrame(history),
        pd.DataFrame(simulation.audit_log),
        pd.DataFrame(simulation.allocation_history),
        clients,
    )


if "simulation_run_number" not in st.session_state:
    st.session_state.simulation_run_number = 1

with st.sidebar:
    st.markdown("<div style=\"font-size:1.55rem;font-weight:850;color:#fff0dc;letter-spacing:-.05em\">◈ PORT<span style=\"color:#ff9a36\">IQ</span></div>", unsafe_allow_html=True)
    st.caption("AUTONOMOUS PORTFOLIO MANAGEMENT")
    st.divider()
    st.markdown("**Simulation configuration**")
    st.write(f"Client accounts: **{CLIENT_COUNT}**")
    st.write(f"Simulation horizon: **{MONTHS} months**")
    st.write("Market data: **Synthetic / simulated**")
    st.divider()
    if st.button("↻ Run simulation again", use_container_width=True):
        st.session_state.simulation_run_number += 1
        st.rerun()
    st.caption(
        "Each run starts a fresh simulation with the configured seed. "
        "The baseline is deterministic."
    )

with st.spinner("Running the portfolio simulation..."):
    summary, history, audit, allocations, clients = run_simulation(
        st.session_state.simulation_run_number
    )

st.markdown(
    """
    <section class="portiq-hero">
      <div class="portiq-eyebrow">Autonomous portfolio intelligence</div>
      <h1>PortIQ <span style="color:#ff9a36">/</span> Portfolio command center</h1>
      <p>
        Multi-agent portfolio allocation, suitability controls, compliance validation
        and performance intelligence across a 24-month simulated investment horizon.
      </p>
      <span class="portiq-chip">● &nbsp; SIMULATION ENVIRONMENT &nbsp; • &nbsp; 50 CLIENT ACCOUNTS</span>
    </section>
    """,
    unsafe_allow_html=True,
)
st.info(
    "Research and demonstration simulation only. All clients, assets and returns "
    "are synthetic; this is not investment advice or a live trading system.",
    icon="ℹ️",
)

st.markdown('<div class="portiq-section-label">Portfolio snapshot · simulated accounts</div>', unsafe_allow_html=True)

# Top-level KPIs
metric_cols = st.columns(4)
metric_cols[0].metric(
    "Total assets",
    f"₹{summary['ending_total_assets']:,.0f}",
)
metric_cols[1].metric(
    "Average account value",
    f"₹{summary['ending_average_account_value']:,.0f}",
)
metric_cols[2].metric(
    "Accounts managed",
    f"{summary['clients']:,}",
)
metric_cols[3].metric(
    "Account-month decisions",
    f"{summary['account_months']:,}",
)

metric_cols = st.columns(4)
metric_cols[0].metric("Approved rebalances", f"{summary['approved_rebalances']:,}")
metric_cols[1].metric("Rejected rebalances", f"{summary['rejected_rebalances']:,}")
metric_cols[2].metric(
    "Transaction costs",
    f"₹{summary['total_transaction_costs']:,.2f}",
)
metric_cols[3].metric(
    "Average one-way turnover",
    f"{summary['average_one_way_turnover']:.1%}",
)

metric_cols = st.columns(2)
metric_cols[0].metric(
    "Clients with restrictions",
    f"{summary.get('restricted_clients', sum(bool(c['prohibited_assets']) for c in clients)):,}",
)
metric_cols[1].metric(
    "Unrestricted clients",
    f"{summary['clients'] - summary.get('restricted_clients', sum(bool(c['prohibited_assets']) for c in clients)):,}",
)

tab_overview, tab_performance, tab_clients, tab_compliance, tab_benchmark, tab_data = st.tabs(
    [
        "Overview",
        "Performance",
        "Client explorer",
        "Compliance & audit",
        "Benchmark & risk",
        "Data export",
    ]
)

with tab_overview:
    st.subheader("Simulation overview")
    left, right = st.columns([1.35, 1])

    with left:
        monthly_total = (
            history.groupby("month", as_index=False)["portfolio_value"]
            .sum()
            .rename(columns={"portfolio_value": "total_assets"})
        )
        st.markdown("**Total assets over the simulated horizon**")
        st.line_chart(monthly_total.set_index("month")["total_assets"])
        st.caption("Monthly values are recorded after that month's simulated market returns.")

    with right:
        st.markdown("**Client risk-profile distribution**")
        profile_counts = (
            pd.DataFrame(clients)["profile"]
            .value_counts()
            .rename_axis("profile")
            .to_frame("accounts")
        )
        st.bar_chart(profile_counts)
        st.markdown("**Suitability restriction coverage**")
        restriction_counts = pd.DataFrame(
            {
                "Client type": ["Restricted", "Unrestricted"],
                "Accounts": [
                    sum(bool(client["prohibited_assets"]) for client in clients),
                    sum(not bool(client["prohibited_assets"]) for client in clients),
                ],
            }
        ).set_index("Client type")
        st.bar_chart(restriction_counts)
        st.markdown("**Execution outcome**")
        outcomes = pd.DataFrame(
            {
                "status": ["Approved", "Rejected"],
                "count": [
                    summary["approved_rebalances"],
                    summary["rejected_rebalances"],
                ],
            }
        ).set_index("status")
        st.bar_chart(outcomes)

    st.markdown("**Average account performance metrics**")
    metrics = summary["average_account_metrics"]
    metric_cols = st.columns(3)
    metric_cols[0].metric("Average CAGR", f"{metrics['cagr']:.2%}")
    metric_cols[1].metric(
        "Annualized volatility", f"{metrics['annualized_volatility']:.2%}"
    )
    metric_cols[2].metric("Sharpe ratio", f"{metrics['sharpe_ratio']:.3f}")
    metric_cols = st.columns(3)
    metric_cols[0].metric("Average total return", f"{metrics['total_return']:.2%}")
    metric_cols[1].metric("Maximum drawdown", f"{metrics['max_drawdown']:.2%}")
    metric_cols[2].metric("Historical monthly VaR (95%)", f"{metrics['historical_var_95']:.2%}")

with tab_performance:
    st.subheader("Performance analytics")
    selected_metric = st.selectbox(
        "Metric to chart",
        ["portfolio_value", "equity_exposure"],
        format_func=lambda value: {
            "portfolio_value": "Portfolio value (₹)",
            "equity_exposure": "Equity exposure (%)",
        }[value],
    )
    if selected_metric == "portfolio_value":
        chart_data = history.pivot(
            index="month", columns="client_id", values="portfolio_value"
        )
        st.line_chart(chart_data)
        st.caption("Each line represents one client account.")
    else:
        chart_data = history.pivot(
            index="month", columns="client_id", values="equity_exposure"
        ) * 100
        st.line_chart(chart_data)
        st.caption("Equity exposure is calculated from the holdings snapshot.")

    st.markdown("**Average account metrics**")
    metric_frame = pd.DataFrame(
        [
            {"Metric": "Total return", "Value": metrics["total_return"]},
            {"Metric": "CAGR", "Value": metrics["cagr"]},
            {"Metric": "Annualized volatility", "Value": metrics["annualized_volatility"]},
            {"Metric": "Sharpe ratio", "Value": metrics["sharpe_ratio"]},
            {"Metric": "Maximum drawdown", "Value": metrics["max_drawdown"]},
            {"Metric": "Historical monthly VaR (95%)", "Value": metrics["historical_var_95"]},
        ]
    )
    st.dataframe(
        metric_frame.style.format({"Value": "{:.4f}"}),
        use_container_width=True,
        hide_index=True,
    )

with tab_clients:
    st.subheader("Individual account explorer")
    client_ids = [client["client_id"] for client in clients]
    selected_client_id = st.selectbox("Select client account", client_ids)
    selected_client = next(
        client for client in clients if client["client_id"] == selected_client_id
    )
    client_history = history[history["client_id"] == selected_client_id].sort_values("month")
    client_audit = audit[audit["client_id"] == selected_client_id].sort_values("month")

    st.write(f"**Risk profile:** {selected_client['profile'].title()}")
    st.write(
        "**Prohibited assets:** "
        + (
            ", ".join(selected_client["prohibited_assets"])
            if selected_client["prohibited_assets"]
            else "None configured for this baseline account"
        )
    )

    client_cols = st.columns(3)
    client_cols[0].metric("Current simulated value", f"₹{selected_client['total_value']:,.2f}")
    client_cols[1].metric(
        "Current equity exposure",
        f"{client_history.iloc[-1]['equity_exposure']:.1%}",
    )
    client_cols[2].metric(
        "Rebalances approved",
        f"{int(client_audit['approved'].sum()) if not client_audit.empty else 0}",
    )

    st.markdown("**Account value history**")
    st.line_chart(client_history.set_index("month")["portfolio_value"])

    st.markdown("**Current asset allocation**")
    weights = pd.DataFrame(
        [
            {"Asset": asset, "Weight": weight, "Value (₹)": selected_client["total_value"] * weight}
            for asset, weight in selected_client["weights"].items()
            if weight > 1e-8
        ]
    ).sort_values("Weight", ascending=False)
    if not weights.empty:
        st.bar_chart(weights.set_index("Asset")["Weight"])
        st.dataframe(
            weights.style.format(
                {"Weight": "{:.2%}", "Value (₹)": "₹{:,.2f}"}
            ),
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("**Account audit trail**")
    audit_columns = [
        "month", "approved", "executed", "turnover",
        "traded_notional", "transaction_cost", "violations",
    ]
    st.dataframe(
        client_audit[audit_columns],
        use_container_width=True,
        hide_index=True,
    )

with tab_compliance:
    st.subheader("Compliance monitoring")
    approved_count = int(audit["approved"].sum()) if not audit.empty else 0
    rejected_count = int((~audit["approved"]).sum()) if not audit.empty else 0
    compliance_cols = st.columns(3)
    compliance_cols[0].metric("Decisions checked", f"{len(audit):,}")
    compliance_cols[1].metric("Approved", f"{approved_count:,}")
    compliance_cols[2].metric("Rejected", f"{rejected_count:,}")

    rejected = audit[~audit["approved"]] if not audit.empty else audit
    if rejected.empty:
        st.success(
            "No rejected rebalances occurred in this baseline simulation. "
            "This does not mean rejection paths are untested; adversarial cases "
            "are covered by the automated test suite."
        )
    else:
        st.warning("Rejected decisions were recorded. Review the violations below.")
        st.dataframe(
            rejected[
                ["month", "client_id", "profile", "target_weights", "violations"]
            ],
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("**Client restriction register**")
    restriction_register = pd.DataFrame(
        [
            {
                "Client": client["client_id"],
                "Risk profile": client["profile"],
                "Prohibited assets": ", ".join(client["prohibited_assets"]) or "None",
                "Restriction status": "Restricted" if client["prohibited_assets"] else "Unrestricted",
            }
            for client in clients
        ]
    )
    st.dataframe(
        restriction_register,
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("**Transaction-cost and turnover summary**")
    st.write(
        f"Total transaction costs: **₹{summary['total_transaction_costs']:,.2f}**"
    )
    st.write(
        f"Average one-way turnover: **{summary['average_one_way_turnover']:.2%}**"
    )
    st.markdown("**Full audit log**")
    st.dataframe(audit, use_container_width=True, hide_index=True)


with tab_benchmark:
    st.subheader("Benchmark & risk analysis")
    st.caption(
        "Descriptive comparison of synthetic client outcomes. "
        "Restriction status is compared within each risk profile."
    )

    benchmark_rows = build_profile_benchmark(history.to_dict("records"), [
        type("DashboardClient", (), {
            "client_id": client["client_id"],
            "profile": client["profile"],
            "prohibited_assets": set(client["prohibited_assets"]),
        })()
        for client in clients
    ])
    benchmark_frame = pd.DataFrame(benchmark_rows)

    audit_validation = validate_restriction_audit(
        audit.to_dict("records"),
        [
            type("DashboardClient", (), {
                "client_id": client["client_id"],
                "profile": client["profile"],
                "prohibited_assets": set(client["prohibited_assets"]),
            })()
            for client in clients
        ],
    )

    validation_cols = st.columns(4)
    validation_cols[0].metric(
        "Restricted client decisions",
        f"{audit_validation['restricted_client_decisions']:,}",
    )
    validation_cols[1].metric(
        "Target restriction breaches",
        f"{audit_validation['target_restriction_breaches']:,}",
    )
    validation_cols[2].metric(
        "Post-trade breaches",
        f"{audit_validation['post_trade_restriction_breaches']:,}",
    )
    validation_cols[3].metric(
        "Restriction audit",
        "PASS" if audit_validation["passed"] else "FAIL",
    )

    if audit_validation["passed"]:
        st.success(
            "No prohibited assets were found in restricted clients' proposed "
            "allocations or post-trade holdings across the audited decisions."
        )
    else:
        st.error("The restriction audit detected one or more prohibited exposures.")

    st.markdown("**Restricted vs unrestricted clients by risk profile**")
    if benchmark_frame.empty:
        st.warning("Not enough history to calculate the benchmark.")
    else:
        st.dataframe(
            benchmark_frame.style.format({
                "average_ending_value": "₹{:,.2f}",
                "average_total_return": "{:.2%}",
                "average_cagr": "{:.2%}",
                "average_annualized_volatility": "{:.2%}",
                "average_sharpe_ratio": "{:.3f}",
                "average_max_drawdown": "{:.2%}",
                "average_historical_var_95": "{:.2%}",
            }),
            use_container_width=True,
            hide_index=True,
        )

        metric_choice = st.selectbox(
            "Compare metric",
            [
                "average_cagr",
                "average_total_return",
                "average_annualized_volatility",
                "average_sharpe_ratio",
                "average_max_drawdown",
                "average_historical_var_95",
            ],
            format_func=lambda value: {
                "average_cagr": "CAGR",
                "average_total_return": "Total return",
                "average_annualized_volatility": "Annualized volatility",
                "average_sharpe_ratio": "Sharpe ratio",
                "average_max_drawdown": "Maximum drawdown",
                "average_historical_var_95": "Historical monthly VaR (95%)",
            }[value],
        )
        chart_frame = benchmark_frame.pivot(
            index="profile",
            columns="restriction_status",
            values=metric_choice,
        )
        st.bar_chart(chart_frame)

        st.download_button(
            "Download profile benchmark CSV",
            data=benchmark_frame.to_csv(index=False).encode("utf-8"),
            file_name="portiq_profile_benchmark.csv",
            mime="text/csv",
        )

    st.caption(
        "Interpretation note: this is a descriptive simulation comparison, "
        "not a causal estimate of the effect of restrictions. Results are "
        "based on synthetic returns and the configured deterministic client set."
    )

with tab_data:
    st.subheader("Export simulation data")
    st.caption("Download the actual outputs generated by this simulation run.")
    export_frames = {
        "monthly_portfolio_history.csv": history,
        "rebalance_audit_log.csv": audit,
        "allocation_history.csv": allocations,
        "simulation_summary.json": pd.DataFrame([summary]),
    }
    for filename, frame in export_frames.items():
        if filename.endswith(".json"):
            payload = json.dumps(summary, indent=2).encode("utf-8")
            mime = "application/json"
        else:
            payload = frame.to_csv(index=False).encode("utf-8")
            mime = "text/csv"
        st.download_button(
            label=f"Download {filename}",
            data=payload,
            file_name=filename,
            mime=mime,
            use_container_width=True,
            key=f"download_{filename}",
        )

    st.markdown("**Simulation metadata**")
    st.json(
        {
            "run_number": st.session_state.simulation_run_number,
            "clients": summary["clients"],
            "months": summary["months"],
            "account_months": summary["account_months"],
            "synthetic_assets": list(ASSETS),
            "generated_at_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        }
    )

st.divider()
st.caption(
    "PortIQ • Deterministic synthetic-market simulation • "
    "Not connected to brokerage accounts or live market feeds"
)
