from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)

    # ID used by the frontend
    external_id = Column(String(64), unique=True, index=True, nullable=True)

    name = Column(String(100), nullable=False)

    email = Column(String(150), unique=True, index=True, nullable=True)

    phone = Column(String(20), nullable=True)

    city = Column(String(100), nullable=True)

    state = Column(String(2), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )