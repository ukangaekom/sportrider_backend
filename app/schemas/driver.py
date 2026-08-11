from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.schemas.order import OrderResponse


class DriverVerificationRequest(BaseModel):
    identity_document: str = Field(..., description="NIN, Driver's License, or Voter's Card")
    vehicle_plate: str = Field(..., min_length=2, max_length=20)
    vehicle_type: str = Field(..., description="Tricycle, Car, or Motorcycle")
    vehicle_color: str = Field(..., min_length=2, max_length=50)
    state_location: str = Field(..., min_length=2, max_length=100)


class DriverBankSetupRequest(BaseModel):
    bank_account_name: str = Field(..., min_length=2, max_length=255)
    bank_name: str = Field(..., min_length=2, max_length=100)
    bank_account_number: str = Field(..., pattern=r"^[0-9]{10}$", description="10-digit account number")


class DriverLocationPing(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class DriverStatusToggleRequest(BaseModel):
    is_online: bool


class DriverResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: EmailStr
    phone_number: str
    is_verified: bool
    identity_document: Optional[str] = None
    vehicle_plate: Optional[str] = None
    vehicle_type: Optional[str] = None
    vehicle_color: Optional[str] = None
    state_location: Optional[str] = None
    bank_account_name: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    fee_percentage: float
    total_earned: float
    pending_payout: float
    is_online: bool = False
    is_on_delivery: bool = False
    current_lat: Optional[float] = None
    current_lon: Optional[float] = None
    created_at: datetime


class DriverDashboardResponse(BaseModel):
    driver_id: int
    operating_state: Optional[str] = None
    total_delivered_orders: int
    pending_orders: List[OrderResponse]
    accepted_orders: List[OrderResponse]
    rejected_orders: List[OrderResponse]
    financial_summary: dict
