
from typing import Optional
from pydantic import BaseModel, Field


class PurchasePredictionRequest(BaseModel):
    customer_id: Optional[int] = None

    Recency: Optional[float] = Field(default=None, ge=0)
    Frequency: Optional[float] = Field(default=None, ge=0)
    Monetary: Optional[float] = Field(default=None, ge=0)
    AvgOrderValue: Optional[float] = Field(default=None, ge=0)
    TotalQuantity: Optional[float] = Field(default=None, ge=0)
    ProductDiversity: Optional[float] = Field(default=None, ge=0)


class PurchasePredictionResponse(BaseModel):
    probability: float
    predicted_class: int
    threshold: float
    willPurchase: bool
