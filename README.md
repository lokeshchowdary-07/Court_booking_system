# Court Booking System

Scaffold for the community sports court booking API. See [DESIGN.md](DESIGN.md) for the full architecture, assumptions, client questions, and implementation plan, and [LIMITATIONS.md](LIMITATIONS.md) for known constraints.

## Running with Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

The API listens on `http://localhost:8000` (`GET /health`).

## Local Development Checks

```bash
pip install -e ".[dev]"
make lint
make typecheck
make test
```

## Project Structure

- `DESIGN.md` — architecture, assumptions, open questions, data model, guarantees, test plan
- `LIMITATIONS.md` — documented operational and design limitations
- `app/` — FastAPI app, config, DB wiring, clock protocol, errors, dependencies, SQLAlchemy models, Pydantic schemas, stubbed routers, and unimplemented service signatures
- `migrations/` — Alembic setup with initial empty placeholder revision
- `tests/` — real-Postgres fixtures, fake clock, and `/health` smoke test
