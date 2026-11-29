I'm building the notebooks now; I need to install the Jupyter tooling so I can run them and confirm they work.

I built a repo called `data-architecture-masterclass.zip` that you can unzip, `git init` and push to GitHub. I ran the three notebooks and all of them pass, so GitHub will show their outputs. I haven't started the Docker services or opened the site in a browser, so those are untested. I only checked that `docker-compose.yml` parses.

**What's inside**
- **Study site:** `site/index.html` is a single page with a sidebar, in plain English with water-system analogies. It covers:
  - data warehouse, lake, lakehouse and mesh, plus the bronze/silver/gold layers
  - batch vs stream
  - Lambda and Kappa
  - orchestration vs choreography
  - eight design patterns (idempotent writes, CDC, outbox, saga and others)
  - a decision flowchart
  - a ride-hailing case study
  - a 4-week study plan and a glossary
- **Notebooks:** each uses only the Python standard library, so no setup is needed.
  - `01_lambda_vs_kappa` solves one problem both ways and shows a Kappa replay.
  - `02_orchestration_vs_choreography` compares a DAG runner with an event bus.
  - `03_idempotency_and_replay` shows why duplicate deliveries are safe when writes are idempotent.
- **Docker:** `make up` starts the site at `localhost:8080`, JupyterLab at `localhost:8888` (token `masterclass`), Redpanda (Kafka-compatible) and Postgres. `make test` runs every notebook headlessly.
- **Repo files:** a README, `.gitignore` and `requirements.txt`, plus `scripts/build_notebooks.py` to regenerate the notebooks.

- **"Gamma":** it isn't an established architecture name. You may mean Delta (lakehouse) or Zeta, and the site has a short section on both. If you saw "gamma" somewhere specific, tell me and I'll adjust.
- **Mermaid diagrams:** they load from a CDN, so the site needs internet for diagrams and fonts.
- **Services not used yet:** Redpanda and Postgres run, but no notebook uses them. I kept this first build lean so it would finish reliably.

**Next steps I can add**
- A Kafka producer/consumer notebook against Redpanda.
- An outbox/CDC lab on Postgres.
- An Airflow or Dagster example.
- A Delta/Iceberg lakehouse lab.
- Medallion and saga notebooks.

Which should come first?


Going ahead with the four I listed first: medallion and saga (pure Python, fully verifiable here), and Kafka replay and outbox labs that use the Redpanda and Postgres containers.

I added four notebooks (04–07) and rezipped the repo as `data-architecture-masterclass.zip`. Notebooks 04 and 05 ran and pass here. Notebooks 06 and 07 have not been run against real services.

- **`04_medallion_layers`:** six raw rows become three clean rows. Two are quarantined (a bad amount and a missing user), one duplicate is dropped, and a quality gate checks the gold total against silver.
- **`05_saga_compensation`:** a happy path, then a failure at the last step that undoes the earlier steps in reverse. The final state matches the starting state.
- **`06_kafka_kappa_replay`:** it produces 30 events to a Redpanda topic and reads them with two consumer groups. The second group uses new logic and replays from offset 0.
- **`07_outbox_postgres`:** it saves an order and its event in one transaction. A crash before the event is written rolls both back, and a relay then publishes the unsent rows.

I couldn't start Docker in my environment. Notebooks 06 and 07 detect a missing broker or database and skip cleanly, and that skip path is the only part I ran. Please run `make up`, then run both notebooks in JupyterLab. If either errors, send me the message and I'll fix it.

The site's lab section and the README now list all seven notebooks. Next I can add a CDC lab with Debezium, an Airflow or Dagster pipeline, or a Delta/Iceberg lakehouse lab. Which one do you want?