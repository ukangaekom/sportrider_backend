# Payments, TigerBeetle Ledger & Settlement Documentation

This document explains the payment integration architecture using **OPay Payment Gateway**, the double-entry accounting system backed by **TigerBeetle Financial Ledger**, and the automated end-of-day **Daily Payout Settlement engine**.

---

## 💳 OPay Payment Flow Diagram

```
[Sender / App] --------> 1. POST /api/v1/payments/initiate --------> [SportRider API]
      |                                                                    |
      |<------- 2. Returns OPay Checkout URL & Payment Ref <---------------+
      |
      |-------- 3. User Completes Payment on OPay Web/SDK ----------------> [OPay Gateway]
                                                                                |
                                                                                v
[Driver / App] <------- 5. SSE Notification Broadcast <--- 4. Webhook Callback --+
```

---

## 📌 Payment & Settlement Endpoints

| Method | Path | Auth Required | Scope | Description |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/payments/initiate` | Bearer Token | `user` | Initiate OPay payment session |
| `POST` | `/api/v1/payments/webhook` | None (Signature verified) | Public | OPay gateway payment callback handler |
| `POST` | `/api/v1/settlement/daily-payout` | Admin / Cron Service | System | Execute end-of-day driver bank payouts |

---

## 📝 API Endpoint Specifications

### 1. Initiate OPay Payment

`POST /api/v1/payments/initiate`

Generates an OPay checkout session URL and payment reference.

#### Request Body
```json
{
  "order_id": 42
}
```

#### Response `200 OK`
```json
{
  "order_id": 42,
  "payment_reference": "SP-PAY-42-1722686400",
  "amount": 3500.0,
  "checkout_url": "https://cashier.opayweb.com/pay/SP-PAY-42-1722686400"
}
```

---

### 2. OPay Payment Webhook Handler

`POST /api/v1/payments/webhook`

Callback endpoint hit by OPay servers when a transaction completes. Validates request signatures and credits the driver's TigerBeetle `paid_in` ledger account.

#### Request Body
```json
{
  "reference": "SP-PAY-42-1722686400",
  "order_id": 42,
  "driver_id": 7,
  "amount": 3500.0,
  "status": "SUCCESS",
  "signature": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
}
```

#### Response `200 OK`
```json
{
  "status": "success",
  "message": "Payment verified and credited to TigerBeetle ledger.",
  "order_id": 42,
  "amount_credited": 3500.0
}
```

---

## 🐯 TigerBeetle Financial Ledger Architecture

SportRider implements a strict **double-entry ledger abstraction** to prevent financial drift, double-payouts, or illegal account balances.

### Ledger Clusters

```
+-----------------------------------------------------------------------+
|                       TIGERBEETLE LEDGER                              |
|                                                                       |
|   +---------------------------------------------------------------+   |
|   | Cluster 1001: PAID_IN (Incoming Order Payments)               |   |
|   |   Debit: Platform Holding Account (Account ID 999999)         |   |
|   |   Credit: Driver Platform Balance (Account ID <driver_id>)   |   |
|   +---------------------------------------------------------------+   |
|                                                                       |
|   +---------------------------------------------------------------+   |
|   | Cluster 1002: PAID_OUT (End-of-Day Payout Transfers)          |   |
|   |   Debit: Driver Platform Balance (Account ID <driver_id>)    |   |
|   |   Credit: Driver Bank Account Settlement (Account ID <id>)    |   |
|   +---------------------------------------------------------------+   |
+-----------------------------------------------------------------------+
```

### Fee Deduction Standard
- **Platform Fee Percentage**: Configurable per driver (default: **10%**).
- **Calculation Formula**:
  $$\text{Fees Deducted} = \text{Gross Paid In} \times \left(\frac{\text{Fee \%}}{100}\right)$$
  $$\text{Net Pending Balance} = (\text{Gross Paid In} - \text{Total Settled}) - \text{Fees Deducted}$$

---

## 🏦 End-of-Day Daily Payout Engine

`POST /api/v1/settlement/daily-payout`

Triggered automatically at midnight (via cron or cloud scheduler):
1. Queries all verified drivers with pending non-zero balance in TigerBeetle `paid_in` cluster.
2. Deducts platform fee percentage.
3. Posts net payout debit transfer to TigerBeetle `paid_out` cluster.
4. Triggers bank payout API transfer to driver's bank account.
5. Dispatches real-time SSE notification (`payout_completed`).

#### Response `200 OK`
```json
[
  {
    "driver_id": 7,
    "gross_paid_in": 3500.0,
    "fee_deducted": 350.0,
    "amount_paid_out": 3150.0,
    "bank_name": "OPay Digital Bank",
    "account_number": "8087654321",
    "status": "SETTLED"
  }
]
```
