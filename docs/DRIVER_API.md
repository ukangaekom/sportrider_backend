# Driver / Rider API Documentation

This API module powers the **SportRider Driver App**. It manages rider identity verification (NIN/DL/Voter's Card), vehicle registration, payout bank account setup, online/offline availability toggles, real-time location pings with velocity anti-spoofing, order acceptance, Proof-of-Delivery PIN verification, and financial earnings tracking via TigerBeetle.

---

## 📌 Endpoints Summary

| Method | Path | Auth Required | Scope | Description |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/drivers/me` | Bearer Token | `driver` | Fetch driver profile & status |
| `POST` | `/api/v1/drivers/status` | Bearer Token | `driver` | Toggle driver online/offline availability |
| `POST` | `/api/v1/drivers/verify-details` | Bearer Token | `driver` | Submit identity document & vehicle details |
| `POST` | `/api/v1/drivers/bank-setup` | Bearer Token | `driver` | Configure settlement bank account |
| `POST` | `/api/v1/drivers/location-ping` | Bearer Token | `driver` | HTTP location ping (updates Redis index with velocity checks) |
| `POST` | `/api/v1/orders/accept` | Bearer Token | `driver` | Accept assigned delivery order |
| `POST` | `/api/v1/orders/confirm-delivery` | Bearer Token | `driver` | Confirm delivery using 4-digit recipient PIN |
| `GET` | `/api/v1/drivers/dashboard` | Bearer Token | `driver` | Driver earnings, pending payouts & active orders |

---

## 📝 Detailed API Reference

### 1. Toggle Online / Offline Availability

`POST /api/v1/drivers/status`

Riders must set `is_online: true` to receive nearby proximity order broadcasts. When `is_online: false`, the driver is automatically excluded from order matching.

#### Request Body
```json
{
  "is_online": true
}
```

#### Response `200 OK`
```json
{
  "id": 7,
  "first_name": "Samuel",
  "last_name": "Rider",
  "is_online": true,
  "is_on_delivery": false
}
```

---

### 2. Submit Identity Verification & Vehicle Registration

`POST /api/v1/drivers/verify-details`

#### Request Body
```json
{
  "identity_document": "NIN_12345678901",
  "vehicle_plate": "LAG-456-XY",
  "vehicle_type": "MotorCycle",
  "vehicle_color": "Black",
  "state_location": "Lagos"
}
```

#### Response `200 OK`
```json
{
  "id": 7,
  "first_name": "Samuel",
  "last_name": "Rider",
  "email": "samuel@sportrider.app",
  "phone_number": "+2348087654321",
  "is_verified": true,
  "identity_document": "NIN_12345678901",
  "vehicle_plate": "LAG-456-XY",
  "vehicle_type": "MotorCycle",
  "vehicle_color": "Black",
  "state_location": "Lagos"
}
```

---

### 3. Configure Payout Bank Account

`POST /api/v1/drivers/bank-setup`

*Note: `bank_account_name` must match the driver's registered `full_name`.*

#### Request Body
```json
{
  "bank_account_name": "Samuel Rider",
  "bank_name": "OPay Digital Bank",
  "bank_account_number": "8087654321"
}
```

#### Response `200 OK`
```json
{
  "id": 7,
  "bank_account_name": "Samuel Rider",
  "bank_name": "OPay Digital Bank",
  "bank_account_number": "8087654321"
}
```

---

### 4. Driver Location Ping (HTTP Fallback)

`POST /api/v1/drivers/location-ping`

Updates driver's real-time latitude and longitude in Redis geospatial index (`GEOADD`). Automatically validates GPS velocity to prevent location spoofing (>160 km/h position jumps are flagged and rejected).

#### Request Body
```json
{
  "latitude": 6.5244,
  "longitude": 3.3792
}
```

#### Response `200 OK`
```json
{
  "id": 7,
  "current_lat": 6.5244,
  "current_lon": 3.3792,
  "is_online": true
}
```

---

### 5. Accept Delivery Order

`POST /api/v1/orders/accept`

#### Request Body
```json
{
  "order_id": 42
}
```

#### Response `200 OK`
```json
{
  "id": 42,
  "driver_id": 7,
  "status": "accepted"
}
```

---

### 6. Confirm Delivery Completion (Proof-of-Delivery PIN Required)

`POST /api/v1/orders/confirm-delivery`

To prevent unilateral parcel theft, drivers must request the **4-digit PIN** from the parcel recipient upon handover and submit it with the confirmation request.

#### Request Body
```json
{
  "order_id": 42,
  "delivery_pin": "8492"
}
```

#### Response `200 OK`
```json
{
  "id": 42,
  "driver_id": 7,
  "status": "delivered",
  "delivery_pin": "8492"
}
```

#### Error Response `400 Bad Request` (Invalid PIN)
```json
{
  "detail": "Invalid Recipient Proof-of-Delivery PIN. Verification failed."
}
```

---

### 7. Fetch Driver Dashboard

`GET /api/v1/drivers/dashboard`

Retrieves real-time earnings breakdown from **TigerBeetle Financial Ledger**, operating state location, completed delivery counts, and active assigned orders.

#### Response `200 OK`
```json
{
  "driver_id": 7,
  "operating_state": "Lagos",
  "total_delivered_orders": 18,
  "financial_summary": {
    "driver_id": 7,
    "total_gross_paid_in": 180000.0,
    "fee_percentage": 10.0,
    "fees_deducted": 18000.0,
    "pending": 9000.0,
    "total_earned": 153000.0
  },
  "assigned_orders": []
}
```
