# Task Manager API (Flask)

[![CI](https://github.com/ltopalis/task-manager-flask/actions/workflows/ci.yml/badge.svg)](https://github.com/ltopalis/task-manager-flask/actions/workflows/ci.yml)

A production-style REST API built with **Flask** and **PostgreSQL**: user registration and login with JWT, per-user task management, database migrations, automated tests, a Docker setup and CI.

This is the Flask implementation of the same API I also built with FastAPI ([task-manager-api](https://github.com/ltopalis/task-manager-api)). Both expose the same endpoints and behaviour and are covered by an equivalent 30-test suite, so you can compare the two approaches side by side.

## Features

- JWT authentication: register, login, protected endpoints (passwords hashed with Argon2)
- Task CRUD with pagination and filtering
- Strict per-user data isolation: a user can never read or modify another user's tasks
- Request validation with Pydantic and consistent JSON error responses
- PostgreSQL with SQLAlchemy 2.0 and Flask-Migrate (Alembic) migrations
- 30 automated tests (pytest), run on every push by GitHub Actions
- Docker and Docker Compose: the whole stack starts with one command
- Production server (gunicorn), non-root container user

## Tech stack

| Area | Tools |
|---|---|
| API | Flask 3, Flask blueprints (application factory pattern) |
| Validation | Pydantic v2 |
| Database | PostgreSQL 16, Flask-SQLAlchemy (SQLAlchemy 2.0), Flask-Migrate |
| Auth | Flask-JWT-Extended, pwdlib (Argon2) |
| Testing | pytest, Flask test client |
| DevOps | Docker, Docker Compose, gunicorn, GitHub Actions |

## API overview

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | no | Health check |
| POST | `/auth/register` | no | Create an account (`409` if the email exists) |
| POST | `/auth/login` | no | Get an access token (JSON body with `email` and `password`) |
| GET | `/auth/me` | yes | Current user |
| POST | `/tasks` | yes | Create a task (`201`) |
| GET | `/tasks` | yes | List your tasks (`skip`, `limit` 1-100, `done` filter) |
| GET | `/tasks/<id>` | yes | Get one task (`404` if it does not exist or is not yours) |
| PATCH | `/tasks/<id>` | yes | Partial update |
| DELETE | `/tasks/<id>` | yes | Delete (`204`) |

Flask does not generate interactive API docs out of the box, so the endpoints are documented here. (The FastAPI version ships with Swagger UI.)

## Quick start (Docker)

```bash
git clone https://github.com/ltopalis/task-manager-flask.git
cd task-manager-flask
cp .env.example .env        # then edit the values (see Configuration)
docker compose up --build
```

The API listens on <http://localhost:8000>. Database migrations are applied automatically on startup.

```bash
curl http://localhost:8000/health
```

Generate a value for `SECRET_KEY` with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Using the API

```bash
# 1. Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "demo@example.com", "password": "correct-house-battery"}'

# 2. Log in (JSON body)
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "demo@example.com", "password": "correct-house-battery"}'

# 3. Call a protected endpoint with the returned token
curl -X POST http://localhost:8000/tasks \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Write the README"}'

curl "http://localhost:8000/tasks?done=false&limit=10" \
  -H "Authorization: Bearer <access_token>"
```

## Configuration

All configuration comes from environment variables (see `.env.example`).

| Variable | Description |
|---|---|
| `DATABASE_URL` | SQLAlchemy URL, e.g. `postgresql+psycopg://user:password@host:5432/dbname` |
| `SECRET_KEY` | Secret used to sign JWTs. Use a long random value and never commit it |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime (default `30`) |
| `POSTGRES_PASSWORD`, `POSTGRES_DB` | Used by Docker Compose to create the database container |
| `TEST_DATABASE_URL` | Database used by the tests (its name must end in `_test`) |

## Local development (without Docker)

Requires Python 3.14 and a running PostgreSQL instance.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# set DATABASE_URL and SECRET_KEY in .env, then:
flask --app app db upgrade
flask --app app run --debug
```

## Tests

The tests run against a separate database and refuse to run against one whose name does not end in `_test`. Each test starts with empty tables.

```bash
# create the test database once (adjust the container/service name to your setup)
docker compose exec db psql -U postgres -c "CREATE DATABASE tasks_flask_test;"

# point the tests at it, for example in .env:
# TEST_DATABASE_URL=postgresql+psycopg://postgres:<password>@localhost:5433/tasks_flask_test
pytest -v
```

The suite covers registration and login, token validation (tampered and expired tokens), task CRUD, pagination and filtering, input validation, and user isolation.

## Database migrations

Schema changes are managed with Flask-Migrate (Alembic).

```bash
flask --app app db migrate -m "describe the change"   # review the generated file!
flask --app app db upgrade
flask --app app db current
flask --app app db downgrade
```

## Project structure

```
app/
  __init__.py        # application factory (create_app)
  config.py          # Config and TestConfig, read from environment variables
  extensions.py      # db, migrate, jwt instances
  models.py          # SQLAlchemy models
  schemas.py         # Pydantic request/response schemas
  security.py        # password hashing
  validation.py      # request body / query parsing helpers
  blueprints/
    auth.py          # register, login, me (+ JWT error handlers)
    tasks.py         # task endpoints
migrations/          # database migrations
tests/               # pytest suite
Dockerfile
docker-compose.yml
.github/workflows/ci.yml
```

## Design decisions

- **Every task route requires a valid token**, enforced once for the whole blueprint (`before_request`) so a new endpoint cannot be left unprotected by accident. The tests verify it.
- **Other users' resources return `404`, not `403`**, so the API never confirms that a resource exists.
- **JWT errors are normalised to `401`** with a consistent JSON body (Flask-JWT-Extended returns `422` for malformed tokens by default).
- **Login errors are identical** for an unknown email and a wrong password, and a dummy hash is verified for unknown emails to even out response times.
- **Emails are normalised to lower case**, and uniqueness is enforced by the database, so concurrent duplicate registrations are handled safely (`409`).
- **`PATCH` rejects explicit `null`** for fields that cannot be null (`422` instead of a database error).
- **Database parameters are hidden from error messages**, so logs never contain emails or password hashes.
- **Secrets only come from the environment**, and the container runs gunicorn as a non-root user.

## Deployment

The app ships as a Docker image that applies migrations on start and listens on `$PORT` (default `8000`) with gunicorn. Any container host works: set `DATABASE_URL` and `SECRET_KEY` (and optionally `ACCESS_TOKEN_EXPIRE_MINUTES`) as environment variables on the host.

## License

Released under the MIT License. See the `LICENSE` file.