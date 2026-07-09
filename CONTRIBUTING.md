# Contributing to AlphaEngine

Thanks for your interest! Ways to help:

- **Bugs / ideas**: open a GitHub issue with steps to reproduce or a clear proposal.
- **Code**: fork → branch → PR against `main`. Keep PRs focused (one change per PR).
- **Good first areas**: new factor parameters (`backend/engine/factors.py` + `registry.py`), data ingestion adapters, analytics metrics, tests, docs.

## Dev setup

See the Quick Start in [README.md](README.md). Backend changes: verify `uvicorn main:app` boots and a backtest runs end-to-end. Frontend: `npm run lint && npm run build` must pass.

## Guidelines

- Match existing code style; no new dependencies without discussion in an issue first.
- Factor logic changes must include a note on methodology (what the factor measures and why).
- Never commit database files, credentials, or data dumps.

By contributing you agree your contributions are licensed under the MIT License.
