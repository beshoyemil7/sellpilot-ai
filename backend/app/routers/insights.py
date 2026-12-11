
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.order import Order
from app.models.customer import Customer

router = APIRouter(prefix="/insights", tags=["Insights"])


@router.get("/")
def get_insights(db: Session = Depends(get_db)):

    # Basic sales statistics
    total_revenue = db.query(
        func.sum(Order.total_amount)
    ).scalar() or 0

    total_orders = db.query(
        func.count(Order.id)
    ).scalar() or 0

    average_order_value = (
        total_revenue / total_orders
        if total_orders > 0 else 0
    )

    # Pending orders
    pending_orders = db.query(
        func.count(Order.id)
    ).filter(
        Order.status == "pending"
    ).scalar() or 0

    # Top spending customer
    top_customer = (
        db.query(
            Customer.id,
            Customer.name,
            func.sum(Order.total_amount).label("total_spent")
        )
        .join(Order, Customer.id == Order.customer_id)
        .group_by(Customer.id, Customer.name)
        .order_by(func.sum(Order.total_amount).desc())
        .first()
    )

    # Frontend insights cards
    items = []

    if total_orders > 0:
        items.append({
            "title": "Sales Overview",
            "text": f"Total revenue from {total_orders} recorded orders is {float(total_revenue):.2f}.",
            "tone": "neutral"
        })

        items.append({
            "title": "Average Order Value",
            "text": f"Average revenue per order is {float(average_order_value):.2f}.",
            "tone": "neutral"
        })

        items.append({
            "title": "Pending Orders",
            "text": f"There are {pending_orders} orders currently pending.",
            "tone": "warning" if pending_orders > 0 else "neutral"
        })

    if top_customer:
        items.append({
            "title": "Top Spending Customer",
            "text": f"{top_customer.name} has spent {float(top_customer.total_spent):.2f}.",
            "tone": "good"
        })

    # Keep the original response fields for compatibility
    insights = []

    if total_orders > 0:
        insights.extend([
            {
                "type": "sales",
                "title": "Sales Overview",
                "description": "Total revenue generated from recorded orders.",
                "value": float(total_revenue)
            },
            {
                "type": "average_order",
                "title": "Average Order Value",
                "description": "Average revenue generated per order.",
                "value": float(average_order_value)
            },
            {
                "type": "orders",
                "title": "Pending Orders",
                "description": "Number of orders currently marked as pending.",
                "value": pending_orders
            }
        ])

    if top_customer:
        insights.append({
            "type": "top_customer",
            "title": "Top Spending Customer",
            "description": top_customer.name,
            "value": float(top_customer.total_spent)
        })

    return {
        "total_orders": total_orders,
        "total_revenue": float(total_revenue),
        "insights": insights,
        "items": items
    }
