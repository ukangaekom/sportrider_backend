from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=128)
    last_name: str = Field(..., min_length=1, max_length=128)
    email: EmailStr
    phone_number: str = Field(..., pattern=r"^\+?[0-9]{10,15}$")
    password: str = Field(..., min_length=6, max_length=100)


class OTPVerifyRequest(BaseModel):
    phone_number: str = Field(..., pattern=r"^\+?[0-9]{10,15}$")
    otp_code: str = Field(..., min_length=4, max_length=6)


class ResendOTPRequest(BaseModel):
    phone_number: str = Field(..., pattern=r"^\+?[0-9]{10,15}$")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: int
