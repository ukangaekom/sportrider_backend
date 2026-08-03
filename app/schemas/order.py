from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class OrderCreateRequest(BaseModel):
    origin_address: str = Field(..., min_length=3, max_length=500)
    origin_lat: float = Field(..., ge=-90.0, le=90.0)
    origin_lon: float = Field(..., ge=-180.0, le=180.0)
    
    destination_address: str = Field(..., min_length=3, max_length=500)
    destination_lat: float = Field(..., ge=-90.0, le=90.0)
    destination_lon: float = Field(..., ge=-180.0, le=180.0)
    
    recipient_name: str = Field(..., min_length=2, max_length=255)
    recipient_phone: str = Field(..., pattern=r"^\+?[0-9]{10,15}$")
    
    price: Optional[float] = Field(None, gt=0.0, description="Order payment price in currency units (optional, calculated dynamically if omitted)")


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    driver_id: Optional[int] = None
    origin_address: str
    origin_lat: float
    origin_lon: float
    destination_address: str
    destination_lat: float
    destination_lon: float
    recipient_name: str
    recipient_phone: str
    delivery_pin: Optional[str] = None
    status: str
    price: float
    fee_amount: float
    created_at: datetime
    updated_at: datetime


class OrderAcceptRequest(BaseModel):
    order_id: int


class OrderRejectRequest(BaseModel):
    order_id: int


class OrderCancelRequest(BaseModel):
    order_id: int
    reason: Optional[str] = None


class OrderStartTransitRequest(BaseModel):
    order_id: int


class OrderDeliveryConfirmRequest(BaseModel):
    order_id: int
    delivery_pin: str = Field(..., min_length=4, max_length=6, description="4-digit Recipient Proof-of-Delivery PIN")
