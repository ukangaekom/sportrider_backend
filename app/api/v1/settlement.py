from typing import List, Dict, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.settlement_service import settlement_service

router = APIRouter(prefix="/settlement", tags=["Daily Settlement"])


@router.post("/daily-payout", status_code=status.HTTP_200_OK)
async def process_daily_driver_payouts(db: AsyncSession = Depends(get_db)) -> List[Dict[str, Any]]:
    """
    End-of-Day Settlement Trigger.
    Processes payouts for all drivers, deducting fee percentages,
    updating TigerBeetle paid_out cluster (Cluster 1002), and notifying riders.
    """
    return await settlement_service.process_daily_payouts(db)
