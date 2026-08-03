# SportRider Engineering Documentation

Welcome to the internal engineering documentation for the **SportRider Delivery App Backend**.

This documentation suite is structured specifically for frontend engineers (Mobile / Web) and backend engineers integrating with the SportRider ecosystem.

---

## 📚 Table of Contents

1. [System Architecture & Overview](#-system-architecture--overview)
2. [Documentation Modules](#-documentation-modules)
3. [Environment & Base URLs](#-environment--base-urls)
4. [Authentication & Security Flow](#-authentication--security-flow)
5. [Error Handling Standard](#-error-handling-standard)

---

## 🏛️ System Architecture & Overview

The SportRider backend is an asynchronous, high-throughput backend built using **FastAPI**, **AsyncSQLAlchemy**, **Redis**, and **TigerBeetle Financial Ledger**.

```
                           +----------------------------+
                           |  Frontend Apps (iOS/Android|
                           |   Senders & Driver Apps)   |
                           +--------------+-------------+
                                          |
                     HTTP / SSE           |           WebSocket
                 (REST API / Events)      |     (Rider Location Stream)
                                          v
                           +----------------------------+
                           |       FastAPI Engine       |
                           |  (Gunicorn + UvicornWorker)|
                           +--------------+-------------+
                                          |
         +--------------------------------+--------------------------------+
         |                                |                                |
         v                                v                                v
+------------------+            +-------------------+            +-------------------+
|  PostgreSQL DB   |            |   Redis Geo-Index |            |  TigerBeetle Dual |
| (Users, Drivers, |            | (Sub-ms Proximity |            |  Cluster Ledger   |
|  Orders, Notifs) |            |  Matching Engine) |            |  (paid_in/paid_out|
+------------------+            +-------------------+            +-------------------+
```

---

## 📖 Documentation Modules

| Document | Description | Target Audience |
| :--- | :--- | :--- |
| **[Auth & Security API](AUTH_API.md)** | User & Driver Registration, Google OTP, Scoped JWT Auth, Headers | Frontend / Mobile Devs |
| **[User API](USER_API.md)** | Sender/Customer endpoints, Order creation, Dashboard & History | Frontend / Mobile Devs |
| **[Driver API](DRIVER_API.md)** | Rider verification, Bank account setup, Location pings, Rider dashboard | Mobile Devs (Driver App) |
| **[Payments & Ledger](PAYMENTS_LEDGER_SETTLEMENT.md)** | OPay Checkout, Webhook callbacks, TigerBeetle double-entry accounting & Daily Payouts | Backend & Integration Devs |
| **[Real-time SSE & WebSockets](REALTIME_SSE_WEBSOCKETS.md)** | Live rider WebSocket streaming & Server-Sent Events (SSE) notification streams | Frontend / Mobile Devs |
| **[Testing & Load Benchmarks](TESTING_AND_BENCHMARKS.md)** | Automated test suite, Hypothesis fuzzing & 40,000+ RPS load testing setup | QA & DevOps Engineers |

---

## 🌐 Environment & Base URLs

- **Local Development**: `http://localhost:8000/api/v1`
- **Staging / QA**: `https://staging-api.sportrider.app/api/v1`
- **Production**: `https://api.sportrider.app/api/v1`

---

## 🔐 Authentication & Security Flow

All authenticated API requests require an `Authorization` HTTP header with a Bearer JWT Token:

```http
Authorization: Bearer <access_token>
```

Tokens are scoped by role:
- **`user` Scope**: Access to `/users/*`, `/orders` (creation).
- **`driver` Scope**: Access to `/drivers/*`, `/orders/accept`, `/orders/confirm-delivery`.

---

## ⚠️ Error Handling Standard

All error responses from the API conform to the following standard JSON format:

```json
{
  "detail": "Descriptive error message explaining the validation or business logic issue."
}
```

Common HTTP Status Codes:
- `400 Bad Request`: Input validation failed or invalid business state.
- `401 Unauthorized`: Missing, expired, or invalid JWT token.
- `403 Forbidden`: Token does not possess the required role scope (`user` vs `driver`).
- `404 Not Found`: Requested entity (user, order, driver) does not exist.
- `422 Unprocessable Entity`: Pydantic input payload schema mismatch.
- `500 Internal Server Error`: Server exception.
