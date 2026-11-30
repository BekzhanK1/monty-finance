.PHONY: backend-run frontend-run dev-up dev-down preview

backend-run:
	cd monty-backend && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

frontend-run:
	cd monty-frontend && npm run dev

dev-up:
	docker compose -f docker-compose.dev.yml up --watch

dev-down:
	docker compose -f docker-compose.dev.yml down

# Whole app in the browser without Telegram: demo data, dev login, no real keys (scripts/preview/run.sh).
preview:
	./scripts/preview/run.sh
