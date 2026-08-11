from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr
from app.schemas.order import OrderResponse


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: EmailStr
    phone_number: str
    is_verified: bool
    created_at: datetime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recipient_role: str
    recipient_id: int
    title: str
    message: str
    is_read: bool
    created_at: datetime


class UserDashboardResponse(BaseModel):
    user_id: int
    total_paid: float
    pending_orders: List[OrderResponse]
    delivered_orders: List[OrderResponse]
    recent_notifications: List[NotificationResponse]
