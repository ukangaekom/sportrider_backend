import pytest


@pytest.mark.asyncio
async def test_proof_of_delivery_pin_validation_flow(client):
    """Verify that wrong PoD PIN fails and correct PIN succeeds."""
    # 1. Register User & Driver
    await client.post("/api/v1/auth/user/register", json={"first_name": "Pin", "last_name": "User", "email": "pinuser@test.com", "phone_number": "+2348011112222", "password": "Password123!"})
    await client.post("/api/v1/auth/user/verify-otp", json={"phone_number": "+2348011112222", "otp_code": "1234"})
    u_login = await client.post("/api/v1/auth/user/login", json={"email": "pinuser@test.com", "password": "Password123!"})
    user_headers = {"Authorization": f"Bearer {u_login.json()['access_token']}"}

    await client.post("/api/v1/auth/driver/register", json={"first_name": "Pin", "last_name": "Driver", "email": "pindriver@test.com", "phone_number": "+2348022223333", "password": "Password123!"})
    await client.post("/api/v1/auth/driver/verify-otp", json={"phone_number": "+2348022223333", "otp_code": "1234"})
    d_login = await client.post("/api/v1/auth/driver/login", json={"email": "pindriver@test.com", "password": "Password123!"})
    driver_headers = {"Authorization": f"Bearer {d_login.json()['access_token']}"}

    # Driver verify details
    await client.post("/api/v1/drivers/verify-details", headers=driver_headers, json={"identity_document": "NIN_PIN", "vehicle_plate": "PIN-101", "vehicle_type": "MotorCycle", "vehicle_color": "Red", "state_location": "Lagos"})

    # Driver toggles online
    status_resp = await client.post("/api/v1/drivers/status", headers=driver_headers, json={"is_online": True})
    assert status_resp.status_code == 200
    assert status_resp.json()["is_online"] is True

    # Driver updates location ping so proximity match works
    ping_resp = await client.post("/api/v1/drivers/location-ping", headers=driver_headers, json={"latitude": 6.5965, "longitude": 3.3421})
    assert ping_resp.status_code == 200

    # 2. User creates order
    order_resp = await client.post("/api/v1/orders", headers=user_headers, json={
        "origin_address": "Ikeja, Lagos", "origin_lat": 6.5965, "origin_lon": 3.3421,
        "destination_address": "Victoria Island, Lagos", "destination_lat": 6.4281, "destination_lon": 3.4219,
        "recipient_name": "Recipient", "recipient_phone": "+2348033334444", "price": 4000.0
    })
    assert order_resp.status_code == 201
    order_data = order_resp.json()
    order_id = order_data["id"]
    correct_pin = order_data["delivery_pin"]
    assert correct_pin is not None
    assert len(correct_pin) == 4

    # 3. Driver accepts order
    accept_resp = await client.post("/api/v1/orders/accept", headers=driver_headers, json={"order_id": order_id})
    assert accept_resp.status_code == 200

    # 4. Driver starts transit
    transit_resp = await client.post("/api/v1/orders/start-transit", headers=driver_headers, json={"order_id": order_id})
    assert transit_resp.status_code == 200
    assert transit_resp.json()["status"] == "in_transit"

    # 5. Attempt delivery with WRONG PIN -> Should Fail 400
    wrong_resp = await client.post("/api/v1/orders/confirm-delivery", headers=driver_headers, json={"order_id": order_id, "delivery_pin": "0000"})
    assert wrong_resp.status_code == 400
    assert "Invalid Recipient Proof-of-Delivery PIN" in wrong_resp.json()["detail"]

    # 6. Attempt delivery with CORRECT PIN -> Should Succeed 200
    correct_resp = await client.post("/api/v1/orders/confirm-delivery", headers=driver_headers, json={"order_id": order_id, "delivery_pin": correct_pin})
    assert correct_resp.status_code == 200
    assert correct_resp.json()["status"] == "delivered"


