# System Design & Data Architecture Masterclass

## What is included
- `index.html`: self-contained interactive course website (open in a browser).
- `docker-compose.yml`: local Redpanda, Redpanda Console, PostgreSQL, MinIO and JupyterLab.
- `notebooks/`: guided notebooks from fundamentals to streaming/reliability.
- `services/pipeline/`: small Python producer/consumer examples.

## Prerequisites
Install Docker Desktop (or Docker Engine + Compose plugin), allocate at least 4 GB RAM (6–8 GB recommended), and have a modern browser. No cloud account is needed.

## Start
From this directory:
```bash
docker compose up -d --build
docker compose ps
```
Open:
- Course website: open `index.html` directly in your browser.
- JupyterLab: http://localhost:8888 (token: `local-learning`)
- Redpanda Console: http://localhost:8080
- MinIO console: http://localhost:9001 (user `minioadmin`, password `minioadmin_local_only`)
- PostgreSQL: `localhost:5432` (database `learning`, user `learner`, password `learner_local_only`)
- Kafka API: `localhost:19092` from your host; `redpanda:9092` inside Compose network.

In Jupyter, open `notebooks/` and run notebooks in order. The streaming notebook connects to `redpanda:9092` when run inside the Jupyter container. Python examples under `services/pipeline` can be run inside the Jupyter container or adapted for host execution.

## Stop and reset
```bash
docker compose down
# Destructive: also deletes all local broker/database/object-store data
docker compose down -v
```

## Lab exercises
1. Run the batch notebook; introduce a duplicate transaction and observe the quality check.
2. Publish payment events and consume them with a separate consumer group.
3. Stop the consumer, publish more events, restart it and observe retained events.
4. Add a new optional field to the event; discuss schema compatibility.
5. Make the consumer fail on a chosen event; route it to a DLQ.
6. Change partition count in a disposable topic and discuss ordering/key implications.
7. Compare a scheduled batch summary with a streaming running total.

## Safety and production caveats
This is a single-node local learning stack, not a production reference deployment. Credentials are deliberately simple and must never be reused outside localhost. Do not expose these ports to the public internet. Production requires TLS, authentication/authorization, secret management, backups, monitoring, multi-node fault tolerance, capacity planning, retention policies, upgrade testing and security review. Image tags are pinned as examples; check vendor release notes and compatibility before upgrading.

## Suggested progression
Understand requirements -> draw context/data-flow diagrams -> define event contracts -> build batch flow -> build streaming flow -> introduce failures -> add observability/governance -> document ADRs and trade-offs.
