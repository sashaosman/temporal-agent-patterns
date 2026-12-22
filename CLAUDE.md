# Temporal Agent Patterns

Durable execution patterns for AI agent platforms, built on Temporal.

## Commands (verified)
```bash
pip install -e ".[dev]"     # Python >=3.10, temporalio>=1.7
python -m pytest -q         # 36 tests. No Temporal server needed.
```
Pytest is configured in `pyproject.toml` (`pythonpath = ["src"]`). Package name on disk is `patterns`, not `temporal_agent_patterns`.

Running for real needs a server, which tests deliberately do not:
```bash
temporal server start-dev
python -m patterns.worker   # TEMPORAL_ADDRESS, default localhost:7233
```

## Layout
- `src/patterns/workflows.py` ResearchWithApproval, FanOutResearch, ScheduledDigest
- `activities.py` all I/O lives here. Workflows never do I/O.
- `models.py` deterministic stand in payloads, so logic is testable offline
- `policies.py` retry and timeout presets by activity kind
- `fanout.py` partial failure collection. One branch must not sink the rest.
- `saga.py` reverse order compensation. `worker.py` entry point.
- `examples/` runnable variants: approval timeout, continue as new, saga, heartbeat, scheduled digest.

## Conventions
- Python, src layout, `from __future__ import annotations`, dataclasses over dicts at boundaries.
- No new runtime dependency without a reason in the PR/commit text. Tests are plain pytest functions, no fixtures framework, no network.
- Module docstrings explain why, not what. Keep that voice. Short, concrete, no marketing.
- Every behaviour change gets a test in `tests/`, named for the behaviour.
- Do not edit `*.egg-info/`, `__pycache__/`, `.pytest_cache/`. They are build output.

## Watch out
- Workflow code must stay deterministic: no wall clock, randomness, network or file I/O outside activities. That is the whole point of the repo.
- Do not make the test suite require a live Temporal server.
