# Task Manager API (Flask + OpenAPI docs)

[![CI](https://github.com/ltopalis/task-manager-flask/actions/workflows/ci.yml/badge.svg?branch=swagger-version)](https://github.com/ltopalis/task-manager-flask/actions/workflows/ci.yml?query=branch%3Aswagger-version)

A production-style REST API built with **Flask** and **PostgreSQL**: user registration and login with JWT, per-user task management, database migrations, automated tests, interactive API documentation (Swagger UI), a Docker setup and CI.

This is the Flask implementation of the same API I also built with FastAPI ([task-manager-api](https://github.com/ltopalis/task-manager-api)). Both expose the same endpoints and behaviour, so you can compare the two approaches side by side.

> **Branches.** The default branch uses plain Flask with manual request validation. **This branch** (`swagger-version`) adds [Flask-OpenAPI3](https://github.com/luolingchun/flask-openapi3): request validation is declared with type hints, and an OpenAPI document with Swagger UI is generated from the same Pydantic models.

## Features

- JWT authentication: register, login, protected endpoints (passwords hashed with Argon2)
- Task CRUD with pagination and filtering
- Strict per-user data isolation: a user can never read or modify another user's tasks
- Request validation with Pydantic and consistent JSON error responses
- **Interactive API documentation (Swagger UI)** generated from the code
- PostgreSQL with SQLAlchemy 2.0 and Flask-Migrate (Alembic) migrations
- Automated tests (pytest), run on every push by GitHub Actions
- Docker and Docker Compose: the whole stack starts with one command
- Production server (gunicorn), non-root container user

## Tech stack

| Area | Tools |
|---|---|
| API | Flask 3, blueprints, application factory pattern |
| Validation and docs | Pydantic v2, Flask-OpenAPI3 (Swagger UI) |
| Database | PostgreSQL 16, Flask-SQLAlchemy (SQLAlchemy 2.0), Flask-Migrate |
| Auth | Flask-JWT-Extended, pwdlib (Argon2) |
| Testing | pytest, Flask test client |
| DevOps | Docker, Docker Compose, gunicorn, GitHub Actions |

## Interactive API docs

Once the app is running, open **`/openapi/swagger`** (the root URL `/` redirects there):

- Docker: <http://localhost:8000/openapi/swagger>
- Local dev server: <http://127.0.0.1:5000/openapi/swagger>
- The raw OpenAPI document is available at `/openapi/openapi.json`.

To call protected endpoints from Swagger UI:

1. Use **Try it out** on `POST /auth/register`, then on `POST /auth/login`.
2. Copy the `access_token` from the login response.
3. Click **Authorize** and paste the token.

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

## Quick start (Docker)

```bash
git clone --branch swagger-version https://github.com/ltopalis/task-manager-flask.git
cd task-manager-flask
cp .env.example .env        # then edit the values (see Configuration)
docker compose up --build
```

The API listens on <http://localhost:8000> and the docs are at <http://localhost:8000/openapi/swagger>. Database migrations are applied automatically on startup.

Generate a value for `SECRET_KEY` with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Using the API from the command line

```bash
# 1. Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "demo@example.com", "password": "correct-horse-battery"}'

# 2. Log in (JSON body)
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "demo@example.com", "password": "correct-horse-battery"}'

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

The suite covers registration and login, token validation (tampered and expired tokens), task CRUD, pagination and filtering, input validation, user isolation, and the generated OpenAPI document.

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
  __init__.py        # application factory (create_app), docs setup, root redirect
  config.py          # Config and TestConfig, read from environment variables
  extensions.py      # db, migrate, jwt instances
  models.py          # SQLAlchemy models
  schemas.py         # Pydantic models (request, response, query and path parameters)
  security.py        # password hashing
  validation.py      # JSON error response for validation errors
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

- **One source of truth for validation and docs.** Request bodies, query parameters and path parameters are Pydantic models. The same models validate requests and generate the OpenAPI document.
- **Every task route requires a valid token**, enforced once for the whole blueprint (`before_request`) so a new endpoint cannot be left unprotected by accident. The tests verify it.
- **Other users' resources return `404`, not `403`**, so the API never confirms that a resource exists.
- **JWT errors are normalised to `401`** with a consistent JSON body (Flask-JWT-Extended returns `422` for malformed tokens by default).
- **Validation errors never echo the submitted values**, so a rejected password is not sent back in the response. This overrides the library default, and a test covers it.
- **Login errors are identical** for an unknown email and a wrong password, and a dummy hash is verified for unknown emails to even out response times.
- **Emails are normalised to lower case**, and uniqueness is enforced by the database, so concurrent duplicate registrations are handled safely (`409`).
- **`PATCH` rejects explicit `null`** for fields that cannot be null (`422` instead of a database error).
- **Database parameters are hidden from error messages**, so logs never contain emails or password hashes.
- **Secrets only come from the environment**, and the container runs gunicorn as a non-root user.

## Deployment

The app ships as a Docker image that applies migrations on start and listens on `$PORT` (default `8000`) with gunicorn. Any container host works: set `DATABASE_URL` and `SECRET_KEY` (and optionally `ACCESS_TOKEN_EXPIRE_MINUTES`) as environment variables on the host.

## License

Released under the MIT License. See the `LICENSE` file.
