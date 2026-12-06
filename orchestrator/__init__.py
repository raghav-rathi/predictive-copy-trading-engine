"""Orchestrator for the predictive-copy-trading-engine daily iteration loop.

The orchestrator reads the experiment ledger (repo-root AGENTS.md), plans
the next batch of strategies, and records results back into the ledger so
every day's experiment — wins, losses, and lessons — accumulates in one
place and informs the next day's plan.
"""
