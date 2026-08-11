import pytest


@pytest.mark.asyncio
async def test_opay_payment_tigerbeetle_credit_and_daily_settlement(client):
    # Setup User
    await client.post(
        "/api/v1/auth/user/register",
        json={"first_name": "Pay", "last_name": "User", "email": "payuser@test.com", "phone_number": "+2348077665544", "password": "Password123!"}
    )
    await client.post("/api/v1/auth/user/verify-otp", json={"phone_number": "+2348077665544", "otp_code": "1234"})
    user_login = await client.post("/api/v1/auth/user/login", json={"email": "payuser@test.com", "password": "Password123!"})
    user_token = user_login.json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # Setup Driver
    await client.post(
        "/api/v1/auth/driver/register",
        json={"first_name": "Pay", "last_name": "Driver", "email": "paydriver@test.com", "phone_number": "+2348088776655", "password": "Password123!"}
    )
    await client.post("/api/v1/auth/driver/verify-otp", json={"phone_number": "+2348088776655", "otp_code": "1234"})
    driver_login = await client.post("/api/v1/auth/driver/login", json={"email": "paydriver@test.com", "password": "Password123!"})
    driver_id = driver_login.json()["user_id"]
    driver_token = driver_login.json()["access_token"]
    driver_headers = {"Authorization": f"Bearer {driver_token}"}

    # Verify & Bank Setup Driver
    await client.post(
        "/api/v1/drivers/verify-details",
        headers=driver_headers,
        json={"identity_document": "NIN_888", "vehicle_plate": "KAD-101-AB", "vehicle_type": "Car", "vehicle_color": "Blue", "state_location": "Kaduna"}
    )
    await client.post(
        "/api/v1/drivers/bank-setup",
        headers=driver_headers,
        json={"bank_account_name": "Pay Driver", "bank_name": "OPay", "bank_account_number": "8088776655"}
    )

    # 1. Create Order
    order_resp = await client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={
            "origin_address": "Kaduna Central", "origin_lat": 10.5105, "origin_lon": 7.4165,
            "destination_address": "Barnawa, Kaduna", "destination_lat": 10.4851, "destination_lon": 7.4332,
            "recipient_name": "Receiver", "recipient_phone": "+2348011223344", "price": 10000.0
        }
    )
    assert order_resp.status_code == 201
    order_id = order_resp.json()["id"]

    # 2. Driver Accepts Order
    accept_resp = await client.post(
        "/api/v1/orders/accept",
        headers=driver_headers,
        json={"order_id": order_id}
    )
    assert accept_resp.status_code == 200

    # 3. Initiate OPay Payment
    initiate_resp = await client.post(
        "/api/v1/payments/initiate",
        headers=user_headers,
        json={"order_id": order_id}
    )
    assert initiate_resp.status_code == 200
    assert "checkout_url" in initiate_resp.json()

    # 4. Trigger OPay Webhook Payment Callback
    webhook_resp = await client.post(
        "/api/v1/payments/webhook",
        json={
            "reference": initiate_resp.json()["payment_reference"],
            "order_id": order_id,
            "driver_id": driver_id,
            "amount": 10000.0,
            "status": "SUCCESS",
            "signature": "valid_dummy_sig"
        }
    )
    assert webhook_resp.status_code == 200
    assert webhook_resp.json()["status"] == "success"

    # 5. Check Driver Dashboard -> 10% fee (1,000 Naira) deducted on 10,000 Naira -> 9,000 Naira pending balance in TigerBeetle
    dash_resp = await client.get("/api/v1/drivers/dashboard", headers=driver_headers)
    assert dash_resp.status_code == 200
    fin_summary = dash_resp.json()["financial_summary"]
    assert fin_summary["pending"] == 9000.0
    assert fin_summary["total_earned"] == 0.0

    # 6. Driver Confirms Delivery with Proof-of-Delivery PIN
    delivery_pin = order_resp.json()["delivery_pin"]
    confirm_resp = await client.post(
        "/api/v1/orders/confirm-delivery",
        headers=driver_headers,
        json={"order_id": order_id, "delivery_pin": delivery_pin}
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["status"] == "delivered"

    # 7. End-of-Day Daily Payout Settlement
    payout_resp = await client.post("/api/v1/settlement/daily-payout")
    assert payout_resp.status_code == 200
    payouts = payout_resp.json()
    assert len(payouts) >= 1
    settled_item = [p for p in payouts if p["driver_id"] == driver_id][0]
    assert settled_item["amount_paid_out"] == 9000.0
    assert settled_item["status"] == "SETTLED"

    # 8. Check Driver Dashboard after Settlement -> pending 0, total_earned 9,000
    dash_after = await client.get("/api/v1/drivers/dashboard", headers=driver_headers)
    fin_after = dash_after.json()["financial_summary"]
    assert fin_after["pending"] == 0.0
    assert fin_after["total_earned"] == 9000.0
