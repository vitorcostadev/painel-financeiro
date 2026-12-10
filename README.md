# Painel Financeiro API

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?style=flat-square&logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=flat-square&logo=mysql&logoColor=white)

An educational backend project for learning how to build an asynchronous REST API with FastAPI, SQLAlchemy, and MySQL. It demonstrates family registration, financial categories, transactions, and monthly summaries.

> [!WARNING]
> **Learning project only — this backend is not production-ready.** Do not deploy it as a public service or use it with real accounts, personal information, or financial records. Its implementation and tests are examples for study, not a security, reliability, privacy, or regulatory assurance. Production use would require substantial engineering, threat modeling, independent security review, operational safeguards, and legal/compliance assessment.

## Features

- Family registration and email/password authentication.
- JWT access tokens, HttpOnly cookies, and server-side token revocation on logout.
- Family-scoped categories and transactions.
- Transaction filtering and pagination, with monthly summaries by category.
- Database schema management through Alembic migrations.

## Requirements

- Python 3.12
- Poetry
- MySQL 8.0 for running the API

Tests use an in-memory SQLite database by default.

## Local quick start

The steps below run the API locally for learning and experimentation.

1. Install the Python dependencies:

   ```bash
   poetry install
   ```

2. Create the environment file:

   ```bash
   cp .env.example .env
   ```

   Set the database URL and a secret key in `.env`:

   ```dotenv
   DATABASE_URL=mysql+asyncmy://<user>:<password>@localhost:3306/painel_financeiro?charset=utf8mb4
   SECRET_KEY=<secret>
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   ENVIRONMENT=development
   CORS_ORIGINS=https://client.example.com
   ```

   Create the database before applying migrations. Generate a secret with `openssl rand -hex 32`. URL-encode reserved characters in the database username or password.

3. Apply the schema migrations:

   ```bash
   poetry run alembic upgrade head
   ```

4. Start the development server:

   ```bash
   poetry run uvicorn src.main:app --reload
   ```

   Or run `./run.sh`, which starts the same development server using the Poetry or project virtual environment.

The API listens on `http://localhost:8000`. Interactive API documentation is available at [`/docs`](http://localhost:8000/docs), with ReDoc at [`/redoc`](http://localhost:8000/redoc).

## Database TLS

Set `DATABASE_SSL=true` when MySQL requires an encrypted connection. `DATABASE_SSL_CA` can point to a PEM CA certificate that should be trusted for the MySQL server certificate. If it is unset, the system trust store is used. Certificate validation, including hostname validation, remains enabled.

The MySQL server must be configured with a certificate and private key signed by the trusted CA. The certificate must include the database host from `DATABASE_URL` in its Subject Alternative Names. Keep private keys out of source control. For a locally generated MySQL certificate, the project provides an installation script:

```bash
./scripts/install-mysql-tls.sh
```

The script requires administrator access to install the server certificate and restart the local MySQL service. Set `DATABASE_SSL=true` and `DATABASE_SSL_CA` in `.env` to the CA certificate path readable by the API process.

Tests that use MySQL can override these settings with `TEST_DATABASE_SSL` and `TEST_DATABASE_SSL_CA`. If omitted, the test TLS settings inherit the application settings.

## API

All protected routes accept a bearer token. Login also sets an HttpOnly access-token cookie.

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/auth/register` | Create a family and its first administrator account |
| `POST` | `/auth/login` | Authenticate and issue an access token |
| `GET` | `/auth/me` | Return the authenticated user |
| `POST` | `/auth/logout` | Revoke the current token and clear the cookie |
| `GET`, `POST` | `/categories` | List or create categories for the current family |
| `PATCH`, `DELETE` | `/categories/{category_id}` | Update or delete a family category |
| `GET`, `POST` | `/releases` | List or create financial transactions |
| `GET`, `PATCH`, `DELETE` | `/releases/{release_id}` | Read, update, or delete a transaction |
| `GET` | `/releases/summary?year=2026&month=12` | Return monthly totals and category breakdown |

Categories have type `income` or `expense`. Transaction listing supports `start_date`, `end_date`, `category_id`, and `user_id` filters, along with `limit` and `offset` pagination. Data access is scoped to the authenticated user's family.

### Example: register and authenticate

Register a family and its first user:

```bash
curl -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"family_name":"Silva","name":"Ana Silva","email":"ana@example.com","password":"change-this-password"}'
```

Login uses OAuth2 form fields (`username` is the account email):

```bash
curl -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode 'username=ana@example.com' \
  --data-urlencode 'password=change-this-password'
```

Use the returned `access_token` in protected requests:

```bash
curl http://localhost:8000/auth/me \
  -H 'Authorization: Bearer <access_token>'
```

## Configuration

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | SQLAlchemy async database URL; for MySQL use the `mysql+asyncmy` driver |
| `DATABASE_SSL` | Enables TLS for the application database connection (`true` or `false`) |
| `DATABASE_SSL_CA` | Optional PEM CA file used to verify the MySQL server certificate |
| `SECRET_KEY` | Secret used to sign JWTs; generate a unique value and keep it private |
| `ALGORITHM` | JWT signing algorithm; defaults to `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime in minutes; defaults to `30` |
| `ENVIRONMENT` | Adds the HSTS response header when set to `production`; this setting does not make the application production-ready |
| `CORS_ORIGINS` | Comma-separated list of allowed request origins |
| `TEST_DATABASE_URL` | Optional disposable database URL used by tests; defaults to in-memory SQLite |
| `TEST_DATABASE_SSL` | Optional TLS override for a MySQL test database |
| `TEST_DATABASE_SSL_CA` | Optional CA file override for a MySQL test database |

The full environment template is in [`.env.example`](.env.example). Never commit `.env` or private certificate keys.

## Migrations

Apply all pending migrations before starting the API:

```bash
poetry run alembic upgrade head
```

Check the database's current revision with:

```bash
poetry run alembic current
```

## Tests

Run the backend test suite:

```bash
poetry run pytest -q
```

By default, tests use an isolated in-memory SQLite database. If `TEST_DATABASE_URL` points to MySQL, the test fixture drops and recreates mapped tables; use only a disposable test database. Example for SQLite:

```bash
TEST_DATABASE_URL='sqlite+aiosqlite:///:memory:' poetry run pytest -q
```

Passing tests does not demonstrate that the service is safe or ready for production use.

## Continuous integration

The backend CI job runs `poetry check`, compiles the Python source, applies Alembic migrations, and runs the test suite against MySQL 8.0. GitHub Actions configuration is in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).
