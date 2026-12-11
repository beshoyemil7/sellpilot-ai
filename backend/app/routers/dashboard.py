
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.customer import Customer
from app.models.order import Order

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):

    total_customers = db.query(
        func.count(Customer.id)
    ).scalar() or 0

    total_orders = db.query(
        func.count(Order.id)
    ).scalar() or 0

    total_sales = db.query(
        func.sum(Order.total_amount)
    ).scalar() or 0

    average_order = (
        total_sales / total_orders if total_orders else 0
    )

    repeat_customers = (
        db.query(Order.customer_id)
        .filter(Order.customer_id.isnot(None))
        .group_by(Order.customer_id)
        .having(func.count(Order.id) > 1)
        .count()
    )

    repeat_rate = (
        repeat_customers / total_customers * 100
        if total_customers else 0
    )

    return {
        "totalSales": float(total_sales),
        "orders": total_orders,
        "customers": total_customers,
        "avgOrder": float(average_order),
        "repeatRate": round(repeat_rate, 2)
    }
