import pytest


@pytest.mark.asyncio
async def test_user_registration_login_and_dashboard_flow(client):
    # 1. Register User
    reg_resp = await client.post(
        "/api/v1/auth/user/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "email": "userflow@test.com",
            "phone_number": "+2348099887766",
            "password": "Password123!"
        }
    )
    assert reg_resp.status_code == 201
    user_data = reg_resp.json()
    assert user_data["email"] == "userflow@test.com"

    # 2. Verify OTP
    otp_resp = await client.post(
        "/api/v1/auth/user/verify-otp",
        json={"phone_number": "+2348099887766", "otp_code": "1234"}
    )
    assert otp_resp.status_code == 200
    assert otp_resp.json()["is_verified"] is True

    # 3. Login User
    login_resp = await client.post(
        "/api/v1/auth/user/login",
        json={"email": "userflow@test.com", "password": "Password123!"}
    )
    assert login_resp.status_code == 200
    token_data = login_resp.json()
    access_token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # 4. Fetch User Dashboard
    dash_resp = await client.get("/api/v1/users/dashboard", headers=headers)
    assert dash_resp.status_code == 200
    dash_data = dash_resp.json()
    assert dash_data["total_paid"] == 0.0
    assert len(dash_data["pending_orders"]) == 0
