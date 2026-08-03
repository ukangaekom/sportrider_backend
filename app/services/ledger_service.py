import logging
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.driver import Driver
from app.core.tigerbeetle import tigerbeetle_ledger

logger = logging.getLogger(__name__)


class LedgerService:
    """Financial Accounting Service wrapping TigerBeetle dual-cluster operations."""

    @staticmethod
    async def get_driver_financial_summary(
        db: AsyncSession, driver_id: int
    ) -> Dict[str, Any]:
        """Fetch driver's financial ledger balance and metrics."""
        stmt = select(Driver).where(Driver.id == driver_id)
        res = await db.execute(stmt)
        driver = res.scalar_one_or_none()
        if not driver:
            raise ValueError(f"Driver {driver_id} not found.")

        summary = await tigerbeetle_ledger.get_driver_financial_summary(
            driver_id=driver_id,
            fee_percent=driver.fee_percentage
        )
        return summary


ledger_service = LedgerService()
