from sqlalchemy import Column, String, Boolean, Float
from sqlalchemy.orm import relationship
from app.core.database import Base


class Driver(Base):
    __tablename__ = "drivers"

    first_name = Column(String(255), nullable=False)
    last_name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    phone_number = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)

    # Vehicle & Identity Verification Fields
    identity_document = Column(String(100), nullable=True)  # NIN / Driver's License / Voter's Card
    vehicle_plate = Column(String(50), nullable=True)
    vehicle_type = Column(String(50), nullable=True)        # Tricycle, Car, Motorcycle
    vehicle_color = Column(String(50), nullable=True)
    state_location = Column(String(100), nullable=True)      # Operating State Location

    # Bank Account Details
    bank_account_name = Column(String(255), nullable=True)
    bank_name = Column(String(100), nullable=True)
    bank_account_number = Column(String(50), nullable=True)

    # Operating & Financial Fields
    fee_percentage = Column(Float, default=10.0, nullable=False)
    total_earned = Column(Float, default=0.0, nullable=False)
    pending_payout = Column(Float, default=0.0, nullable=False)
    
    # Real-Time Operational State
    is_online = Column(Boolean, default=False, nullable=False)
    is_on_delivery = Column(Boolean, default=False, nullable=False)

    # Real-Time Location
    current_lat = Column(Float, nullable=True)
    current_lon = Column(Float, nullable=True)

    orders = relationship("Order", back_populates="driver")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

