import pytest
from app.core.tigerbeetle import tigerbeetle_ledger


@pytest.mark.asyncio
async def test_tigerbeetle_double_entry_accounting():
    driver_id = 7
    order_id = 101
    amount_in_kobo = 500000  # 5,000 Naira

    # 1. Record incoming payment
    transfer_in = await tigerbeetle_ledger.record_payment_in(driver_id, amount_in_kobo, order_id)
    assert transfer_in.credit_account_id == driver_id
    assert transfer_in.amount == amount_in_kobo

    # 2. Check summary with 10% fee (500 Naira fee -> 4,500 Naira pending)
    summary_before = await tigerbeetle_ledger.get_driver_financial_summary(driver_id, fee_percent=10.0)
    assert summary_before["total_gross_paid_in"] == 5000.0
    assert summary_before["fees_deducted"] == 500.0
    assert summary_before["pending"] == 4500.0
    assert summary_before["total_earned"] == 0.0

    # 3. Process payout of 4,500 Naira (450000 kobo)
    payout_kobo = int(summary_before["pending"] * 100)
    transfer_out = await tigerbeetle_ledger.record_payout_out(driver_id, payout_kobo)
    assert transfer_out.debit_account_id == driver_id

    # 4. Check summary after payout
    summary_after = await tigerbeetle_ledger.get_driver_financial_summary(driver_id, fee_percent=10.0)
    assert summary_after["pending"] == 0.0
    assert summary_after["total_earned"] == 4500.0
