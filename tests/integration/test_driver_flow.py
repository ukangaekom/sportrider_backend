import pytest


@pytest.mark.asyncio
async def test_driver_registration_verification_bank_and_dashboard_flow(client):
    # 1. Register Driver
    reg_resp = await client.post(
        "/api/v1/auth/driver/register",
        json={
            "first_name": "Samuel",
            "last_name": "Driver",
            "email": "samueldriver@test.com",
            "phone_number": "+2348055443322",
            "password": "Password123!"
        }
    )
    assert reg_resp.status_code == 201

    # 2. Verify OTP
    otp_resp = await client.post(
        "/api/v1/auth/driver/verify-otp",
        json={"phone_number": "+2348055443322", "otp_code": "1234"}
    )
    assert otp_resp.status_code == 200

    # 3. Login Driver
    login_resp = await client.post(
        "/api/v1/auth/driver/login",
        json={"email": "samueldriver@test.com", "password": "Password123!"}
    )
    token_data = login_resp.json()
    headers = {"Authorization": f"Bearer {token_data['access_token']}"}

    # 4. Identity & Vehicle Verification
    verify_resp = await client.post(
        "/api/v1/drivers/verify-details",
        headers=headers,
        json={
            "identity_document": "NIN_12345678901",
            "vehicle_plate": "LAG-456-XY",
            "vehicle_type": "MotorCycle",
            "vehicle_color": "Black",
            "state_location": "Lagos"
        }
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["vehicle_plate"] == "LAG-456-XY"

    # 5. Setup Bank Details (matching registered full_name "Samuel Driver")
    bank_resp = await client.post(
        "/api/v1/drivers/bank-setup",
        headers=headers,
        json={
            "bank_account_name": "Samuel Driver",
            "bank_name": "OPay Digital Bank",
            "bank_account_number": "8055443322"
        }
    )
    assert bank_resp.status_code == 200
    assert bank_resp.json()["bank_account_number"] == "8055443322"

    # 6. Location Ping
    ping_resp = await client.post(
        "/api/v1/drivers/location-ping",
        headers=headers,
        json={"latitude": 6.5244, "longitude": 3.3792}
    )
    assert ping_resp.status_code == 200

    # 7. Driver Dashboard
    dash_resp = await client.get("/api/v1/drivers/dashboard", headers=headers)
    assert dash_resp.status_code == 200
    dash_data = dash_resp.json()
    assert dash_data["operating_state"] == "Lagos"
    assert dash_data["total_delivered_orders"] == 0
