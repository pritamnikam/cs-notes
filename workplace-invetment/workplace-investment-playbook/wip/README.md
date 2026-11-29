# Workplace Investment Playbook

Noob-to-expert study guide for workplace investing: plans, recordkeeping, goal-based record keeping, business models, compliance, standards, architecture and GenAI/agentic AI.

## What is inside
| Path | What |
|---|---|
| `site/index.html` | Interactive playbook website (12 chapters, diagrams, calculators, quiz, glossary) |
| `notebooks/` | 5 Jupyter notebooks with runnable examples |
| `core/wip.py` | Teaching logic: match, vesting, unit ledger, ADP test, goal projection, guarded agent |
| `services/api/` | FastAPI service exposing the core logic |
| `tests/` | pytest suite |
| `docker-compose.yml` | Runs site, API and JupyterLab |

## Run it
```bash
docker compose up --build
# Site       http://localhost:8080
# API docs   http://localhost:8000/docs
# Notebooks  http://localhost:8888
```
Without Docker: `pip install pytest fastapi httpx uvicorn && pytest -q`, then open `site/index.html`.
The site loads Mermaid from a CDN, so diagrams need internet (otherwise you see the diagram source).

## Study path
Follow the roadmap in chapter 1. Do the notebook for each level.

## Disclaimer
Educational material, not legal, tax or investment advice. Limits and thresholds in `core/wip.py` are teaching values; verify with current IRS and DOL guidance.

## Regenerate notebooks
`python tools/make_notebooks.py`
