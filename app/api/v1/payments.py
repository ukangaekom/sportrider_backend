from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.payment import (
    PaymentInitiateRequest,
    PaymentInitiateResponse,
    OPayWebhookPayload
)
from app.services.payment_service import payment_service

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/initiate", response_model=PaymentInitiateResponse)
async def initiate_payment(
    req: PaymentInitiateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Initiate OPay payment for an accepted order."""
    return await payment_service.initiate_payment(db, user_id=current_user.id, order_id=req.order_id)


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def payment_webhook(
    payload: OPayWebhookPayload,
    db: AsyncSession = Depends(get_db)
):
    """
    OPay Payment Webhook Handler.
    Receives callback upon payment completion, updates order status,
    registers payment in TigerBeetle paid_in cluster, and notifies driver.
    """
    return await payment_service.process_webhook(db, payload)
