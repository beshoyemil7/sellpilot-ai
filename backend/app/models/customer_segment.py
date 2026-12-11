from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.database import Base


class CustomerSegment(Base):
    __tablename__ = "customer_segments"

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        primary_key=True
    )

    cluster_id = Column(Integer, nullable=False)

    segment_name = Column(String(100), nullable=True)

    assigned_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )