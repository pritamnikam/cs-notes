# Payment Rails Playbook

Beginner-to-expert guide to payment rails: interactive site, notebook labs and a runnable ledger service.

## Run locally
```
docker compose up --build
```
- Study site: http://localhost:8080
- Jupyter labs: http://localhost:8888 (no token, local use only)
- Ledger API docs: http://localhost:8000/docs

No Docker? Open `site/index.html` directly in a browser.

## Try the ledger
```
curl -X POST localhost:8000/payments -H 'Idempotency-Key: k1' -H 'Content-Type: application/json' \
  -d '{"from_account":"alice","to_account":"shop","amount_cents":500}'
```
Repeat the same call: `replayed` becomes true and the balance does not change.

## Layout
`site/` playbook · `notebooks/` labs · `services/ledger/` FastAPI example · `docker-compose.yml`

## Notes
Teaching material, not legal advice. Regulations change; verify current rules. Teaching code is in-memory and not production ready.
