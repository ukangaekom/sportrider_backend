from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.auth import (
    RegisterRequest,
    OTPVerifyRequest,
    ResendOTPRequest,
    LoginRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.schemas.driver import DriverResponse
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/user/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new sender user."""
    return await auth_service.register_user(db, req)


@router.post("/user/verify-otp", response_model=UserResponse)
async def verify_user_otp(req: OTPVerifyRequest, db: AsyncSession = Depends(get_db)):
    """Verify user phone number via OTP."""
    return await auth_service.verify_user_otp(db, req)


@router.post("/user/resend-otp")
async def resend_user_otp(req: ResendOTPRequest):
    """Resend a new OTP code to user's phone number."""
    otp_code = await auth_service.resend_otp(req.phone_number)
    return {"status": "success", "message": "New OTP dispatched successfully."}


@router.post("/user/login", response_model=TokenResponse)
async def login_user(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Login sender user."""
    return await auth_service.login_user(db, req)


@router.post("/driver/register", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
async def register_driver(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new rider (driver)."""
    return await auth_service.register_driver(db, req)


@router.post("/driver/verify-otp", response_model=DriverResponse)
async def verify_driver_otp(req: OTPVerifyRequest, db: AsyncSession = Depends(get_db)):
    """Verify driver phone number via OTP."""
    return await auth_service.verify_driver_otp(db, req)


@router.post("/driver/resend-otp")
async def resend_driver_otp(req: ResendOTPRequest):
    """Resend a new OTP code to driver's phone number."""
    otp_code = await auth_service.resend_otp(req.phone_number)
    return {"status": "success", "message": "New OTP dispatched successfully."}


@router.post("/driver/login", response_model=TokenResponse)
async def login_driver(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Login rider (driver)."""
    return await auth_service.login_driver(db, req)
