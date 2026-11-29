I've built the Workplace Investment Playbook as a GitHub-ready repo in `workplace-investment-playbook.zip`. I ran the unit tests (7 passed) and all five notebooks' code cells in Python, and smoke-tested the API in-process. I haven't run `docker compose up` here, so check that on your machine.

**Run it:** unzip, then `docker compose up --build`.
- Website: http://localhost:8080
- API docs: http://localhost:8000/docs
- Notebooks: http://localhost:8888

Without Docker, run `pytest -q` and open `site/index.html`.

**What's in it**
- **Website:** 12 chapters in simple English, plus a glossary and a six-question quiz.
  - Chapters: a learning roadmap, who does what, qualified vs non-qualified plans, recordkeeping, goal-based record keeping, business models, regulations, standards, architecture patterns, GenAI and agentic AI, and five case studies.
  - It has five Mermaid diagrams (system flow, trade-cycle sequence, goal-based layering, architecture, agent guardrails), analogies, and two calculators (employer match, and chance of reaching a goal).
- **Notebooks:**
  1. Match and vesting.
  2. Unit-value accounting and reconciliation.
  3. Goal-based Monte Carlo projection.
  4. Nondiscrimination (ADP) testing.
  5. An agent with guardrails.
- **API:** a small FastAPI service (`/match`, `/adp`, `/goal/projection`, `/ledger/post`, `/agent`) built on `core/wip.py`, which the notebooks and tests also use.
- **Patterns:** event-sourced ledger, double-entry units, idempotent batch with reconciliation, rules engine, strangler fig, and "models propose, deterministic systems decide, humans approve."

**Things to know**
- **Check the numbers:** the 2026 IRS limits in `core/wip.py` (such as the 402(g) deferral limit and the compensation cap) are from memory, so check them against current IRS guidance.
- **Diagrams need internet:** the site loads Mermaid from a CDN. Offline, you see the diagram source instead.
- **Teaching scope:** the ADP test is simplified, and the agent is a rule-based router with no LLM so it runs offline.
- **Standards chapter:** it lists names to research (NSCC/DTCC, SPARK, ISO 20022), not detailed specs.

For next steps, I can deepen any chapter (409A, 5500 filings, QDROs), add an LLM-backed agent with a RAG service in Docker, or write a printable PDF study guide.