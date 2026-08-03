from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.api.deps import get_current_driver
from app.models.driver import Driver
from app.models.order import Order
from app.schemas.driver import (
    DriverResponse,
    DriverVerificationRequest,
    DriverBankSetupRequest,
    DriverLocationPing,
    DriverStatusToggleRequest,
    DriverDashboardResponse
)
from app.schemas.order import OrderResponse
from app.services.location_service import location_service
from app.services.ledger_service import ledger_service

router = APIRouter(prefix="/drivers", tags=["Drivers"])


@router.get("/me", response_model=DriverResponse)
async def get_driver_profile(current_driver: Driver = Depends(get_current_driver)):
    """Get driver profile."""
    return current_driver


@router.post("/status", response_model=DriverResponse)
async def toggle_driver_status(
    req: DriverStatusToggleRequest,
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """Toggle driver online/offline status."""
    return await location_service.toggle_driver_status(db, driver_id=current_driver.id, is_online=req.is_online)


@router.post("/verify-details", response_model=DriverResponse)
async def verify_driver_details(
    req: DriverVerificationRequest,
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """
    Driver verification with NIN/Driver's License/Voter's Card,
    Vehicle Plate, Vehicle Type, Vehicle Color, State Location.
    """
    current_driver.identity_document = req.identity_document
    current_driver.vehicle_plate = req.vehicle_plate
    current_driver.vehicle_type = req.vehicle_type
    current_driver.vehicle_color = req.vehicle_color
    current_driver.state_location = req.state_location
    current_driver.is_verified = True
    await db.commit()
    await db.refresh(current_driver)
    return current_driver


@router.post("/bank-setup", response_model=DriverResponse)
async def setup_driver_bank_account(
    req: DriverBankSetupRequest,
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """
    Set driver bank account details.
    Requirement: Name must match registration name.
    """
    if req.bank_account_name.strip().lower() != current_driver.full_name.strip().lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Bank account name '{req.bank_account_name}' does not match registered driver name '{current_driver.full_name}'."
        )

    current_driver.bank_account_name = req.bank_account_name
    current_driver.bank_name = req.bank_name
    current_driver.bank_account_number = req.bank_account_number
    await db.commit()
    await db.refresh(current_driver)
    return current_driver


@router.post("/location-ping", response_model=DriverResponse)
async def update_location_ping(
    req: DriverLocationPing,
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """Update driver's active latitude and longitude."""
    return await location_service.update_driver_location(
        db, driver_id=current_driver.id, lat=req.latitude, lon=req.longitude
    )


@router.get("/dashboard", response_model=DriverDashboardResponse)
async def get_driver_dashboard(
    current_driver: Driver = Depends(get_current_driver),
    db: AsyncSession = Depends(get_db)
):
    """
    Driver Dashboard:
    1. Total delivered orders.
    2. Pending and accepted orders.
    3. Rejected orders.
    4. Driver's operating location (state).
    5. Financial metrics (Total Earned, Pending, Fees percent) via TigerBeetle.
    """
    stmt = select(Order).where(Order.driver_id == current_driver.id)
    res = await db.execute(stmt)
    all_orders = res.scalars().all()

    delivered_orders = [o for o in all_orders if o.status == "delivered"]
    pending_orders = [o for o in all_orders if o.status in ["matched", "paid"]]
    accepted_orders = [o for o in all_orders if o.status in ["accepted", "in_transit"]]
    rejected_orders = [o for o in all_orders if o.status == "rejected"]

    fin_summary = await ledger_service.get_driver_financial_summary(db, current_driver.id)

    return DriverDashboardResponse(
        driver_id=current_driver.id,
        operating_state=current_driver.state_location,
        total_delivered_orders=len(delivered_orders),
        pending_orders=[OrderResponse.model_validate(o) for o in pending_orders],
        accepted_orders=[OrderResponse.model_validate(o) for o in accepted_orders],
        rejected_orders=[OrderResponse.model_validate(o) for o in rejected_orders],
        financial_summary=fin_summary
    )
