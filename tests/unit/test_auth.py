import pytest
from app.core.security import get_password_hash, verify_password, create_access_token, decode_access_token
from app.services.auth_service import auth_service
from app.core.redis import redis_manager


@pytest.mark.asyncio
async def test_password_hashing_argon2():
    password = "SuperSecretPassword123!"
    hashed = get_password_hash(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


@pytest.mark.asyncio
async def test_jwt_token_issuance_and_decoding():
    user_id = 42
    role = "user"
    token = create_access_token(subject=user_id, role=role)
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "42"
    assert payload["role"] == "user"


@pytest.mark.asyncio
async def test_google_otp_verification():
    valid = await auth_service.verify_google_otp("+2348012345678", "1234")
    assert valid is True
    invalid = await auth_service.verify_google_otp("+2348012345678", "0000")
    assert invalid is False


@pytest.mark.asyncio
async def test_resend_otp_and_redis_ttl():
    phone = "+2348099887766"
    otp_code = await auth_service.resend_otp(phone)
    assert len(otp_code) == 6
    assert otp_code.isdigit()

    stored_otp = await redis_manager.get_otp(phone)
    assert stored_otp == otp_code

    valid = await auth_service.verify_google_otp(phone, otp_code)
    assert valid is True

    await redis_manager.delete_otp(phone)
    deleted_otp = await redis_manager.get_otp(phone)
    assert deleted_otp is None
