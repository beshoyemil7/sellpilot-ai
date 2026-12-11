from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime


class OrderCreate(BaseModel):
    customer_id: int
    total_amount: float = Field(ge=0)
    status: Optional[str] = "pending"
    state: Optional[str] = None
    items_count: int = Field(default=0, ge=0)


class OrderUpdate(BaseModel):
    total_amount: Optional[float] = Field(default=None, ge=0)
    status: Optional[str] = None
    state: Optional[str] = None
    items_count: Optional[int] = Field(default=None, ge=0)


class OrderResponse(BaseModel):
    id: int
    customer_id: int
    total_amount: float
    status: Optional[str] = None
    state: Optional[str] = None
    items_count: int = 0
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)