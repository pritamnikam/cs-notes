.PHONY: up down test notebooks
up: ; docker compose up -d --build
down: ; docker compose down
notebooks: ; python scripts/build_notebooks.py
test:
	pip install -q -r requirements.txt
	@for f in notebooks/*.ipynb; do jupyter nbconvert --to notebook --execute --stdout "$$f" > /dev/null && echo "ok $$f"; done
