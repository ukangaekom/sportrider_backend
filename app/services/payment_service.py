import logging
import hmac
import hashlib
import uuid
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.order import Order
from app.models.driver import Driver
from app.schemas.payment import PaymentInitiateResponse, OPayWebhookPayload
from app.core.config import settings
from app.core.tigerbeetle import tigerbeetle_ledger
from app.core.sse import sse_manager, SSEEvent

logger = logging.getLogger(__name__)


class PaymentService:
    """OPay Business Payment API gateway adapter and webhook processor."""

    @staticmethod
    async def initiate_payment(
        db: AsyncSession, user_id: int, order_id: int
    ) -> PaymentInitiateResponse:
        """Initiate OPay payment for an order."""
        stmt = select(Order).where(Order.id == order_id, Order.user_id == user_id)
        res = await db.execute(stmt)
        order = res.scalar_one_or_none()

        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        payment_ref = f"SR_PAY_{order.id}_{uuid.uuid4().hex[:8]}"
        checkout_url = (
            f"{settings.OPAY_BASE_URL}/cashier/pay?"
            f"merchant_id={settings.OPAY_MERCHANT_ID}&"
            f"account={settings.CENTRAL_BUSINESS_OPAY_ACCOUNT}&"
            f"ref={payment_ref}&amount={order.price}&driver_id={order.driver_id or 0}"
        )

        return PaymentInitiateResponse(
            order_id=order.id,
            payment_reference=payment_ref,
            checkout_url=checkout_url,
            amount=order.price,
            status="pending"
        )

    @staticmethod
    async def process_webhook(db: AsyncSession, payload: OPayWebhookPayload) -> Dict[str, Any]:
        """
        Process OPay payment webhook notification.
        1. Validate payload status.
        2. Update order status to 'paid'.
        3. Register incoming payment in TigerBeetle paid_in cluster for driver ID.
        4. Broadcast SSE notification to driver & user.
        """
        if payload.status != "SUCCESS":
            logger.warning(f"Payment webhook received with status: {payload.status}")
            return {"status": "ignored", "reason": "non-successful status"}

        stmt = select(Order).where(Order.id == payload.order_id)
        res = await db.execute(stmt)
        order = res.scalar_one_or_none()

        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        order.status = "paid"
        if not order.driver_id and payload.driver_id > 0:
            order.driver_id = payload.driver_id

        await db.commit()
        await db.refresh(order)

        # Register in TigerBeetle paid_in cluster for driver_id (amount in kobo)
        if order.driver_id:
            amount_in_kobo = int(order.price * 100)
            await tigerbeetle_ledger.record_payment_in(
                driver_id=order.driver_id,
                amount_in_kobo=amount_in_kobo,
                order_id=order.id
            )

            # Update driver pending payout balance
            stmt_dr = select(Driver).where(Driver.id == order.driver_id)
            res_dr = await db.execute(stmt_dr)
            driver = res_dr.scalar_one_or_none()
            if driver:
                summary = await tigerbeetle_ledger.get_driver_financial_summary(
                    driver.id, driver.fee_percentage
                )
                driver.pending_payout = summary["pending"]
                driver.total_earned = summary["total_earned"]
                await db.commit()

            # Broadcast SSE event to driver
            await sse_manager.broadcast_event(
                SSEEvent(
                    event_type="payment_confirmed",
                    target_role="driver",
                    target_id=order.driver_id,
                    payload={
                        "order_id": order.id,
                        "amount": order.price,
                        "message": f"Payment of ₦{order.price} confirmed for order #{order.id}! Added to platform balance."
                    }
                )
            )

        # Broadcast SSE event to user
        await sse_manager.broadcast_event(
            SSEEvent(
                event_type="payment_confirmed",
                target_role="user",
                target_id=order.user_id,
                payload={
                    "order_id": order.id,
                    "amount": order.price,
                    "message": f"Payment of ₦{order.price} successful for order #{order.id}!"
                }
            )
        )

        return {"status": "success", "order_id": order.id, "driver_id": order.driver_id}


payment_service = PaymentService()
