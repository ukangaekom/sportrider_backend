import pytest
from app.core.redis import haversine_distance, redis_manager


@pytest.mark.asyncio
async def test_haversine_distance():
    # Distance between Lagos Ikeja (6.5965, 3.3421) and Victoria Island (6.4281, 3.4219) ~ 20.8 km
    dist = haversine_distance(6.5965, 3.3421, 6.4281, 3.4219)
    assert 18.0 <= dist <= 23.0


@pytest.mark.asyncio
async def test_redis_in_memory_location_matching():
    redis_manager._in_memory_driver_locations.clear()
    driver_id = 99
    lat, lon = 6.5244, 3.3792  # Lagos Central
    await redis_manager.update_driver_location(driver_id, lat, lon)

    nearby = await redis_manager.find_nearby_drivers(lat=6.5250, lon=3.3795, radius_km=5.0)
    assert len(nearby) > 0
    assert nearby[0][0] == driver_id
    assert nearby[0][1] < 1.0  # Under 1km distance
