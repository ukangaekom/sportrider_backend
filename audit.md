# SportRider System Audit, Operational Gaps & Security Roadmap (`audit.md`)

## Executive Summary

This document presents an in-depth operational and security audit of the **SportRider Delivery Platform Backend** based on `build.md`, industry best practices in high-throughput logistics, double-entry financial accounting, and modern threat modeling. 

While the core architecture provides a solid high-performance foundation (FastAPI, Redis geospatial matching, TigerBeetle dual-cluster ledger, SSE streaming, OPay integration, and 40,000+ RPS capability), several **critical operational business features** and **security enhancements** must be implemented for full commercial launch.

---

## 🏛️ Part 1: Essential Missing Business Logic & Operational Features

```
+-----------------------------------------------------------------------------------+
|                        CRITICAL MISSING OPERATIONAL FEATURES                      |
+-----------------------------------------------------------------------------------+
| 1. Recipient Proof-of-Delivery (PoD) OTP / Verification PIN                       |
| 2. Order Cancellation & TigerBeetle Automated Refund Workflow                    |
| 3. Dynamic Distance & Vehicle-Based Pricing Engine with Surge Multipliers         |
| 4. Driver Availability Toggle (Online / Offline / On-Delivery State Management)    |
| 5. GPS Location Spoofing & Velocity Validation Engine                             |
| 6. Dispute Resolution Escrow & Payout Hold Mechanism                              |
| 7. Driver Rating, Feedback & Proximity Priority Scoring System                    |
| 8. TigerBeetle vs. PostgreSQL Automated End-of-Day Ledger Reconciliation           |
+-----------------------------------------------------------------------------------+
```

---

### 1. Recipient Proof-of-Delivery (PoD) Verification PIN

#### The Operational Risk
Currently, a driver can single-handedly trigger `/api/v1/orders/confirm-delivery`. In a live logistics system, dishonest riders could mark an order as "delivered" without delivering the parcel, leading to theft and platform liability.

#### Required Business Logic
- Upon payment confirmation, the backend generates a secure 4-digit **Recipient Verification PIN** sent via SMS/SSE to the order recipient.
- The driver MUST input this 4-digit PIN upon arrival at the delivery destination.
- The order status transitions to `delivered` **only** when the recipient PIN matches.

```
[Sender Pays] ---> Backend generates PIN (e.g. 8492) ---> Recipient receives PIN via SMS
                                                                   |
[Driver Arrives] ---> Asks Recipient for PIN ---> Submits 8492 ---> Order Delivered ✅
```

---

### 2. Order Cancellation & Automated Refund Workflow

#### The Operational Risk
Users may need to cancel orders prior to driver pick-up, or drivers may suffer vehicle breakdowns. Without a structured cancellation state machine, funds deposited into TigerBeetle `paid_in` accounts remain trapped.

#### Required Business Logic
- **Pre-Acceptance Cancellation**: 100% immediate refund to user if cancelled before a driver accepts.
- **Post-Acceptance Sender Cancellation**: Deduct a minor cancellation penalty (e.g., ₦500) credited to the driver for time/fuel, refund remainder.
- **Driver-Initiated Cancellation**: Order re-enters the Redis GEOSEARCH matching pool for nearby riders; if no rider accepts within 15 minutes, order auto-cancels with full refund.
- **TigerBeetle Refund Transfer**: Reverse transaction in Cluster 1001 (`paid_in`) debiting driver platform balance and crediting user refund holding account.

---

### 3. Dynamic Pricing & Surge Multiplier Engine

#### The Operational Risk
Currently, prices are fixed or manually input. Real-world delivery pricing varies by route distance, traffic density, vehicle classification (Motorcycle vs. Tricycle vs. Car), package weight, and peak-hour demand surge.

#### Required Business Logic
- **Base Fee**: Standard base rate (e.g., ₦800 base).
- **Per-Kilometer Rate**: Haversine distance multiplied by vehicle multiplier ($\text{Motorcycle} = 1.0\times, \text{Car} = 1.8\times$).
- **Surge Factor**: Dynamic multiplier ($1.0\times - 2.5\times$) based on unfulfilled orders vs active online drivers in a 5km Redis geohash cell.

$$\text{Final Price} = \text{Base Fee} + (\text{Distance (km)} \times \text{Per KM Rate} \times \text{Vehicle Multiplier}) \times \text{Surge Factor}$$

---

### 4. Driver Availability & State Machine (`is_online`, `on_job`)

#### The Operational Risk
Drivers who are off-duty, resting, or currently delivering another parcel will still receive location match broadcasts if their coordinates exist in Redis.

#### Required Business Logic
Add explicit driver operational states:
- `OFFLINE`: Location ignored, excluded from Redis `driver_locations`.
- `ONLINE_IDLE`: Available for nearest proximity matching.
- `ON_DELIVERY`: Currently fulfilling an accepted order; excluded from new matches until delivery PIN confirmed.

