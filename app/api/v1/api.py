from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.drivers import router as drivers_router
from app.api.v1.orders import router as orders_router
from app.api.v1.payments import router as payments_router
from app.api.v1.settlement import router as settlement_router
from app.api.v1.sse import router as sse_router
from app.api.v1.websockets import router as ws_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(drivers_router)
api_router.include_router(orders_router)
api_router.include_router(payments_router)
api_router.include_router(settlement_router)
api_router.include_router(sse_router)
api_router.include_router(ws_router)
