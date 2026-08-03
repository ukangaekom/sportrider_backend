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
        Find nearest active, verified, online, available driver within radius and notify via SSE.
        """
        nearby_candidates = await redis_manager.find_nearby_drivers(
            lat=order.origin_lat, lon=order.origin_lon, radius_km=max_radius_km
        )

        matched_driver: Optional[Driver] = None

        if nearby_candidates:
            driver_ids = [d[0] for d in nearby_candidates]
            stmt = select(Driver).where(
                Driver.id.in_(driver_ids),
                Driver.is_verified == True,
                Driver.is_online == True,
                Driver.is_on_delivery == False
            )
            res = await db.execute(stmt)
            active_drivers = {d.id: d for d in res.scalars().all()}

            # Select nearest verified & available driver
            for driver_id, dist in nearby_candidates:
                if driver_id in active_drivers:
                    matched_driver = active_drivers[driver_id]
                    break

        # Fallback DB query if Redis returned no candidate matches
        if not matched_driver:
            stmt = select(Driver).where(
                Driver.is_verified == True,
                Driver.is_online == True,
                Driver.is_on_delivery == False,
                Driver.current_lat.isnot(None),
                Driver.current_lon.isnot(None)
            )
            res = await db.execute(stmt)
            all_drivers = res.scalars().all()

            best_dist = float("inf")
            for d in all_drivers:
                dist = haversine_distance(order.origin_lat, order.origin_lon, d.current_lat, d.current_lon)
                if dist <= max_radius_km and dist < best_dist:
                    best_dist = dist
                    matched_driver = d

        if matched_driver:
            order.driver_id = matched_driver.id
            order.status = "matched"
            await db.commit()

            # Broadcast SSE notification to User and Driver
            await sse_manager.broadcast_event(
                SSEEvent(
                    event_type="location_match",
                    target_role="user",
                    target_id=order.user_id,
                    payload={
                        "order_id": order.id,
                        "message": f"Rider {matched_driver.full_name} matched nearby! Please proceed to payment.",
                        "driver_id": matched_driver.id,
                        "driver_phone": matched_driver.phone_number
                    }
                )
            )
            await sse_manager.broadcast_event(
                SSEEvent(
                    event_type="location_match",
                    target_role="driver",
                    target_id=matched_driver.id,
                    payload={
                        "order_id": order.id,
                        "message": f"New delivery request near your location! Origin: {order.origin_address}",
                        "origin_address": order.origin_address,
                        "destination_address": order.destination_address,
                        "price": order.price
                    }
                )
            )
            logger.info(f"Matched order {order.id} with driver {matched_driver.id}")

        return matched_driver


location_service = LocationService()
