import time
import logging
from typing import List, Optional, Tuple, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.driver import Driver
from app.models.order import Order
from app.core.redis import redis_manager, haversine_distance
from app.core.sse import sse_manager, SSEEvent

logger = logging.getLogger(__name__)

# Timestamp cache for velocity anti-spoofing checks: driver_id -> (lat, lon, timestamp)
LAST_LOCATION_PING: Dict[int, Tuple[float, float, float]] = {}


class LocationService:
    """High-performance location ingestion and geospatial rider matching engine."""

    @staticmethod
    async def update_driver_location(
        db: AsyncSession, driver_id: int, lat: float, lon: float
    ) -> Driver:
        """Update active rider coordinates with velocity anti-spoofing validation."""
        stmt = select(Driver).where(Driver.id == driver_id)
        res = await db.execute(stmt)
        driver = res.scalar_one_or_none()
        if not driver:
            raise ValueError(f"Driver {driver_id} not found.")

        current_time = time.time()

        # GPS Velocity Anti-Spoofing Validation (Max 160 km/h speed threshold)
        if driver_id in LAST_LOCATION_PING:
            prev_lat, prev_lon, prev_time = LAST_LOCATION_PING[driver_id]
            time_diff = current_time - prev_time
            if time_diff > 0:
                dist_km = haversine_distance(prev_lat, prev_lon, lat, lon)
                speed_kmh = (dist_km / time_diff) * 3600.0
                if speed_kmh > 160.0:
                    logger.warning(
                        f"SECURITY ALERT: Driver {driver_id} position jump detected! Speed: {speed_kmh:.2f} km/h. Rejecting ping."
                    )
                    return driver

        LAST_LOCATION_PING[driver_id] = (lat, lon, current_time)

        driver.current_lat = lat
        driver.current_lon = lon
        driver.is_online = True  # Automatically mark online when sending location pings
        await db.commit()
        await db.refresh(driver)

        # Update Redis Geospatial Index for sub-millisecond lookup
        await redis_manager.update_driver_location(driver_id=driver_id, lat=lat, lon=lon)
        return driver

    @staticmethod
    async def toggle_driver_status(
        db: AsyncSession, driver_id: int, is_online: bool
    ) -> Driver:
        """Toggle driver online/offline availability."""
        stmt = select(Driver).where(Driver.id == driver_id)
        res = await db.execute(stmt)
        driver = res.scalar_one_or_none()
        if not driver:
            raise ValueError(f"Driver {driver_id} not found.")

        driver.is_online = is_online
        await db.commit()
        await db.refresh(driver)
        logger.info(f"Driver {driver_id} toggled online status to {is_online}")
        return driver

    @staticmethod
    async def match_nearest_rider(
        db: AsyncSession, order: Order, max_radius_km: float = 15.0
    ) -> Optional[Driver]:
        """
        Find top nearest active, verified, online, available drivers within radius
        and dispatch location match events to at most top 5 nearest drivers.
        """
        from app.models.notification import Notification

        nearby_candidates = await redis_manager.find_nearby_drivers(
            lat=order.origin_lat, lon=order.origin_lon, radius_km=max_radius_km
        )

        matched_drivers: List[Driver] = []

        if nearby_candidates:
            driver_ids = [d[0] for d in nearby_candidates]
            stmt = select(Driver).where(
                Driver.id.in_(driver_ids),
                Driver.is_verified == True,
                Driver.is_online == True,
                Driver.is_on_delivery == False
            )
            res = await db.execute(stmt)
            active_drivers_map = {d.id: d for d in res.scalars().all()}

            # Select drivers in distance order
            for driver_id, dist in nearby_candidates:
                if driver_id in active_drivers_map:
                    matched_drivers.append(active_drivers_map[driver_id])

        # Fallback DB query if Redis returned no candidate matches
        if not matched_drivers:
            stmt = select(Driver).where(
                Driver.is_verified == True,
                Driver.is_online == True,
                Driver.is_on_delivery == False,
                Driver.current_lat.isnot(None),
                Driver.current_lon.isnot(None)
            )
            res = await db.execute(stmt)
            all_drivers = res.scalars().all()

            drivers_with_dist = []
            for d in all_drivers:
                dist = haversine_distance(order.origin_lat, order.origin_lon, d.current_lat, d.current_lon)
                if dist <= max_radius_km:
                    drivers_with_dist.append((d, dist))

            drivers_with_dist.sort(key=lambda x: x[1])
            matched_drivers = [d[0] for d in drivers_with_dist]

        # Take at most top 5 nearest drivers
        top_5_drivers = matched_drivers[:5]
        primary_driver: Optional[Driver] = None

        if top_5_drivers:
            primary_driver = top_5_drivers[0]
            order.driver_id = primary_driver.id
            order.status = "matched"
            await db.commit()

            # Dispatch location match SSE event & DB notification to each of the top 5 nearest drivers
            for driver in top_5_drivers:
                notif_driver = Notification(
                    recipient_role="driver",
                    recipient_id=driver.id,
                    title="Location Match - Nearby Order",
                    message=f"New delivery request near your location! Origin: {order.origin_address}"
                )
                db.add(notif_driver)
                await sse_manager.broadcast_event(
                    SSEEvent(
                        event_type="location_match",
                        target_role="driver",
                        target_id=driver.id,
                        payload={
                            "order_id": order.id,
                            "message": f"New delivery request near your location! Origin: {order.origin_address}",
                            "origin_address": order.origin_address,
                            "destination_address": order.destination_address,
                            "price": order.price
                        }
                    )
                )

            # Broadcast SSE event & DB notification to User
            notif_user = Notification(
                recipient_role="user",
                recipient_id=order.user_id,
                title="Location Match Found",
                message=f"Rider {primary_driver.full_name} matched nearby! Order dispatched to top {len(top_5_drivers)} nearest drivers."
            )
            db.add(notif_user)
            await db.commit()

            await sse_manager.broadcast_event(
                SSEEvent(
                    event_type="location_match",
                    target_role="user",
                    target_id=order.user_id,
                    payload={
                        "order_id": order.id,
                        "message": f"Rider {primary_driver.full_name} matched nearby! Dispatched to top {len(top_5_drivers)} nearest riders. Please proceed to payment.",
                        "driver_id": primary_driver.id,
                        "driver_phone": primary_driver.phone_number,
                        "top_drivers_notified": len(top_5_drivers)
                    }
                )
            )
            logger.info(
                f"Location match for order {order.id}: dispatched to top {len(top_5_drivers)} drivers (primary: {primary_driver.id})"
            )

        return primary_driver



location_service = LocationService()
