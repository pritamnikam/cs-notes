# Data Pipeline Architecture Masterclass

A beginner-friendly study guide to data architectures (warehouse, lake, lakehouse, mesh), batch vs stream, Lambda, Kappa, orchestration vs choreography and the patterns around them.

- `site/index.html`: the guide (diagrams, analogies, case study, study plan). Open directly or via Docker.
- `notebooks/`: seven labs. 01-05 use only the standard library (outputs included). 06 (Kafka replay) and 07 (Postgres outbox) use the Docker services and skip cleanly if those are down.
- `docker-compose.yml`: site (8080), JupyterLab (8888, token `masterclass`), Redpanda (Kafka API, 9092), Postgres (5432).
- `scripts/build_notebooks.py`: regenerates the notebooks.

## Quick start
```bash
make up      # then open http://localhost:8080 and http://localhost:8888
make test    # run all notebooks headlessly (needs Python 3.10+)
make down
```
Without Docker: open `site/index.html` in a browser (diagrams need internet for Mermaid and fonts).

## Roadmap
CDC lab (Debezium), an Airflow or Dagster example, a Delta/Iceberg lakehouse lab.