@pytest.mark.asyncio
async def test_order_cancellation_flow(client):
    """Verify that user can cancel an order before delivery."""
    await client.post("/api/v1/auth/user/register", json={"first_name": "Cancel", "last_name": "User", "email": "canceluser@test.com", "phone_number": "+2348044445555", "password": "Password123!"})
    await client.post("/api/v1/auth/user/verify-otp", json={"phone_number": "+2348044445555", "otp_code": "1234"})
    u_login = await client.post("/api/v1/auth/user/login", json={"email": "canceluser@test.com", "password": "Password123!"})
    user_headers = {"Authorization": f"Bearer {u_login.json()['access_token']}"}

    order_resp = await client.post("/api/v1/orders", headers=user_headers, json={
        "origin_address": "Yaba, Lagos", "origin_lat": 6.5095, "origin_lon": 3.3711,
        "destination_address": "Lekki Phase 1", "destination_lat": 6.4474, "destination_lon": 3.4723,
        "recipient_name": "Friend", "recipient_phone": "+2348055556666", "price": 2500.0
    })
    assert order_resp.status_code == 201
    order_id = order_resp.json()["id"]

    cancel_resp = await client.post("/api/v1/orders/cancel", headers=user_headers, json={"order_id": order_id, "reason": "Changed my mind"})
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_driver_rejection_flow(client):
    """Verify that driver can reject an assigned order and dashboard tracks rejected orders."""
    await client.post("/api/v1/auth/user/register", json={"first_name": "Rej", "last_name": "User", "email": "rejuser@test.com", "phone_number": "+2348066667777", "password": "Password123!"})
    await client.post("/api/v1/auth/user/verify-otp", json={"phone_number": "+2348066667777", "otp_code": "1234"})
    u_login = await client.post("/api/v1/auth/user/login", json={"email": "rejuser@test.com", "password": "Password123!"})
    user_headers = {"Authorization": f"Bearer {u_login.json()['access_token']}"}

    await client.post("/api/v1/auth/driver/register", json={"first_name": "Rej", "last_name": "Driver", "email": "rejdriver@test.com", "phone_number": "+2348077778888", "password": "Password123!"})
    await client.post("/api/v1/auth/driver/verify-otp", json={"phone_number": "+2348077778888", "otp_code": "1234"})
    d_login = await client.post("/api/v1/auth/driver/login", json={"email": "rejdriver@test.com", "password": "Password123!"})
    driver_headers = {"Authorization": f"Bearer {d_login.json()['access_token']}"}

    await client.post("/api/v1/drivers/verify-details", headers=driver_headers, json={"identity_document": "NIN_REJ", "vehicle_plate": "REJ-101", "vehicle_type": "Car", "vehicle_color": "Blue", "state_location": "Lagos"})
    await client.post("/api/v1/drivers/status", headers=driver_headers, json={"is_online": True})
    await client.post("/api/v1/drivers/location-ping", headers=driver_headers, json={"latitude": 6.5095, "longitude": 3.3711})

    order_resp = await client.post("/api/v1/orders", headers=user_headers, json={
        "origin_address": "Yaba, Lagos", "origin_lat": 6.5095, "origin_lon": 3.3711,
        "destination_address": "Victoria Island, Lagos", "destination_lat": 6.4281, "destination_lon": 3.4219,
        "recipient_name": "Partner", "recipient_phone": "+2348088889999", "price": 3000.0
    })
    order_id = order_resp.json()["id"]

    reject_resp = await client.post("/api/v1/orders/reject", headers=driver_headers, json={"order_id": order_id})
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "rejected"

    dash_resp = await client.get("/api/v1/drivers/dashboard", headers=driver_headers)
    assert dash_resp.status_code == 200
    dash_data = dash_resp.json()
    assert len(dash_data["rejected_orders"]) == 1
    assert dash_data["rejected_orders"][0]["id"] == order_id
