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


@pytest.mark.asyncio
async def test_top_5_drivers_location_match_and_events(db_session):
    from app.services.auth_service import auth_service
    from app.schemas.auth import RegisterRequest
    from app.services.location_service import location_service
    from app.models.order import Order
    from app.models.notification import Notification
    from sqlalchemy import select

    # Register user
    user = await auth_service.register_user(
        db_session, RegisterRequest(first_name="Sender", last_name="User", email="sender@test.com", phone_number="+2348011110000", password="Password123!")
    )

    # Register 7 online drivers at incremental distances
    drivers = []
    for i in range(1, 8):
        driver = await auth_service.register_driver(
            db_session, RegisterRequest(first_name=f"Driver", last_name=f"{i}", email=f"driver{i}@test.com", phone_number=f"+234802222000{i}", password="Password123!")
        )
        driver.is_verified = True
        driver.is_online = True
        driver.is_on_delivery = False
        # Slightly increase lat/lon for distance variation
        driver.current_lat = 6.5965 + (i * 0.001)
        driver.current_lon = 3.3421 + (i * 0.001)
        drivers.append(driver)
    
    await db_session.commit()

    # Create order
    order = Order(
        user_id=user.id,
        origin_address="Ikeja, Lagos", origin_lat=6.5965, origin_lon=3.3421,
        destination_address="VI, Lagos", destination_lat=6.4281, destination_lon=3.4219,
        recipient_name="Receiver", recipient_phone="+2348033330000", delivery_pin="1234",
        price=3500.0, fee_amount=350.0, status="created"
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)

    # Trigger location matching
    matched = await location_service.match_nearest_rider(db_session, order)
    assert matched is not None
    assert matched.id == drivers[0].id  # Nearest driver

    # Verify notifications created in DB: 5 driver notifications + 1 user notification
    stmt_d_notif = select(Notification).where(Notification.recipient_role == "driver")
    res_d = await db_session.execute(stmt_d_notif)
    driver_notifs = res_d.scalars().all()
    assert len(driver_notifs) == 5

    stmt_u_notif = select(Notification).where(Notification.recipient_role == "user", Notification.recipient_id == user.id)
    res_u = await db_session.execute(stmt_u_notif)
    user_notifs = res_u.scalars().all()
    assert len(user_notifs) >= 1

