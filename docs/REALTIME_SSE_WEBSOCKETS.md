# Real-Time Communications: WebSockets & Server-Sent Events (SSE)

This document describes the real-time protocols used in SportRider for live driver location ingestion and instant event notifications.

---

## 📡 Protocol Overview

| Protocol | Path | Role | Direction | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **WebSocket** | `/api/v1/ws/location` | Driver App | Client $\rightarrow$ Server | Stream rider GPS coordinates every 2 min / live |
| **SSE (EventSource)** | `/api/v1/sse/events` | Senders & Drivers | Server $\rightarrow$ Client | Real-time notifications (matches, payments, delivery) |

---

## 🛰️ 1. WebSocket Location Streaming (`/api/v1/ws/location`)

Active delivery drivers connect to this WebSocket endpoint to stream their GPS coordinates. The server continuously updates the Redis geospatial index (`GEOADD`) and triggers proximity matching against unassigned pending orders.

### WebSocket Connection URL
```text
ws://api.sportrider.app/api/v1/ws/location
```

### Driver Outgoing Location Payload (JSON)
The driver app sends coordinates every 2 minutes or upon significant movement:

```json
{
  "driver_id": 7,
  "latitude": 6.5244,
  "longitude": 3.3792
}
```

### Server Acknowledgment Response (JSON)
```json
{
  "status": "ack",
  "driver_id": 7,
  "latitude": 6.5244,
  "longitude": 3.3792
}
```

---

## 🔔 2. Server-Sent Events Stream (`/api/v1/sse/events`)

Both senders and drivers open a persistent HTTP SSE connection to receive live pushed events without polling overhead.

### SSE Connection URL Parameters

```text
GET /api/v1/sse/events?role=<role>&id=<user_id_or_driver_id>
```

#### Query Parameters
- `role`: Must be either `"user"` or `"driver"`.
- `id`: The User ID or Driver ID.

#### Example Request
```http
GET /api/v1/sse/events?role=user&id=1 HTTP/1.1
Host: api.sportrider.app
Accept: text/event-stream
Cache-Control: no-cache
Connection: keep-alive
```

---

## 📩 Event Types & Payload Schemas

### 1. `location_match` (Sent to Top 5 Nearest Drivers & User)
Triggered when an order origin matches nearby active drivers. The event is dispatched via SSE to at most the **top 5 nearest verified & online drivers** within radius.

```text
event: location_match
data: {"order_id": 42, "origin_address": "Ikeja, Lagos", "destination_address": "VI, Lagos", "price": 3500.0}
```

### 2. `goods_pending` (Sent to User)
Triggered when a user creates a delivery order and the goods enter pending status.

```text
event: goods_pending
data: {"order_id": 42, "status": "pending", "delivery_pin": "8492", "message": "Your order #42 is pending delivery."}
```

### 3. `order_accepted` (Sent to User)
Triggered when a driver accepts the order.

```text
event: order_accepted
data: {"order_id": 42, "driver_id": 7, "driver_name": "Samuel Rider", "status": "accepted"}
```

### 4. `payment_confirmed` (Sent to User & Driver)
Triggered upon successful OPay payment webhook receipt.

```text
event: payment_confirmed
data: {"order_id": 42, "amount": 3500.0, "status": "paid"}
```

### 5. `goods_delivered` / `order_delivered` (Sent to User)
Triggered when the driver completes delivery with Proof-of-Delivery PIN confirmation.

```text
event: goods_delivered
data: {"order_id": 42, "status": "delivered", "recipient_name": "John Receiver", "message": "Your goods for order #42 have been delivered successfully!"}
```

### 6. `payout_completed` (Sent to Driver)
Triggered after end-of-day bank settlement execution.

```text
event: payout_completed
data: {"driver_id": 7, "amount_settled": 3150.0, "bank_name": "OPay Digital Bank"}
```

---

## 🔄 Mobile Reconnection Guidelines (iOS / Android)

- **SSE Reconnection**: Set `EventSource` automatic reconnect retry backoff interval to 3 seconds.
- **WebSocket Heartbeat**: Send ping frame every 30 seconds to maintain NAT traversal and prevent TCP connection timeout.
