# Problem 5 — Autonomous Portfolio Management System

Candidate Name: [Full Name]
Institution & Roll Identifier: [College | Roll Number]
GitHub Repository Link: [Public repository URL]
Target Commit Hash: [Frozen commit SHA]

## 1. Problem Definition
PortIQ simulates autonomous portfolio management for 50 synthetic client accounts over 24 monthly periods. Each client has a risk profile, portfolio, and potentially prohibited assets. The system must propose allocations and prevent trades that violate allocation, exposure, or client restrictions.

## 2. Solution Approach with Use Case
At each month, PortIQ estimates expected returns and covariance from prior observations, optimizes an allocation for each distinct risk-profile/restriction combination, validates each client's proposal, executes approved rebalances, deducts transaction costs, and records account values. Synthetic clients and market returns make the evaluation reproducible without paid data or services.

## 3. User Interface Design
The current prototype is CLI-first. `python -m src.main` prints aggregate account counts, approvals/rejections, transaction costs, turnover, risk/return metrics, and runtime. A graphical dashboard is outside the current implementation scope.

## 4. System Architecture & Technical Approach
The system separates market-data, portfolio-analysis, allocation, compliance, execution, and reporting agents. Allocation uses a long-only mean-variance objective with profile-specific risk aversion, an equity cap, and a per-asset cap. Client-prohibited assets receive zero upper bounds inside the optimizer. Compliance independently validates the resulting weights before execution. A monthly cache keyed by profile and prohibited-asset set avoids duplicate optimization work without sharing allocations across clients with different restrictions.

## 5. Invariants, Concurrency & Edge Conditions
The implementation checks finite and nonnegative weights, full investment, known assets, prohibited exposures, equity exposure, and single-asset limits. Execution revalidates proposals and does not mutate holdings or charge fees for rejected trades. Tests cover malformed weights, NaN, negative values, prohibited assets, infeasible restrictions, rejected execution, and reproducibility. The simulation is sequential; this avoids shared-state races and is sufficient for the 50-account workload. Parallel execution is a future scaling option, not a current guarantee.

## 6. Empirical Benchmarks & Performance Metrics
Record the final benchmark from the submission machine after running `python -m pytest -q tests` and `python -m src.main`.
- Environment: [OS, CPU, Python version]
- Test result: [actual passed count and duration]
- Simulation runtime: [actual measured runtime]
- Approved/rejected rebalances: [actual output]
- Total transaction costs and average one-way turnover: [actual output]
- Return/risk metrics: [actual output]
Do not treat synthetic historical results as a forecast or evidence of future investment performance.

## 7. Trade-Off Analysis & Scalability Limits
PortIQ prioritizes deterministic behavior, explainable constraints, and auditability over live-market sophistication. The model uses synthetic returns, simplified Gaussian asset shocks, a static transaction-cost rate, and no taxes, bid-ask spread, market impact, or liquidity constraints. Optimizer caching reduces repeated solves, but large client populations, more assets, and richer constraints will require profiling and possibly parallel optimization. Audit records currently remain in memory.

## 8. AI Assistance Audit Log
AI assistance was used to draft and review code, tests, and documentation. One generated patch initially changed the empty-allocation compliance message from `empty allocation` to `empty or invalid allocation`, which caused an existing test to fail because the test asserted the stable reason string. The failure was diagnosed from the test output and corrected by restoring the original `empty allocation` message while keeping a separate message for other invalid input types. All final test and benchmark values must be taken from the candidate's own environment.
