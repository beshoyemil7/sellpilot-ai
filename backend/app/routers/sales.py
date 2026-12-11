
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from datetime import datetime, timedelta, timezone

from app.database import get_db
from app.models.order import Order
from app.services.sales_service import forecast_sales as run_sales_forecast

router = APIRouter(prefix="/sales", tags=["Sales"])


# Get Daily Sales
@router.get("/daily")
def get_daily_sales(
    days: int = Query(default=3650, ge=1, le=3650),
    db: Session = Depends(get_db)
):
    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    results = (
        db.query(
            func.date(Order.created_at).label("date"),
            func.sum(Order.total_amount).label("revenue"),
            func.count(Order.id).label("orders")
        )
        .filter(Order.created_at >= start_date)
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at))
        .all()
    )

    return [
        {
            "date": str(row.date),
            "sales": float(row.revenue or 0),
            "revenue": float(row.revenue or 0),
            "orders": row.orders
        }
        for row in results
    ]


# Get Sales Summary
@router.get("/summary")
def get_sales_summary(db: Session = Depends(get_db)):

    total_revenue = db.query(
        func.sum(Order.total_amount)
    ).scalar() or 0

    total_orders = db.query(
        func.count(Order.id)
    ).scalar() or 0

    average_order_value = (
        total_revenue / total_orders if total_orders > 0 else 0
    )

    return {
        "total_revenue": float(total_revenue),
        "total_orders": total_orders,
        "average_order_value": float(average_order_value)
    }


# Get Sales Forecast
@router.get("/forecast")
def forecast_sales_endpoint(
    days: int = Query(default=14, ge=1, le=90),
    db: Session = Depends(get_db)
):
    try:
        result = run_sales_forecast(db, days)

        forecast = result["forecast"]

        return [
            {
                "date": item["date"],
                "sales": float(item["predicted_sales"])
            }
            for item in forecast
        ]

    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Sales forecasting error: {str(e)}"
        )

@router.get("/top-states")
def get_top_states():
    return []


@router.get("/top-categories")
def get_top_categories():
    return []