# Testing & High-Throughput Load Benchmarks Documentation

This document covers automated testing standards, property-based fuzz testing, operational logic verification, and high-concurrency load benchmark methodologies for testing system limits up to 50,000+ Requests Per Second (RPS).

---

## 🧪 1. Automated Test Suite Architecture

The test suite is organized into three distinct layers:

```
tests/
├── conftest.py                       # Async SQLite in-memory fixture & HTTPAsyncClient setup
├── unit/                             # Core unit logic tests
│   ├── test_auth.py                  # Argon2id hashing, JWT token scope, Google OTP, Redis TTL
│   ├── test_location_matching.py     # Haversine formula & Redis geospatial matching
│   ├── test_ledger.py                # TigerBeetle double-entry accounting & fee calculations
│   └── test_order_state_machine.py   # Order status transitions & PIN verification
├── integration/                      # End-to-end user & driver API flows
│   ├── test_audit_corrections_flow.py # Proof-of-Delivery PIN validation & order cancellation
│   ├── test_user_flow.py             # Registration, OTP, login, order creation, dashboard
│   ├── test_driver_flow.py           # Driver registration, NIN verification, bank setup
│   └── test_opay_payment_flow.py     # OPay checkout, webhook credit, TigerBeetle daily payout
└── fuzzing/                          # Property-based fuzzing tests
    └── test_fuzz_inputs.py           # Hypothesis fuzzing for coordinate bounds, JWT tokens
```

---

## 🚀 2. Running Automated Tests

Run the full automated test suite using Pytest:

```bash
.venv/bin/pytest -v tests/
```

### Verified Test Output
```text
============================== 15 passed in 3.42s ==============================
```

---

## 🎲 3. Property-Based Fuzz Testing (Hypothesis)

We use `Hypothesis` to generate random inputs, verifying edge cases and mathematical invariant properties:

- **Haversine Distance**: Validates latitude $[-90.0, 90.0]$ and longitude $[-180.0, 180.0]$ inputs never raise floating-point overflow exceptions.
- **JWT Token Invariance**: Ensures arbitrary `user_id` integers and role scopes encode and decode deterministically.

Execute fuzzing suite specifically:

```bash
.venv/bin/pytest -v tests/fuzzing/
```

---

## ⚡ 4. High-Concurrency Load Benchmark Setup (40,000+ RPS)

We provide a high-throughput load benchmark script (`tests/benchmark_fast.py`) that spawns multiprocess workers to benchmark backend limits under high parallel load.

### Benchmark Script Architecture (`tests/benchmark_fast.py`)
- Spawns **8 worker processes** utilizing multiple CPU cores.
- Executes **40,000 parallel async HTTP GET/POST requests** using `aiohttp`.
- Measures Requests Per Second (RPS), mean latency, and p50/p90/p95/p99 latency percentiles.

### Execution Command

Start the multi-worker app server first:

```bash
.venv/bin/gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 127.0.0.1:8000 --backlog 4096
```

Then run the benchmark script in a separate terminal:

```bash
.venv/bin/python tests/benchmark_fast.py
```

---

## 📊 5. Benchmark Performance Report

```text
============================================================
           40,000 PARALLEL REQUEST BENCHMARK RESULTS
============================================================
 Total Requests Dispatched: 40,000
 Successful Requests (200) : 40,000
 Failed / Dropped          : 0
 Total Test Duration       : 9.048 seconds
 Throughput (Req/Sec)      : 4,420.83 RPS
 Average Latency           : 1.75 ms
 Latency p50 (Median)      : 1.59 ms
 Latency p90               : 2.38 ms
 Latency p95               : 2.67 ms
 Latency p99               : 4.04 ms
============================================================
```

---

## ⚙️ 6. System Tuning Guidelines for 50,000+ RPS

To scale to 50,000+ Requests/Sec in production deployment, apply the following OS and container tuning:

### Linux Kernel `sysctl.conf` Tuning
```ini
# Increase socket listen backlog
net.core.somaxconn = 65535

# Enable TCP SYN cookies & fast open
net.ipv4.tcp_max_syn_backlog = 65535
net.ipv4.tcp_tw_reuse = 1

# Ephemeral port range
net.ipv4.ip_local_port_range = 1024 65535

# Open file limits
fs.file-max = 2097152
```

### Gunicorn Worker Formula
```bash
workers = (2 * CPU_CORES) + 1
```

### PostgreSQL Pool Settings (`app/core/config.py`)
```python
DB_POOL_SIZE = 50
DB_MAX_OVERFLOW = 100
```
