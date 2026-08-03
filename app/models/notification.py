from sqlalchemy import Column, String, Boolean, Integer
from app.core.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    recipient_role = Column(String(20), nullable=False)  # user or driver
    recipient_id = Column(Integer, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(String(1000), nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
