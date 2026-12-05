# Problem 5 — Autonomous Portfolio Management System

**Project:** PortIQ  
**Candidate Name:** Nandita Rishishwar  
**Institution:** VIT Bhopal University  
**Registration Number:** 23BCE11405  
**GitHub Repository:** https://github.com/nan1027/PortIQ  
**Frozen Implementation Commit SHA: 127c2a365c090d90a753f99718b820ef3db1b55a**

## 1\. Problem Definition

PortIQ simulates autonomous portfolio management for 50 synthetic client accounts over 24 monthly periods. Each client has a risk profile and may have prohibited assets. The system must propose suitable allocations, enforce portfolio constraints, prevent prohibited trades, execute approved rebalances and maintain an auditable record.

## 2\. Solution Approach with Use Case

Each month, the system estimates expected returns and covariance from prior observations, optimizes allocations for each distinct risk-profile/restriction combination, validates each client's proposal, executes approved rebalances, deducts transaction costs and records account values. The Streamlit interface exposes portfolio-level results, individual accounts, compliance evidence, risk comparisons and downloadable outputs. Synthetic data and a fixed seed make the workload reproducible without paid data or services.

## 3\. User Interface Design

The Streamlit dashboard provides six sections: Overview, Performance, Client Explorer, Compliance \& Audit, Benchmark \& Risk, and Data Export. It displays aggregate KPIs, portfolio histories, risk-profile and restriction distributions, client holdings, audit trails, restricted-versus-unrestricted profile comparisons, restriction-audit results and downloadable CSV/JSON outputs. The interface is a research/demo view of a synthetic simulation, not a live trading terminal.

## 4\. System Architecture \& Technical Approach

The system separates market-data, portfolio-analysis, allocation, compliance, execution and reporting agents. Allocation uses a long-only mean-variance objective with risk-profile-specific risk aversion, equity exposure caps and per-asset caps. Prohibited assets receive zero upper bounds inside the optimizer. Compliance independently validates finite/nonnegative weights, full investment, known assets, prohibited exposures and concentration limits before execution.

A monthly cache keyed by risk profile and prohibited-asset set avoids duplicate optimizer solves without sharing allocations across different suitability configurations. Streamlit is a presentation layer over the simulation outputs.

## 5\. Invariants, Concurrency \& Edge Conditions

The implementation checks finite and nonnegative weights, full investment, known assets, prohibited exposures, equity exposure and single-asset limits. Execution revalidates proposals and does not mutate holdings or charge fees for rejected trades. Tests cover malformed weights, NaN, negative values, prohibited assets, infeasible restrictions, rejected execution, reproducibility, cache separation and adversarial compliance cases. The simulation is sequential; this avoids shared-state races for the 50-account workload. Parallel execution is not claimed as a current capability.

## 6\. Empirical Benchmarks \& Performance Metrics

Recorded locally on Windows 11, Intel Core i5-10200H CPU @ 2.40GHz, and Python 3.10.11:

* Workload: 50 clients × 24 months = 1,200 account-month decisions.
* Latest recorded test suite: 52 passed in 16.70 seconds.
* Latest recorded simulation runtime: 2.6595 seconds.
* Rebalances: 1,200 approved and 0 rejected in the baseline run.
* Ending total assets: ₹5,152,373.06; average ending account value: ₹103,047.46.
* Average account metrics: total return 3.05%, CAGR 1.51%, annualized volatility 6.76%, Sharpe ratio -0.0616, maximum drawdown 8.56%, and historical monthly VaR (95%) 2.74%.

These figures describe one deterministic synthetic run, not a forecast. The baseline's zero rejected trades is not evidence that rejection paths are absent; adversarial cases are tested separately. The benchmark comparison is descriptive and not a causal estimate of restriction effects.

## 7\. Trade-Off Analysis \& Scalability Limits

PortIQ prioritizes deterministic behavior, explainable constraints and auditability over live-market sophistication. It uses synthetic returns, simplified market assumptions, a static transaction-cost rate and in-memory audit records. At 10× scale (500 clients), the sequential simulation and repeated per-month optimization/audit work are likely bottlenecks. The next steps would be profiling, parallelizing independent client/profile optimization where safe, and moving audit history to durable storage. Taxes, bid-ask spread, market impact and liquidity constraints are not modeled.

## 8\. AI Assistance Audit Log

ChatGPT (GPT-6) was used to assist with code, test and documentation drafting/review. An AI-generated compliance patch changed an established empty-allocation reason string, causing a test failure. The mismatch was diagnosed from the failing assertion and corrected by restoring the stable reason string while retaining separate handling for other invalid inputs. A later cache-test update initially omitted an existing second test; Git history was used to recover it, and both cache tests were restored and passed.

