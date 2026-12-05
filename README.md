# PortIQ — Autonomous Portfolio Management System

**Yubi Engineering Campus Challenge · Problem 5**

## Live Demo

🚀 **[Launch PortIQ Dashboard](https://portiq-yubi.streamlit.app/)**

Explore the deployed autonomous portfolio management dashboard, including portfolio performance, client accounts, compliance monitoring, benchmarks, and data exports.

**GitHub Repository:** https://github.com/nan1027/PortIQ

PortIQ is a deterministic, multi-agent portfolio-management simulation that manages 50 synthetic client accounts over a 24-month horizon. It combines risk-profile-aware allocation, client-specific suitability restrictions, independent compliance checks, trade execution, transaction-cost accounting, audit trails and an interactive Streamlit dashboard.

> **Research and demonstration system only.** PortIQ uses synthetic clients, assets and returns. It is not investment advice, does not connect to brokerage accounts, and does not execute live trades.

## Highlights

- 50 synthetic accounts, 24 monthly periods and 10 synthetic asset classes.
- Four risk profiles with profile-specific exposure constraints.
- Client-specific prohibited-asset restrictions enforced inside the optimizer and independently checked before execution.
- Long-only mean-variance allocation using expected returns and covariance estimates.
- Monthly optimizer caching keyed by risk profile and prohibited-asset set.
- Execution-time validation, one-way turnover and transaction-cost accounting.
- Per-rebalance audit records and account-level performance metrics.
- Adversarial compliance scenarios and automated invariant/edge-case tests.
- Interactive Streamlit dashboard with overview, performance, client explorer, compliance, benchmark/risk and data-export sections.

## Quick start

Requires Python 3.10 or later.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the simulation:

```powershell
python -m src.main
```

Run the dashboard:

```powershell
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`.

Run all tests:

```powershell
python -m pytest -q tests
```

### macOS / Linux

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.main
python -m streamlit run app.py
python -m pytest -q tests
```

All direct Python dependencies are pinned in `requirements.txt`.

## Dashboard

The Streamlit dashboard presents the same simulation outputs used by the backend:

1. **Overview** — aggregate portfolio value, client risk-profile distribution, restriction coverage and execution outcomes.
2. **Performance** — monthly portfolio history, equity exposure and account performance metrics.
3. **Client explorer** — an individual account's profile, restrictions, holdings, allocation and audit trail.
4. **Compliance & audit** — approval/rejection outcomes, client restriction register, turnover, costs and full audit log.
5. **Benchmark & risk** — descriptive restricted/unrestricted comparisons within each risk profile, plus a restriction audit of proposed and post-trade weights.
6. **Data export** — CSV exports for portfolio history, rebalance audit and allocation history, plus simulation summary JSON.

The dashboard's benchmark is descriptive, not a causal estimate of the effect of restrictions. All reported results are based on deterministic synthetic inputs.

## Architecture

`SimulationOrchestrator` coordinates the system's agents:

1. `MarketDataAgent` generates seeded synthetic monthly returns and estimates expected returns/covariance using observations available before the current month's return.
2. `PortfolioAnalysisAgent` calculates portfolio value, weights and equity exposure.
3. `AllocationAgent` calls a long-only mean-variance optimizer. Prohibited assets receive zero upper bounds inside the optimization problem.
4. `ComplianceAgent` independently checks finite/nonnegative weights, full investment, known assets, prohibited exposures, single-asset caps and equity caps.
5. `ExecutionAgent` revalidates the allocation, calculates one-way turnover, deducts transaction costs and mutates holdings only after validation.
6. `ReportingAgent` records monthly account snapshots and audit information.

Optimizer results are cached within each month by risk profile and prohibited-asset set. Clients with different suitability configurations do not share an optimizer cache entry.

## Financial assumptions and limitations

- Asset return and volatility priors are annualized in `src/config.py`; the simulation converts them to monthly parameters.
- The optimizer maximizes expected monthly return minus a risk-aversion-weighted portfolio variance penalty.
- Transaction costs default to 10 basis points (0.10%) of one-way traded notional.
- One-way turnover is `0.5 * sum(abs(target_weight - current_weight))`.
- Synthetic returns use simplified distributional assumptions. The model does not include taxes, bid-ask spread, market impact, liquidity constraints, live market data, brokerage integration or persistent audit storage.
- The simulation is sequential; parallel execution is a possible future scaling improvement, not a current guarantee.

## Reproducibility and verification

The simulation uses a fixed seed. On the recorded local environment (Windows 11, Intel Core i5-10200H, Python 3.10.11), the latest recorded run produced:

| Measure | Recorded result |
|---|---:|
| Accounts | 50 |
| Monthly periods | 24 |
| Account-month decisions | 1,200 |
| Approved rebalances | 1,200 |
| Rejected baseline rebalances | 0 |
| Ending total assets | ₹5,152,373.06 |
| Average ending account value | ₹103,047.46 |
| Average account CAGR | 1.51% |
| Annualized volatility | 6.76% |
| Sharpe ratio | -0.0616 |
| Maximum drawdown | 8.56% |
| Historical monthly VaR (95%) | 2.74% |
| Total transaction costs | See latest CLI summary |
| Simulation runtime | 2.6595 seconds |

The latest recorded automated test run passed **52 tests in 16.70 seconds**. The baseline run's zero rejected trades does not imply that rejection paths are untested; adversarial compliance scenarios are exercised separately by the test suite.

Runtime and floating-point results may vary slightly across environments. These measurements describe one deterministic synthetic run, not future investment performance.

## Repository layout

```text
PortIQ/
├── .streamlit/
│   └── config.toml
├── app.py
├── README.md
├── SUBMISSION.md
├── requirements.txt
├── Dockerfile
├── src/
└── tests/
```

## Live demo

A hosted Streamlit Community Cloud URL may be added here after deployment and successful verification. The repository and local run instructions remain the canonical reproducible submission.

## Challenge submission

- Candidate: Nandita Rishishwar
- Institution: VIT Bhopal University
- Registration number: 23BCE11405
- Problem: Problem 5 — Autonomous Portfolio Management System
- Repository: https://github.com/nan1027/PortIQ

See [`SUBMISSION.md`](SUBMISSION.md) for the concise technical write-up.
