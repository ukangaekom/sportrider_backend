# Authentication & Security API Documentation

This document covers user registration, driver registration, phone OTP verification (via Google OTP API), Redis TTL OTP storage, resend OTP functionality, Argon2id password hashing, and role-scoped JWT token authentication.

---

## 🔑 Authentication Overview

SportRider utilizes **Argon2id** for password hashing and **JWT tokens** with role-based access control (RBAC).

There are two separate roles:
- **`user`**: Senders/Customers requesting deliveries.
- **`driver`**: Delivery riders providing fulfillment.

---

## 📌 Endpoints Summary

| Method | Path | Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/user/register` | Public | Register a new customer user |
| `POST` | `/api/v1/auth/user/verify-otp` | Public | Verify customer phone number via OTP |
| `POST` | `/api/v1/auth/user/resend-otp` | Public | Resend new 6-digit OTP code to user |
| `POST` | `/api/v1/auth/user/login` | Public | Authenticate customer & receive JWT |
| `POST` | `/api/v1/auth/driver/register` | Public | Register a new delivery rider |
| `POST` | `/api/v1/auth/driver/verify-otp` | Public | Verify driver phone number via OTP |
| `POST` | `/api/v1/auth/driver/resend-otp` | Public | Resend new 6-digit OTP code to rider |
| `POST` | `/api/v1/auth/driver/login` | Public | Authenticate driver & receive JWT |

---

## 📝 Detailed API Reference

### 1. Register User

`POST /api/v1/auth/user/register`

#### Request Body
```json
{
  "first_name": "Ekom",
  "last_name": "Abasi",
  "email": "ekom@sportrider.app",
  "phone_number": "+2348012345678",
  "password": "SecurePassword123!"
}
```

#### Response `201 Created`
```json
{
  "id": 1,
  "first_name": "Ekom",
  "last_name": "Abasi",
  "email": "ekom@sportrider.app",
  "phone_number": "+2348012345678",
  "is_verified": false,
  "created_at": "2026-08-03T12:00:00Z"
}
```

---

### 2. Verify User OTP

`POST /api/v1/auth/user/verify-otp`

#### Request Body
```json
{
  "phone_number": "+2348012345678",
  "otp_code": "849204"
}
```

#### Response `200 OK`
```json
{
  "id": 1,
  "first_name": "Ekom",
  "last_name": "Abasi",
  "email": "ekom@sportrider.app",
  "phone_number": "+2348012345678",
  "is_verified": true,
  "created_at": "2026-08-03T12:00:00Z"
}
```

---

### 3. Resend User OTP

`POST /api/v1/auth/user/resend-otp`

#### Request Body
```json
{
  "phone_number": "+2348012345678"
}
```

#### Response `200 OK`
```json
{
  "status": "success",
  "message": "New OTP dispatched successfully."
}
```

---

### 4. User Login

`POST /api/v1/auth/user/login`

#### Request Body
```json
{
  "email": "ekom@sportrider.app",
  "password": "SecurePassword123!"
}
```

#### Response `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user_id": 1,
  "role": "user"
}
```

---

### 5. Register Driver

`POST /api/v1/auth/driver/register`

#### Request Body
```json
{
  "first_name": "Samuel",
  "last_name": "Rider",
  "email": "samuel@sportrider.app",
  "phone_number": "+2348087654321",
  "password": "RiderPassword123!"
}
```

#### Response `201 Created`
```json
{
  "id": 1,
  "first_name": "Samuel",
  "last_name": "Rider",
  "email": "samuel@sportrider.app",
  "phone_number": "+2348087654321",
  "is_verified": false,
  "created_at": "2026-08-03T12:00:00Z"
}
```

---

### 6. Verify Driver OTP

`POST /api/v1/auth/driver/verify-otp`

#### Request Body
```json
{
  "phone_number": "+2348087654321",
  "otp_code": "492015"
}
```

---

### 7. Resend Driver OTP

`POST /api/v1/auth/driver/resend-otp`

#### Request Body
```json
{
  "phone_number": "+2348087654321"
}
```

#### Response `200 OK`
```json
{
  "status": "success",
  "message": "New OTP dispatched successfully."
}
```

---

### 8. Driver Login

`POST /api/v1/auth/driver/login`

#### Request Body
```json
{
  "email": "samuel@sportrider.app",
  "password": "RiderPassword123!"
}
```

#### Response `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user_id": 1,
  "role": "driver"
}
```
