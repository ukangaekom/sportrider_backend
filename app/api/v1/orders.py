from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_driver
from app.models.user import User
from app.models.driver import Driver
from app.models.order import Order
from app.schemas.order import (
    OrderCreateRequest,
    OrderAcceptRequest,
    OrderRejectRequest,
    OrderCancelRequest,
    OrderStartTransitRequest,
    OrderDeliveryConfirmRequest,
    OrderResponse
)
from app.services.order_service import order_service

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    req: OrderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """User creates delivery order."""
    return await order_service.create_order(db, user_id=current_user.id, req=req)


@router.post("/accept", response_model=OrderResponse)
async def accept_order(
    req: OrderAcceptRequest,
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """Driver accepts matched order."""
    return await order_service.accept_order(db, driver_id=current_driver.id, order_id=req.order_id)


@router.post("/reject", response_model=OrderResponse)
async def reject_order(
    req: OrderRejectRequest,
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """Driver rejects assigned order."""
    return await order_service.reject_order(db, driver_id=current_driver.id, order_id=req.order_id)


@router.post("/start-transit", response_model=OrderResponse)
async def start_transit(
    req: OrderStartTransitRequest,
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """Driver starts transit for assigned order."""
    return await order_service.start_transit(db, driver_id=current_driver.id, order_id=req.order_id)


@router.post("/cancel", response_model=OrderResponse)
async def cancel_order(
    req: OrderCancelRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """User cancels delivery order."""
    return await order_service.cancel_order(db, user_id=current_user.id, order_id=req.order_id)


@router.post("/confirm-delivery", response_model=OrderResponse)
async def confirm_delivery(
    req: OrderDeliveryConfirmRequest,
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """Driver confirms order delivery with Proof-of-Delivery PIN."""
    return await order_service.confirm_delivery(
        db, driver_id=current_driver.id, order_id=req.order_id, delivery_pin=req.delivery_pin
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order_by_id(order_id: int, db: AsyncSession = Depends(get_db)):
    """Fetch order by ID."""
    stmt = select(Order).where(Order.id == order_id)
    res = await db.execute(stmt)
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    return order
