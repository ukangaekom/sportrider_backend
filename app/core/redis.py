import math
import time
import logging
from typing import List, Tuple, Dict, Optional, Any
import redis.asyncio as aioredis
from app.core.config import settings

logger = logging.getLogger(__name__)


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance in kilometers between two points
    on the earth specified in decimal degrees.
    """
    R = 6371.0  # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c
    return distance


class RedisManager:
    def __init__(self):
        self.redis_client: Optional[aioredis.Redis] = None
        self._in_memory_driver_locations: Dict[int, Tuple[float, float]] = {}
        self._in_memory_otp_store: Dict[str, Tuple[str, float]] = {}  # phone -> (otp_code, expire_time)

    async def connect(self):
        try:
            self.redis_client = aioredis.from_url(
                settings.REDIS_URL, decode_responses=True
            )
            await self.redis_client.ping()
            logger.info("Connected to Redis successfully.")
        except Exception as e:
            logger.warning(f"Redis connection failed ({e}). Using in-memory fallback.")
            self.redis_client = None

    async def disconnect(self):
        if self.redis_client:
            await self.redis_client.close()

    async def set_otp(self, phone_number: str, otp_code: str, ttl_seconds: int = 600):
        """Store OTP code with TTL (default 10 minutes) across worker processes."""
        expire_at = time.time() + ttl_seconds
        self._in_memory_otp_store[phone_number] = (otp_code, expire_at)
        if self.redis_client:
            try:
                await self.redis_client.setex(f"otp:{phone_number}", ttl_seconds, otp_code)
            except Exception as e:
                logger.error(f"Failed to set OTP in Redis: {e}")

    async def get_otp(self, phone_number: str) -> Optional[str]:
        """Retrieve stored OTP code if not expired."""
        if self.redis_client:
            try:
                val = await self.redis_client.get(f"otp:{phone_number}")
                if val:
                    return val
            except Exception as e:
                logger.error(f"Failed to get OTP from Redis: {e}")

        # Fallback in-memory check
        entry = self._in_memory_otp_store.get(phone_number)
        if entry:
            otp_code, expire_at = entry
            if time.time() < expire_at:
                return otp_code
            else:
                del self._in_memory_otp_store[phone_number]
        return None

    async def delete_otp(self, phone_number: str):
        """Delete OTP code once verified."""
        if phone_number in self._in_memory_otp_store:
            del self._in_memory_otp_store[phone_number]
        if self.redis_client:
            try:
                await self.redis_client.delete(f"otp:{phone_number}")
            except Exception as e:
                logger.error(f"Failed to delete OTP from Redis: {e}")

    async def update_driver_location(self, driver_id: int, lat: float, lon: float):
        """Update driver's current coordinates in Redis GEO and in-memory fallback."""
        self._in_memory_driver_locations[driver_id] = (lat, lon)
        if self.redis_client:
            try:
                await self.redis_client.geoadd("driver_locations", (lon, lat, str(driver_id)))
            except Exception as e:
                logger.error(f"Failed to update Redis geo location for driver {driver_id}: {e}")

    async def find_nearby_drivers(
        self, lat: float, lon: float, radius_km: float = 10.0, max_results: int = 50
    ) -> List[Tuple[int, float]]:
        """
        Find driver IDs within radius_km sorted by distance.
        Returns list of (driver_id, distance_km).
        """
        nearby: List[Tuple[int, float]] = []
        
        if self.redis_client:
            try:
                res = await self.redis_client.geosearch(
                    "driver_locations",
                    longitude=lon,
                    latitude=lat,
                    radius=radius_km,
                    unit="km",
                    sort="ASC",
                    withdist=True,
                    count=max_results
                )
                for item in res:
                    driver_id_str, dist = item[0], item[1]
                    nearby.append((int(driver_id_str), float(dist)))
                return nearby
            except Exception as e:
                logger.warning(f"Redis GEOSEARCH error: {e}. Falling back to in-memory matching.")

        # In-memory Haversine fallback
        for driver_id, (d_lat, d_lon) in self._in_memory_driver_locations.items():
            dist = haversine_distance(lat, lon, d_lat, d_lon)
            if dist <= radius_km:
                nearby.append((driver_id, dist))
        
        nearby.sort(key=lambda x: x[1])
        return nearby[:max_results]


redis_manager = RedisManager()
