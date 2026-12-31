# Contributing to Adaptive Trader AI

Bug reports, research documentation improvements, and focused pull requests are welcome.

## Safety and governance boundaries

Every contribution must preserve the project's safety defaults:

- Keep `EXECUTION_MODE=SIGNAL_ONLY` and `DEMO_TRADING_ENABLED=false` as defaults. Live trading is out of scope and prohibited by architecture.
- Keep strategy rules in [`docs/strategy/rule_registry.json`](docs/strategy/rule_registry.json) `UNAPPROVED` unless explicitly reviewed and signed off by the maintainer.
- Never commit `.env`, API tokens, `METRIC_SIGNING_KEY`, MetaTrader 5 credentials, local SQLite databases (`*.db`), or private source documents.
- Do not fabricate backtest results or claim profitability.

## Local test workflow

From the repository root with Python 3.11+ (CI uses Python 3.14):

```powershell
python -m pip install -r requirements-lock.txt
python -m pytest backend/tests -q
```

## Pull request guidelines

- Open a separate branch from `main` for each change.
- Add regression tests under `backend/tests/` for any bug fix or pipeline change.
- Update `README.md`, `.env.example`, and `THIRD_PARTY_NOTICES.md` if configuration or dependencies change.
