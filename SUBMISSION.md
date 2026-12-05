# Problem 5 — Autonomous Portfolio Management System

**Project:** PortIQ  
**Candidate Name:** Nandita Rishishwar  
**Institution:** VIT Bhopal University  
**Registration Number:** 23BCE11405  
**GitHub Repository:** https://github.com/nan1027/PortIQ  
**Frozen Submission Commit SHA:** Record the final commit SHA separately at submission after this file is committed.

## 1. Problem Definition

PortIQ simulates autonomous portfolio management for 50 synthetic client accounts over 24 monthly periods. Each client has a risk profile, portfolio, and potentially prohibited assets. The system proposes allocations and prevents trades that violate allocation, exposure, or client-specific restrictions.

## 2. Solution Approach with Use Case

At each month, PortIQ estimates expected returns and covariance from prior observations, optimizes allocations for each distinct risk-profile and restriction combination, validates each client's proposal, executes approved rebalances, deducts transaction costs, and records account values. Synthetic clients and market returns make the evaluation reproducible without paid data or services.

## 3. User Interface Design

The current prototype is CLI-first. Running `python -m src.main` prints account counts, approvals and rejections, transaction costs, turnover, return and risk metrics, and runtime. A graphical dashboard is outside the current implementation scope.

## 4. System Architecture & Technical Approach

The system separates market-data, portfolio-analysis, allocation, compliance, execution, and reporting agents. Allocation uses a long-only mean-variance objective with profile-specific risk aversion, an equity cap, and a per-asset cap. Client-prohibited assets receive zero upper bounds inside the optimizer. Compliance independently validates the resulting weights before execution.

A monthly cache keyed by risk profile and prohibited-asset set avoids duplicate optimization work without sharing allocations across clients with different restrictions.

## 5. Invariants, Concurrency & Edge Conditions

The implementation checks finite and nonnegative weights, full investment, known assets, prohibited exposures, equity exposure, and single-asset limits. Execution revalidates proposals and does not mutate holdings or charge fees for rejected trades. Tests cover malformed weights, NaN, negative values, prohibited assets, infeasible restrictions, rejected execution, and reproducibility. The simulation is sequential; this avoids shared-state races and is sufficient for the 50-account workload. Parallel execution is a future scaling option, not a current guarantee.

## 6. Empirical Benchmarks & Performance Metrics

Measured locally on **Windows 11 Home Single Language**, **Intel Core i5-10200H CPU @ 2.40GHz**, and **Python 3.10.11**:

- Automated tests: **45 passed in 7.19 seconds** (`python -m pytest -q tests`).
- Simulation workload: **50 clients × 24 months = 1,200 account-months**.
- Simulation runtime: **2.2444 seconds** (`python -m src.main`).
- Rebalances: **1,200 approved; 0 rejected** in the baseline simulation.
- Ending total assets: **₹5,124,852.44**; average ending account value: **₹102,497.05**.
- Total transaction costs: **₹26,778.19**; average one-way turnover: **22.3466%**.
- Average account metrics: total return **2.50%**, CAGR **1.23%**, annualized volatility **6.76%**, Sharpe ratio **-0.1021**, maximum drawdown **8.75%**, and historical VaR (95%) **2.76%**.

These are results from one deterministic synthetic simulation, not a forecast or evidence of future investment performance. The zero rejected rebalances figure describes the baseline run only; rejection behavior is exercised separately by adversarial tests.

## 7. Trade-Off Analysis & Scalability Limits

PortIQ prioritizes deterministic behavior, explainable constraints, and auditability over live-market sophistication. The model uses synthetic returns, simplified Gaussian asset shocks, a static transaction-cost rate, and no taxes, bid-ask spread, market impact, or liquidity constraints. Optimizer caching reduces repeated solves, but larger client populations, more assets, and richer constraints will require profiling and potentially parallel optimization. Audit records currently remain in memory.

## 8. AI Assistance Audit Log

AI assistance was used to draft and review code, tests, and documentation. One generated patch initially changed the empty-allocation compliance message from `empty allocation` to `empty or invalid allocation`, causing an existing test to fail because it asserted the stable reason string. The failure was diagnosed from the test output and corrected by restoring the original `empty allocation` message while retaining a separate message for other invalid input types.
