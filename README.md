AI Daily Scheduler — Phase 1

Overview
- FastAPI backend with an agent orchestrator (CrewAI-ready) and basic services for user profiles, calendar integration, and recommendations.
- Phase 1 focuses on scaffolding, core interfaces, and minimal working logic with stubs to be replaced with real integrations.

Runbook (local dev)
- Create a virtualenv with Python 3.11+ (Python 3.12 recommended) and install `requirements.txt`.
- Copy `.env.example` to `.env` and set values as needed (see `app/core/config.py` for keys).
- Run the API: `uvicorn app.main:app --reload`.

Structure
- app/main.py — FastAPI app and routes
- app/agents/orchestrator.py — CrewAI-compatible orchestrator and agents
- app/models/user_profile.py — Pydantic models for profiles and interactions
- app/services/user_profile_service.py — In-memory profile + feedback store (Phase 1)
- app/services/recommendation_engine.py — Simple recommendation heuristics
- app/integrations/calendar_manager.py — Calendar interfaces and in-memory provider
- app/core/config.py — Settings via Pydantic BaseSettings
- app/core/database.py — Placeholder for future Postgres integration
- app/core/auth.py — JWT/OAuth plumbing placeholders
- app/tasks/celery_app.py — Celery skeleton placeholder
- app/db/base.py — SQLAlchemy Declarative Base
- app/db/models.py — ORM models for profiles and interactions
- alembic/ — Migrations (env + initial revision)

Notes
- CrewAI and external integrations are optional at import time; code includes safe fallbacks so the API can start without them.
- Replace in-memory stores with Postgres + ChromaDB in Phase 1.2.

Environment & Config
- Use `.env.example` as a template: `cp .env.example .env`.
- Development convenience: if a database is reachable, tables are auto-created on startup in development (when `ENVIRONMENT=development` or `DEBUG=true`).
- Non‑dev environments: automatic table creation is disabled. Use Alembic migrations to manage schema.

Database (Postgres + Alembic)
- Ensure a local Postgres is running (Docker or native) matching `DATABASE_URL` in `.env`.
- Recommended (Docker):
  - Create a persistent volume (optional): `docker volume create pgdata_ai_scheduler`
  - Start Postgres on host port 5433: `docker run --name ai-scheduler-pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=ai_daily_scheduler -v pgdata_ai_scheduler:/var/lib/postgresql/data -p 5433:5432 -d postgres:16`
  - Example `DATABASE_URL`: `postgresql+asyncpg://postgres:postgres@localhost:5433/ai_daily_scheduler`
- Dependencies: ensure `asyncpg` (driver) is installed in your venv (listed in `requirements.txt`). If needed for your platform, install `greenlet`.
- Development (auto‑create): the API will auto‑create tables when `ENVIRONMENT=development` or `DEBUG=true` and DB is reachable.
- Alembic (preferred for team/prod):
  - Apply latest: `alembic upgrade head`
  - Stamp existing DB to head (when tables already exist): `alembic stamp head`
  - Create new revision from model changes: `alembic revision -m "message" --autogenerate`
