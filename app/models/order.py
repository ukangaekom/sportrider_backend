from sqlalchemy import Column, String, Float, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class Order(Base):
    __tablename__ = "orders"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True, index=True)

    # Origin & Destination
    origin_address = Column(String(500), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lon = Column(Float, nullable=False)

    destination_address = Column(String(500), nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lon = Column(Float, nullable=False)

    # Recipient Info & Proof-of-Delivery PIN
    recipient_name = Column(String(255), nullable=False)
    recipient_phone = Column(String(50), nullable=False)
    delivery_pin = Column(String(10), nullable=True)  # 4-digit verification PIN

    # State & Financials
    # Statuses: created, matched, accepted, paid, in_transit, delivered, rejected, cancelled
    status = Column(String(50), default="created", nullable=False, index=True)
    price = Column(Float, nullable=False)
    fee_amount = Column(Float, default=0.0, nullable=False)

    # Relationships
    user = relationship("User", back_populates="orders")
    driver = relationship("Driver", back_populates="orders")
