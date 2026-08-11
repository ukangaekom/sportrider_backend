import logging
import secrets
import httpx
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.user import User
from app.models.driver import Driver
from app.schemas.auth import RegisterRequest, OTPVerifyRequest, LoginRequest, TokenResponse
from app.core.security import get_password_hash, verify_password, create_access_token
from app.core.config import settings
from app.core.redis import redis_manager

logger = logging.getLogger(__name__)


class AuthService:
    """Authentication and Identity Verification Service for Users and Drivers."""

    @staticmethod
    def generate_otp_code() -> str:
        """Generate cryptographically secure 6-digit OTP code."""
        return f"{secrets.randbelow(1000000):06d}"

    @staticmethod
    async def verify_google_otp(phone_number: str, otp_code: str) -> bool:
        """
        Verify phone number via Google OTP service SDK / provider HTTP interface.
        Checks Redis stored OTP code, Google API, or test dummy code ('1234').
        """
        # Check Redis stored OTP code first
        stored_code = await redis_manager.get_otp(phone_number)
        if stored_code and otp_code == stored_code:
            return True

        if settings.GOOGLE_OTP_API_KEY != "google_otp_dummy_api_key":
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.post(
                        "https://identitytoolkit.googleapis.com/v1/accounts:verifyPhoneNumber",
                        json={
                            "apiKey": settings.GOOGLE_OTP_API_KEY,
                            "phoneNumber": phone_number,
                            "code": otp_code
                        }
                    )
                    if resp.status_code == 200:
                        return True
            except Exception as e:
                logger.error(f"Google OTP external API error: {e}")

        # Development / Test Fallback OTP Verification
        return otp_code == "1234"

    @staticmethod
    async def register_user(db: AsyncSession, req: RegisterRequest) -> User:
        """Register new user."""
        stmt = select(User).where((User.email == req.email) | (User.phone_number == req.phone_number))
        res = await db.execute(stmt)
        if res.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email or phone number already exists."
            )

        password_hash = get_password_hash(req.password)
        user = User(
            first_name=req.first_name,
            last_name=req.last_name,
            email=req.email,
            phone_number=req.phone_number,
            password_hash=password_hash,
            is_verified=False
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        # Generate & store 6-digit OTP code in Redis (10 min TTL)
        otp_code = AuthService.generate_otp_code()
        await redis_manager.set_otp(req.phone_number, otp_code, ttl_seconds=600)
        logger.info(f"Registered user {user.id}. Generated OTP {otp_code} for {user.phone_number}")
        return user

    @staticmethod
    async def register_driver(db: AsyncSession, req: RegisterRequest) -> Driver:
        """Register new driver."""
        stmt = select(Driver).where((Driver.email == req.email) | (Driver.phone_number == req.phone_number))
        res = await db.execute(stmt)
        if res.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Driver with this email or phone number already exists."
            )

        password_hash = get_password_hash(req.password)
        driver = Driver(
            first_name=req.first_name,
            last_name=req.last_name,
            email=req.email,
            phone_number=req.phone_number,
            password_hash=password_hash,
            is_verified=False,
            fee_percentage=settings.DEFAULT_DRIVER_FEE_PERCENT
        )
        db.add(driver)
        await db.commit()
        await db.refresh(driver)

        # Generate & store 6-digit OTP code in Redis (10 min TTL)
        otp_code = AuthService.generate_otp_code()
        await redis_manager.set_otp(req.phone_number, otp_code, ttl_seconds=600)
        logger.info(f"Registered driver {driver.id}. Generated OTP {otp_code} for {driver.phone_number}")
        return driver

    @staticmethod
    async def resend_otp(phone_number: str) -> str:
        """Generate and store a new OTP code for resending to user/driver."""
        otp_code = AuthService.generate_otp_code()
        await redis_manager.set_otp(phone_number, otp_code, ttl_seconds=600)
        logger.info(f"Resent new OTP {otp_code} to {phone_number}")
        return otp_code

    @staticmethod
    async def verify_user_otp(db: AsyncSession, req: OTPVerifyRequest) -> User:
        """Verify user OTP code."""
        valid = await AuthService.verify_google_otp(req.phone_number, req.otp_code)
        if not valid:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP code.")

        stmt = select(User).where(User.phone_number == req.phone_number)
        res = await db.execute(stmt)
        user = res.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        user.is_verified = True
        await db.commit()
        await db.refresh(user)

        # Delete verified OTP
        await redis_manager.delete_otp(req.phone_number)
        return user

    @staticmethod
    async def verify_driver_otp(db: AsyncSession, req: OTPVerifyRequest) -> Driver:
        """Verify driver OTP code."""
        valid = await AuthService.verify_google_otp(req.phone_number, req.otp_code)
        if not valid:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP code.")

        stmt = select(Driver).where(Driver.phone_number == req.phone_number)
        res = await db.execute(stmt)
        driver = res.scalar_one_or_none()
        if not driver:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found.")

        driver.is_verified = True
        await db.commit()
        await db.refresh(driver)

        # Delete verified OTP
        await redis_manager.delete_otp(req.phone_number)
        return driver

    @staticmethod
    async def login_user(db: AsyncSession, req: LoginRequest) -> TokenResponse:
        """User login."""
        stmt = select(User).where(User.email == req.email)
        res = await db.execute(stmt)
        user = res.scalar_one_or_none()

        if not user or not verify_password(req.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password."
            )

        token = create_access_token(subject=user.id, role="user")
        return TokenResponse(access_token=token, role="user", user_id=user.id)

    @staticmethod
    async def login_driver(db: AsyncSession, req: LoginRequest) -> TokenResponse:
        """Driver login."""
        stmt = select(Driver).where(Driver.email == req.email)
        res = await db.execute(stmt)
        driver = res.scalar_one_or_none()

        if not driver or not verify_password(req.password, driver.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password."
            )

        token = create_access_token(subject=driver.id, role="driver")
        return TokenResponse(access_token=token, role="driver", user_id=driver.id)


auth_service = AuthService()
