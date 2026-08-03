import logging
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.driver import Driver
from app.core.tigerbeetle import tigerbeetle_ledger
from app.core.sse import sse_manager, SSEEvent

logger = logging.getLogger(__name__)


class SettlementService:
    """End-of-day daily driver payout settlement processing engine."""

    @staticmethod
    async def process_daily_payouts(db: AsyncSession) -> List[Dict[str, Any]]:
        """
        Executes daily payout for all drivers with pending earnings.
        1. Calculates net payout after deducting platform fee percent.
        2. Posts debits in TigerBeetle paid_out cluster (Cluster 1002).
        3. Updates driver total_earned and resets pending_payout to 0.
        4. Dispatches SSE event notifications to drivers.
        """
        stmt = select(Driver).where(Driver.is_verified == True)
        res = await db.execute(stmt)
        drivers = res.scalars().all()

        payout_results = []

        for driver in drivers:
            summary = await tigerbeetle_ledger.get_driver_financial_summary(
                driver.id, driver.fee_percentage
            )
            pending_naira = summary["pending"]

            if pending_naira > 0:
                payout_kobo = int(pending_naira * 100)
                
                # Record payout in TigerBeetle paid_out cluster
                await tigerbeetle_ledger.record_payout_out(
                    driver_id=driver.id,
                    amount_in_kobo=payout_kobo
                )

                # Re-calculate driver summary after payout
                new_summary = await tigerbeetle_ledger.get_driver_financial_summary(
                    driver.id, driver.fee_percentage
                )
                driver.total_earned = new_summary["total_earned"]
                driver.pending_payout = new_summary["pending"]
                await db.commit()

                payout_item = {
                    "driver_id": driver.id,
                    "driver_name": driver.full_name,
                    "bank_name": driver.bank_name,
                    "bank_account_number": driver.bank_account_number,
                    "amount_paid_out": pending_naira,
                    "total_earned": driver.total_earned,
                    "status": "SETTLED"
                }
                payout_results.append(payout_item)

                # Notify driver via SSE
                await sse_manager.broadcast_event(
                    SSEEvent(
                        event_type="payout_completed",
                        target_role="driver",
                        target_id=driver.id,
                        payload={
                            "amount": pending_naira,
                            "message": f"Daily payout of ₦{pending_naira} successfully processed to your bank account!"
                        }
                    )
                )
                logger.info(f"Settled daily payout of ₦{pending_naira} for driver {driver.id}")

        return payout_results


settlement_service = SettlementService()
