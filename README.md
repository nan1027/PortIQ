# PortIQ — Autonomous Portfolio Management System

A deterministic, multi-agent portfolio-management simulation for the Yubi Engineering Campus Challenge — Problem 5.

## Scope

- 50 synthetic client accounts over 24 monthly periods
- 10 synthetic asset classes/instruments
- Four risk profiles with client-specific equity and single-asset limits
- Historical/prior-blended expected-return estimates and a covariance-aware mean-variance optimizer
- Client-specific prohibited-asset constraints enforced inside the optimizer and independently checked by compliance
- Execution with configurable transaction costs and one-way turnover tracking
- Per-rebalance audit records and account-level performance metrics
- Reproducible market simulation using a fixed random seed

This is an engineering prototype, not investment advice or a live trading system. It uses synthetic returns and synthetic clients; it does not connect to brokers, exchanges, real client records, or live market data.

## Run

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
python -m src.main
```

Run the test suite:

```bash
python -m pytest -q tests
```

## Architecture

`SimulationOrchestrator` coordinates these agents:

1. `MarketDataAgent` generates seeded synthetic monthly returns and estimates expected returns/covariance from observations available before the current month's return.
2. `PortfolioAnalysisAgent` calculates portfolio value, weights, and equity exposure.
3. `AllocationAgent` calls a long-only mean-variance optimizer. Prohibited assets receive zero upper bounds inside the optimization problem.
4. `ComplianceAgent` independently checks finite/nonnegative weights, full investment, known assets, prohibited exposures, single-asset caps, and equity caps.
5. `ExecutionAgent` revalidates the allocation, calculates one-way turnover, deducts transaction costs, and mutates holdings only after validation.
6. `ReportingAgent` records monthly account snapshots.

Optimizer results are cached within each month by risk profile and prohibited-asset set. Compliance and execution remain client-specific.

## Financial assumptions

- Asset return and volatility priors are annualized in `src/config.py`; the simulation converts them to monthly parameters.
- The optimizer maximizes expected monthly return minus a risk-aversion-weighted portfolio variance penalty.
- Transaction costs default to 10 basis points (0.10%) of one-way traded notional. Change `TRANSACTION_COST_RATE` in `src/config.py` to run other assumptions.
- One-way turnover is `0.5 × sum(abs(target_weight - current_weight))`.
- Taxes, bid-ask spread, market impact, liquidity constraints, and correlated regime shifts are not modeled.

## Engineering invariants

- Target weights sum to 1 within tolerance.
- No negative or non-finite allocation is executed.
- No unknown or prohibited asset is executed.
- Single-asset and equity exposure caps are checked before execution.
- Rejected trades do not mutate portfolio holdings or charge transaction costs.
- Prohibited assets are constrained to zero inside the optimizer.
- Fixed seeds make the simulation reproducible.

See `tests/` for unit, edge-case, optimizer, cache, and simulation tests.
