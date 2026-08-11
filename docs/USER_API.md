# User / Customer API Documentation

This API module provides endpoints for customers (senders) to manage their profiles, create delivery orders, view generated Recipient Proof-of-Delivery PINs, track active orders in real-time, cancel orders, and view dashboard analytics.

---

## 📌 Endpoints Summary

| Method | Path | Auth Required | Scope | Description |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/users/me` | Bearer Token | `user` | Fetch active user profile |
| `POST` | `/api/v1/orders` | Bearer Token | `user` | Create new delivery order (generates PoD PIN & dynamic price) |
| `POST` | `/api/v1/orders/cancel` | Bearer Token | `user` | Cancel active delivery order |
| `GET` | `/api/v1/orders/{id}` | Bearer Token | `user` / `driver` | Fetch order details by ID |
| `GET` | `/api/v1/users/dashboard` | Bearer Token | `user` | Fetch user dashboard analytics & order history |

---

## 📝 Detailed API Reference

### 1. Get Current User Profile

`GET /api/v1/users/me`

#### Request Headers
```http
Authorization: Bearer <user_access_token>
```

#### Response `200 OK`
```json
{
  "id": 1,
  "first_name": "Ekom",
  "last_name": "Abasi",
  "email": "ekom@sportrider.app",
  "phone_number": "+2348011112222",
  "is_verified": true,
  "created_at": "2026-08-03T12:00:00Z"
}
```

---

### 2. Create Delivery Order

`POST /api/v1/orders`

Generates a **4-digit Recipient Proof-of-Delivery PIN**, automatically calculates price based on distance if omitted, and triggers Redis GEOSEARCH rider matching engine.

#### Request Headers
```http
Authorization: Bearer <user_access_token>
```

#### Request Body
```json
{
  "origin_address": "Computer Village, Ikeja, Lagos",
  "origin_lat": 6.5965,
  "origin_lon": 3.3421,
  "destination_address": "Victoria Island, Lagos",
  "destination_lat": 6.4281,
  "destination_lon": 3.4219,
  "recipient_name": "John Receiver",
  "recipient_phone": "+2348099887766",
  "price": 3500.0
}
```

#### Response `201 Created`
```json
{
  "id": 42,
  "user_id": 1,
  "driver_id": 7,
  "origin_address": "Computer Village, Ikeja, Lagos",
  "origin_lat": 6.5965,
  "origin_lon": 3.3421,
  "destination_address": "Victoria Island, Lagos",
  "destination_lat": 6.4281,
  "destination_lon": 3.4219,
  "recipient_name": "John Receiver",
  "recipient_phone": "+2348099887766",
  "delivery_pin": "8492",
  "status": "matched",
  "price": 3500.0,
  "fee_amount": 350.0,
  "created_at": "2026-08-03T12:10:00Z",
  "updated_at": "2026-08-03T12:10:05Z"
}
```

---

### 3. Cancel Delivery Order

`POST /api/v1/orders/cancel`

Cancels an active order before delivery fulfillment. If driver was already assigned, releases driver availability.

#### Request Body
```json
{
  "order_id": 42,
  "reason": "Recipient requested delivery time change"
}
```

#### Response `200 OK`
```json
{
  "id": 42,
  "user_id": 1,
  "status": "cancelled",
  "price": 3500.0
}
```

---

### 4. Get Order Details

`GET /api/v1/orders/{order_id}`

#### Response `200 OK`
```json
{
  "id": 42,
  "user_id": 1,
  "driver_id": 7,
  "origin_address": "Computer Village, Ikeja, Lagos",
  "origin_lat": 6.5965,
  "origin_lon": 3.3421,
  "destination_address": "Victoria Island, Lagos",
  "destination_lat": 6.4281,
  "destination_lon": 3.4219,
  "recipient_name": "John Receiver",
  "recipient_phone": "+2348099887766",
  "delivery_pin": "8492",
  "status": "in_transit",
  "price": 3500.0,
  "fee_amount": 350.0,
  "created_at": "2026-08-03T12:10:00Z",
  "updated_at": "2026-08-03T12:15:00Z"
}
```

---

### 5. Fetch User Dashboard

`GET /api/v1/users/dashboard`

Provides user stats, total money spent on deliveries, pending active orders, and completed order history.

#### Response `200 OK`
```json
{
  "user_id": 1,
  "total_orders_placed": 12,
  "total_paid": 42000.0,
  "pending_orders": [
    {
      "id": 42,
      "status": "in_transit",
      "origin_address": "Computer Village, Ikeja, Lagos",
      "destination_address": "Victoria Island, Lagos",
      "price": 3500.0
    }
  ],
  "completed_orders": [
    {
      "id": 41,
      "status": "delivered",
      "origin_address": "Yaba, Lagos",
      "destination_address": "Lekki Phase 1, Lagos",
      "price": 2500.0
    }
  ]
}
```