---

### 5. Driver GPS Location Spoofing & Velocity Validation

#### The Operational Risk
Malicious drivers using GPS spoofing apps can teleport coordinates to match high-value orders across the city, ruining customer wait times.

#### Required Business Logic
- Compute velocity between consecutive location pings:
  $$\text{Velocity (km/h)} = \frac{\text{Distance}(\text{Ping}_{n}, \text{Ping}_{n-1})}{\text{Time Difference}}$$
- If calculated speed exceeds $160\text{ km/h}$ for motorcycles/cars, reject coordinate update, log security event, and flag driver for manual audit.

---

### 6. Dispute Resolution Escrow & Payout Hold

#### The Operational Risk
If a sender files a claim for damaged or missing items, the daily payout engine would still disburse funds at midnight unless an escrow hold mechanism exists.

#### Required Business Logic
- Support an `under_dispute` flag on orders.
- When an order is flagged `under_dispute`, the corresponding earnings in TigerBeetle `paid_in` cluster are locked from the daily settlement disbursement until resolved by support admins.

---

### 7. Driver Rating & Proximity Priority Scoring

#### Required Business Logic
- Post-delivery 1-5 star rating and feedback submitted by users.
- Matching algorithm upgrades from pure distance to a **Weighted Proximity Score**:
  $$\text{Score} = \frac{\text{Driver Rating}}{\text{Distance (km)} + 0.1}$$
- Higher scored riders get priority notifications on nearby orders.

---

### 8. Automated End-of-Day TigerBeetle Ledger Reconciliation Job

#### Required Business Logic
A midnight automated audit process that cross-checks:
1. Sum of PostgreSQL `orders.price` (minus fee) for delivered orders today.
2. Sum of TigerBeetle Cluster 1001 (`paid_in`) debits/credits.
3. Sum of TigerBeetle Cluster 1002 (`paid_out`) disbursements.
4. Generates an automated reconciliation report. If discrepancy $> 0$, halts automated bank payouts and alerts engineering.

---

## 🔒 Part 2: Security Audit & Threat Mitigation Roadmap

### 1. Webhook Signature Verification & Idempotency Protection
- **Threat**: Attackers forging OPay callback HTTP POST requests to fake order payments.
- **Mitigation**:
  - Implement HMAC-SHA256 signature check matching secret keys configured in `.env`.
  - Enforce database row locks (`SELECT ... FOR UPDATE`) on order payment state to prevent duplicate concurrent webhook executions.

### 2. Distributed Rate Limiting (Redis Token Bucket)
- **Threat**: Brute-force attacks on `/api/v1/auth/user/login`, SMS OTP flooding, and Denial of Service (DoS).
- **Mitigation**:
  - Enforce rate limit headers (`X-RateLimit-Limit`, `X-RateLimit-Remaining`).
  - Auth endpoints: Max **5 requests per minute** per IP/phone number.
  - General API endpoints: Max **1000 requests per minute** per user ID.

### 3. Sensitive PII Data Masking & Encryption at Rest
- **Threat**: Exposure of National Identification Numbers (NIN), Driver's License IDs, and Bank Account numbers in application logs or database dumps (NDPR/GDPR compliance).
- **Mitigation**:
  - Encrypt identity documents at rest in PostgreSQL using AES-256 (`cryptography` library).
  - Mask sensitive fields in logging formatters (`NIN_1234****`).

### 4. Input Sanitization & SQL Injection Defense
- **Verification**: All database queries strictly utilize SQLAlchemy ORM parameterized queries (`select()`, `filter()`).
- **Enhancement**: Add HTML/XSS sanitization on user input fields (`origin_address`, `destination_address`, `recipient_name`) using `nh3` sanitization prior to storing in DB.

---

## 🚀 Recommended Implementation Priority Matrix

| Phase | Feature | Module | Effort | Impact |
| :--- | :--- | :--- | :--- | :--- |
| **P0 (Immediate)** | Recipient Delivery Verification PIN (PoD) | `order_service.py` | Medium | **CRITICAL** (Prevents Theft) |
| **P0 (Immediate)** | Webhook Signature & Idempotency Locks | `payment_service.py` | Low | **CRITICAL** (Prevents Fraud) |
| **P1 (High)** | Driver Online/Offline Availability Toggle | `location_service.py` | Low | High |
| **P1 (High)** | Order Cancellation & TigerBeetle Refund Logic | `settlement_service.py` | Medium | High |
| **P2 (Medium)** | GPS Velocity & Spoofing Detection Engine | `redis.py` | Medium | Medium |
| **P2 (Medium)** | Dynamic Distance Pricing & Surge Multipliers | `order_service.py` | Medium | Medium |
| **P3 (Planned)** | Automated TigerBeetle End-of-Day Reconciliation Job | `ledger_service.py` | High | High |
