from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.order import Order
from app.models.notification import Notification
from app.schemas.user import UserResponse, UserDashboardResponse, NotificationResponse
from app.schemas.order import OrderResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_user_profile(current_user: User = Depends(get_current_user)):
    """Get authenticated user profile."""
    return current_user


@router.get("/dashboard", response_model=UserDashboardResponse)
async def get_user_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get User Dashboard:
    1. See all pending and delivered orders.
    2. See past notifications.
    3. Total paid amount for platform orders.
    """
    # Fetch orders
    stmt_orders = select(Order).where(Order.user_id == current_user.id).order_by(Order.created_at.desc())
    res_orders = await db.execute(stmt_orders)
    all_orders = res_orders.scalars().all()

    pending_orders = [o for o in all_orders if o.status in ["created", "matched", "accepted", "paid", "in_transit"]]
    delivered_orders = [o for o in all_orders if o.status == "delivered"]
    
    # Calculate total paid
    total_paid = sum(o.price for o in all_orders if o.status in ["paid", "in_transit", "delivered"])

    # Fetch notifications
    stmt_notifs = (
        select(Notification)
        .where(Notification.recipient_role == "user", Notification.recipient_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(20)
    )
    res_notifs = await db.execute(stmt_notifs)
    notifications = res_notifs.scalars().all()

    return UserDashboardResponse(
        user_id=current_user.id,
        total_paid=round(total_paid, 2),
        pending_orders=[OrderResponse.model_validate(o) for o in pending_orders],
        delivered_orders=[OrderResponse.model_validate(o) for o in delivered_orders],
        recent_notifications=[NotificationResponse.model_validate(n) for n in notifications]
    )


@router.get("/notifications", response_model=List[NotificationResponse])
async def get_user_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Fetch user's past notifications."""
    stmt = (
        select(Notification)
        .where(Notification.recipient_role == "user", Notification.recipient_id == current_user.id)
        .order_by(Notification.created_at.desc())
    )
    res = await db.execute(stmt)
    return res.scalars().all()
