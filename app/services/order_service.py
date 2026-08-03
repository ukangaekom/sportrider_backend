import logging
import secrets
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.order import Order
from app.models.driver import Driver
from app.models.notification import Notification
from app.schemas.order import OrderCreateRequest
from app.services.location_service import location_service
from app.core.redis import haversine_distance
from app.core.sse import sse_manager, SSEEvent

logger = logging.getLogger(__name__)


def calculate_dynamic_price(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> float:
    """Calculate dynamic price based on Haversine distance (Base ₦800 + ₦150/km)."""
    dist_km = haversine_distance(origin_lat, origin_lon, dest_lat, dest_lon)
    base_price = 800.0
    per_km_rate = 150.0
    calculated_price = base_price + (dist_km * per_km_rate)
    return round(calculated_price, 2)


class OrderService:
    """Order state machine and delivery flow management service."""

    @staticmethod
    async def create_order(
        db: AsyncSession, user_id: int, req: OrderCreateRequest
    ) -> Order:
        """Create delivery order with Proof-of-Delivery PIN and attempt immediate rider match."""
        # Calculate dynamic price if not provided
        price = req.price if req.price is not None else calculate_dynamic_price(
            req.origin_lat, req.origin_lon, req.destination_lat, req.destination_lon
        )
        fee_amount = round(price * 0.10, 2)  # 10% platform fee estimation

        # Generate secure 4-digit Recipient Proof-of-Delivery PIN
        delivery_pin = f"{secrets.randbelow(10000):04d}"

        order = Order(
            user_id=user_id,
            origin_address=req.origin_address,
            origin_lat=req.origin_lat,
            origin_lon=req.origin_lon,
            destination_address=req.destination_address,
            destination_lat=req.destination_lat,
            destination_lon=req.destination_lon,
            recipient_name=req.recipient_name,
            recipient_phone=req.recipient_phone,
            delivery_pin=delivery_pin,
            price=price,
            fee_amount=fee_amount,
            status="created"
        )
        db.add(order)
        await db.commit()
        await db.refresh(order)

        # Record notification
        notif = Notification(
            recipient_role="user",
            recipient_id=user_id,
            title="Order Created",
            message=f"Order #{order.id} created successfully. Recipient PoD PIN: {delivery_pin}. Searching for nearby riders..."
        )
        db.add(notif)
        await db.commit()

        # Trigger proximity matching
        await location_service.match_nearest_rider(db, order)
        return order

    @staticmethod
    async def accept_order(db: AsyncSession, driver_id: int, order_id: int) -> Order:
        """Driver accepts a matched order."""
        stmt = select(Order).where(Order.id == order_id)
        res = await db.execute(stmt)
        order = res.scalar_one_or_none()

        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        if order.driver_id != driver_id and order.driver_id is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Order already assigned to another driver."
            )

        order.driver_id = driver_id
        order.status = "accepted"

        # Update driver operational state (on delivery)
        stmt_d = select(Driver).where(Driver.id == driver_id)
        res_d = await db.execute(stmt_d)
        driver = res_d.scalar_one_or_none()
        if driver:
            driver.is_on_delivery = True

        await db.commit()
        await db.refresh(order)

        # Notify user
        await sse_manager.broadcast_event(
            SSEEvent(
                event_type="order_accepted",
                target_role="user",
                target_id=order.user_id,
                payload={
                    "order_id": order.id,
                    "message": f"Driver accepted your delivery order! Recipient PoD PIN: {order.delivery_pin}. Please complete payment."
                }
            )
        )
        return order

    @staticmethod
    async def reject_order(db: AsyncSession, driver_id: int, order_id: int) -> Order:
        """Driver rejects an assigned order."""
        stmt = select(Order).where(Order.id == order_id)
        res = await db.execute(stmt)
        order = res.scalar_one_or_none()

        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        order.driver_id = driver_id
        order.status = "rejected"

        # Release driver operational state
        stmt_d = select(Driver).where(Driver.id == driver_id)
        res_d = await db.execute(stmt_d)
        driver = res_d.scalar_one_or_none()
        if driver:
            driver.is_on_delivery = False

        await db.commit()
        await db.refresh(order)
        return order

    @staticmethod
    async def start_transit(db: AsyncSession, driver_id: int, order_id: int) -> Order:
        """Driver marks order as in_transit after picking up parcel."""
        stmt = select(Order).where(Order.id == order_id)
        res = await db.execute(stmt)
        order = res.scalar_one_or_none()

        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        if order.driver_id != driver_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to start transit for this order."
            )

        order.status = "in_transit"
        await db.commit()
        await db.refresh(order)

        # Broadcast SSE event to User
        await sse_manager.broadcast_event(
            SSEEvent(
                event_type="order_in_transit",
                target_role="user",
                target_id=order.user_id,
                payload={
                    "order_id": order.id,
                    "message": f"Rider is now in transit with your order #{order.id}!"
                }
            )
        )
        return order

    @staticmethod
    async def cancel_order(db: AsyncSession, user_id: int, order_id: int) -> Order:
        """Cancel an order before completion."""
        stmt = select(Order).where(Order.id == order_id, Order.user_id == user_id)
        res = await db.execute(stmt)
        order = res.scalar_one_or_none()

        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        if order.status == "delivered":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot cancel a delivered order.")

        # Release assigned driver if any
        if order.driver_id:
            stmt_d = select(Driver).where(Driver.id == order.driver_id)
            res_d = await db.execute(stmt_d)
            driver = res_d.scalar_one_or_none()
            if driver:
                driver.is_on_delivery = False

        order.status = "cancelled"
        await db.commit()
        await db.refresh(order)
        logger.info(f"Order #{order.id} cancelled by user {user_id}")
        return order

    @staticmethod
    async def confirm_delivery(db: AsyncSession, driver_id: int, order_id: int, delivery_pin: str) -> Order:
        """Driver confirms delivery using the 4-digit Proof-of-Delivery PIN."""
        stmt = select(Order).where(Order.id == order_id)
        res = await db.execute(stmt)
        order = res.scalar_one_or_none()

        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        if order.driver_id != driver_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to deliver this order."
            )

        # Validate Recipient Proof-of-Delivery PIN
        if order.delivery_pin and order.delivery_pin != delivery_pin:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Recipient Proof-of-Delivery PIN. Verification failed."
            )

        order.status = "delivered"

        # Release driver operational state
        stmt_d = select(Driver).where(Driver.id == driver_id)
        res_d = await db.execute(stmt_d)
        driver = res_d.scalar_one_or_none()
        if driver:
            driver.is_on_delivery = False

        await db.commit()
        await db.refresh(order)

        # Create notification for sender user
        notif = Notification(
            recipient_role="user",
            recipient_id=order.user_id,
            title="Order Delivered",
            message=f"Order #{order.id} has been delivered successfully to {order.recipient_name}!"
        )
        db.add(notif)
        await db.commit()

        # Broadcast SSE event to User
        await sse_manager.broadcast_event(
            SSEEvent(
                event_type="order_delivered",
                target_role="user",
                target_id=order.user_id,
                payload={
                    "order_id": order.id,
                    "message": f"Your order #{order.id} has been delivered successfully!"
                }
            )
        )
        logger.info(f"Order #{order.id} delivered by driver {driver_id} (PIN verified)")
        return order


order_service = OrderService()
