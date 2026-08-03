# SportRider Backend

High-performance delivery backend for the SportRider item delivery platform. Built with **FastAPI**, **async SQLAlchemy**, **Redis**, and **TigerBeetle** for financial ledger consistency.

## Overview

SportRider Backend supports:
- Customer registration, OTP verification, and JWT authentication
- Rider registration, identity verification, vehicle setup, and bank settlement
- Delivery order creation, driver matching, acceptance, and proof-of-delivery
- OPay payment initiation, webhook processing and TigerBeetle ledger recording
- Real-time driver location ingestion via WebSocket and event notifications via SSE
- Dashboard endpoints for users and drivers

## Key Features

- FastAPI async web framework
- PostgreSQL / SQLite async database support via SQLAlchemy
- Redis for realtime state, OTP storage, and geospatial matching
- Argon2id password hashing and JWT-based role-scoped auth
- TigerBeetle-backed financial ledger for paid-in / paid-out settlement
- OPay business payment integration
- SSE and WebSocket support for live notifications and driver location streams
- Built-in healthcheck at `/health`

## Tech Stack

- Python 3.10+
- FastAPI
- SQLAlchemy AsyncIO
- asyncpg / aiosqlite
- Redis
- TigerBeetle
- OPay payment gateway
- Pydantic / pydantic-settings
- Uvicorn

## Requirements

- Python >= 3.10
- Redis
- PostgreSQL (recommended for production)
- TigerBeetle cluster for ledger accounting
- Optional: OPay credentials for real payment integration

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Copy or create a `.env` file at the repository root with values for the following settings:

```env
ENVIRONMENT=development
DEBUG=True
DATABASE_URL=sqlite+aiosqlite:///./sportrider.db
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=replace_this_with_a_secure_random_value
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080
TIGERBEETLE_ADDRESSES=127.0.0.1:3001
TIGERBEETLE_PAID_IN_CLUSTER_ID=1001
TIGERBEETLE_PAID_OUT_CLUSTER_ID=1002
CENTRAL_BUSINESS_OPAY_ACCOUNT=STRIDESPOT_OPAY_88880000
OPAY_MERCHANT_ID=...
OPAY_API_KEY=...
OPAY_WEBHOOK_SECRET=...
OPAY_BASE_URL=https://cashierapi.opayweb.com/api/v3
GOOGLE_OTP_API_KEY=...
CORS_ORIGINS=["*"]
```

> The default config uses SQLite locally for portability. For production, use PostgreSQL and a managed Redis instance.

## Run Locally

Start the application using Uvicorn:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at:

- `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/api/v1/openapi.json`

## API Structure

The application exposes a versioned API under `/api/v1` and includes:

- `/api/v1/auth` — authentication, registration, OTP flows
- `/api/v1/users` — customer profile, dashboard, order creation
- `/api/v1/drivers` — driver profile, verification, status, payouts
- `/api/v1/orders` — order lifecycle, acceptance, delivery confirmation
- `/api/v1/payments` — payment initiation and webhook handling
- `/api/v1/settlement` — payout settlement operations
- `/api/v1/sse` — server-sent events notifications
- `/api/v1/ws` — WebSocket location ingestion

## Documentation

Detailed API usage is documented in the `docs/` folder:

- `docs/AUTH_API.md` — auth, OTP, role-based JWT
- `docs/USER_API.md` — customer order flows and dashboard endpoints
- `docs/DRIVER_API.md` — rider verification, location pings, delivery flows
- `docs/PAYMENTS_LEDGER_SETTLEMENT.md` — OPay integration and TigerBeetle ledger flows
- `docs/REALTIME_SSE_WEBSOCKETS.md` — SSE and WebSocket real-time behavior
- `docs/TESTING_AND_BENCHMARKS.md` — testing and performance benchmark coverage

## Testing

Run the test suite with pytest:

```bash
pytest
```

The repository includes:

- Unit tests
- Integration tests
- Fuzzing coverage
- Benchmark scripts

## Project Structure

- `app/` — application package
  - `api/` — FastAPI route modules and router definitions
  - `core/` — configuration, database, Redis, security, TigerBeetle utils
  - `models/` — database models and schemas
  - `schemas/` — request/response models
  - `services/` — business logic and domain services
- `docs/` — API and architecture documentation
- `tests/` — automated tests and benchmarks

## Healthcheck

A lightweight health endpoint is available at:

```http
GET /health
```

Example response:

```json
{ "status": "ok", "app": "SportRider Backend", "version": "1.0.0" }
```

## Notes

- The backend is designed for secure, high-throughput delivery operations.
- Real-time matching is powered by Redis geospatial operations and driver location streams.
- TigerBeetle is used for financial ledger consistency across paid-in and payout flows.
- All inputs are validated with Pydantic to help prevent injection and invalid data.

## Contribution

Contributions are welcome via pull requests. Please keep changes focused on security, performance, and clear API behavior.
