import pytest
from app.services.order_service import order_service
from app.services.auth_service import auth_service
from app.schemas.auth import RegisterRequest
from app.schemas.order import OrderCreateRequest


@pytest.mark.asyncio
async def test_order_lifecycle(db_session):
    # Register user & driver
    user = await auth_service.register_user(
        db_session, RegisterRequest(first_name="Alice", last_name="User", email="alice@test.com", phone_number="+2348011111111", password="password123")
    )
    driver = await auth_service.register_driver(
        db_session, RegisterRequest(first_name="Bob", last_name="Driver", email="bob@test.com", phone_number="+2348022222222", password="password123")
    )
    driver.is_verified = True
    driver.is_online = True
    driver.current_lat, driver.current_lon = 6.5244, 3.3792
    await db_session.commit()

    # Create Order
    order_req = OrderCreateRequest(
        origin_address="Ikeja, Lagos", origin_lat=6.5965, origin_lon=3.3421,
        destination_address="VI, Lagos", destination_lat=6.4281, destination_lon=3.4219,
        recipient_name="Charlie Recipient", recipient_phone="+2348033333333", price=3500.0
    )
    order = await order_service.create_order(db_session, user_id=user.id, req=order_req)
    assert order.id is not None
    assert order.status in ["created", "matched"]

    # Driver accepts order
    accepted_order = await order_service.accept_order(db_session, driver_id=driver.id, order_id=order.id)
    assert accepted_order.status == "accepted"
    assert accepted_order.driver_id == driver.id

    # Driver confirms delivery with Proof-of-Delivery PIN
    delivered_order = await order_service.confirm_delivery(
        db_session, driver_id=driver.id, order_id=order.id, delivery_pin=order.delivery_pin
    )
    assert delivered_order.status == "delivered"
