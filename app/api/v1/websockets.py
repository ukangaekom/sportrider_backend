import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.services.location_service import location_service
from app.models.order import Order

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ws", tags=["Realtime Location Streaming"])


@router.websocket("/location")
async def websocket_driver_location_stream(websocket: WebSocket):
    """
    WebSocket Streaming & Location Ingestion Protocol.
    Active riders stream location updates every 2 minutes or real-time.
    Payload: { "driver_id": 1, "latitude": 6.5244, "longitude": 3.3792 }
    Triggers immediate proximity matching against pending orders.
    """
    await websocket.accept()
    logger.info("Rider WebSocket location stream connected.")
    try:
        while True:
            data_text = await websocket.receive_text()
            try:
                data = json.loads(data_text)
                driver_id = int(data.get("driver_id"))
                lat = float(data.get("latitude"))
                lon = float(data.get("longitude"))

                async with AsyncSessionLocal() as db:
                    # Update active driver location
                    driver = await location_service.update_driver_location(db, driver_id, lat, lon)
                    
                    # Check pending created orders for proximity matching
                    stmt = select(Order).where(Order.status == "created", Order.driver_id.is_(None))
                    res = await db.execute(stmt)
                    pending_orders = res.scalars().all()

                    for order in pending_orders:
                        await location_service.match_nearest_rider(db, order)

                await websocket.send_json({
                    "status": "ack",
                    "driver_id": driver_id,
                    "latitude": lat,
                    "longitude": lon
                })
            except Exception as e:
                logger.error(f"WebSocket message processing error: {e}")
                await websocket.send_json({"status": "error", "message": str(e)})

    except WebSocketDisconnect:
        logger.info("Rider WebSocket location stream disconnected.")
