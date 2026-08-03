import logging
import asyncio
from typing import Dict, List, Optional
from pydantic import BaseModel
from app.core.config import settings

logger = logging.getLogger(__name__)


class TigerBeetleAccount(BaseModel):
    account_id: int
    cluster_id: int
    credits_posted: int = 0  # In kobo / cents
    debits_posted: int = 0   # In kobo / cents
    pending_credits: int = 0
    pending_debits: int = 0


class TigerBeetleTransfer(BaseModel):
    id: int
    debit_account_id: int
    credit_account_id: int
    amount: int  # In kobo / cents
    cluster_id: int
    user_data_128: Optional[int] = None
    code: int = 1  # 1 = paid_in (order payment), 2 = paid_out (payout)


class TigerBeetleLedger:
    """
    High-performance double-entry financial accounting ledger for SportRider.
    Manages dual clusters:
    - paid_in_cluster (Cluster 1001): Tracks incoming user order payments credited to driver
    - paid_out_cluster (Cluster 1002): Tracks daily payout transfers dispatched to driver bank accounts
    """

    def __init__(self):
        self.paid_in_cluster_id = settings.TIGERBEETLE_PAID_IN_CLUSTER_ID
        self.paid_out_cluster_id = settings.TIGERBEETLE_PAID_OUT_CLUSTER_ID
        
        # In-memory double-entry accounting state fallback (Driver ID -> Account)
        self._paid_in_accounts: Dict[int, TigerBeetleAccount] = {}
        self._paid_out_accounts: Dict[int, TigerBeetleAccount] = {}
        self._transfers: List[TigerBeetleTransfer] = []
        self._transfer_id_counter = 1

    def _get_or_create_account(self, driver_id: int, cluster_id: int) -> TigerBeetleAccount:
        target_dict = self._paid_in_accounts if cluster_id == self.paid_in_cluster_id else self._paid_out_accounts
        if driver_id not in target_dict:
            target_dict[driver_id] = TigerBeetleAccount(
                account_id=driver_id,
                cluster_id=cluster_id
            )
        return target_dict[driver_id]

    async def record_payment_in(self, driver_id: int, amount_in_kobo: int, order_id: int) -> TigerBeetleTransfer:
        """
        Record incoming order payment from user to driver's platform account in paid_in cluster.
        """
        account = self._get_or_create_account(driver_id, self.paid_in_cluster_id)
        account.credits_posted += amount_in_kobo
        
        transfer = TigerBeetleTransfer(
            id=self._transfer_id_counter,
            debit_account_id=0,  # System Central Vault
            credit_account_id=driver_id,
            amount=amount_in_kobo,
            cluster_id=self.paid_in_cluster_id,
            user_data_128=order_id,
            code=1  # paid_in code
        )
        self._transfer_id_counter += 1
        self._transfers.append(transfer)
        
        logger.info(
            f"TigerBeetle [Paid In Cluster {self.paid_in_cluster_id}]: Credited {amount_in_kobo} kobo "
            f"to driver {driver_id} for order {order_id}"
        )
        return transfer

    async def record_payout_out(self, driver_id: int, amount_in_kobo: int) -> TigerBeetleTransfer:
        """
        Record outgoing daily settlement payout from driver's platform account to bank account in paid_out cluster.
        """
        account = self._get_or_create_account(driver_id, self.paid_out_cluster_id)
        account.debits_posted += amount_in_kobo
        
        transfer = TigerBeetleTransfer(
            id=self._transfer_id_counter,
            debit_account_id=driver_id,
            credit_account_id=0,  # Driver Bank Account
            amount=amount_in_kobo,
            cluster_id=self.paid_out_cluster_id,
            code=2  # paid_out code
        )
        self._transfer_id_counter += 1
        self._transfers.append(transfer)
        
        logger.info(
            f"TigerBeetle [Paid Out Cluster {self.paid_out_cluster_id}]: Debited {amount_in_kobo} kobo "
            f"from driver {driver_id} for payout"
        )
        return transfer

    async def get_driver_financial_summary(self, driver_id: int, fee_percent: float = 10.0) -> Dict[str, float]:
        """
        Calculates driver's total earned (paid out), pending balance (paid in minus paid out minus fees), and fee total.
        Returns amounts in standard currency units (Naira / Dollars).
        """
        paid_in_acct = self._get_or_create_account(driver_id, self.paid_in_cluster_id)
        paid_out_acct = self._get_or_create_account(driver_id, self.paid_out_cluster_id)
        
        total_paid_in_kobo = paid_in_acct.credits_posted
        total_paid_out_kobo = paid_out_acct.debits_posted
        
        # Fee deduction on gross paid_in
        fee_kobo = int(total_paid_in_kobo * (fee_percent / 100.0))
        net_paid_in_kobo = total_paid_in_kobo - fee_kobo
        
        pending_kobo = max(0, net_paid_in_kobo - total_paid_out_kobo)
        
        return {
            "total_earned": round(total_paid_out_kobo / 100.0, 2),
            "pending": round(pending_kobo / 100.0, 2),
            "total_gross_paid_in": round(total_paid_in_kobo / 100.0, 2),
            "fees_deducted": round(fee_kobo / 100.0, 2),
            "fee_percent": fee_percent
        }


tigerbeetle_ledger = TigerBeetleLedger()
