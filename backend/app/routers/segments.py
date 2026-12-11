
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.customer import Customer
from app.models.customer_segment import CustomerSegment
from app.models.order import Order

router = APIRouter(prefix="/segments", tags=["Customer Segmentation"])


@router.get("/")
def get_segments(db: Session = Depends(get_db)):
    # Calculate order statistics for each customer
    order_stats = (
        db.query(
            Order.customer_id.label("customer_id"),
            func.sum(Order.total_amount).label("spent"),
            func.max(Order.created_at).label("last_order")
        )
        .group_by(Order.customer_id)
        .subquery()
    )

    rows = (
        db.query(
            CustomerSegment.cluster_id,
            CustomerSegment.segment_name,
            Customer.id,
            order_stats.c.spent,
            order_stats.c.last_order
        )
        .join(Customer, Customer.id == CustomerSegment.customer_id)
        .outerjoin(order_stats, Customer.id == order_stats.c.customer_id)
        .all()
    )

    total_customers = db.query(func.count(Customer.id)).scalar() or 0
    total_revenue = db.query(func.sum(Order.total_amount)).scalar() or 0

    grouped = {}

    now = datetime.now(timezone.utc)

    for row in rows:
        cluster_id = row.cluster_id
        name = row.segment_name or f"Cluster {cluster_id}"

        if cluster_id not in grouped:
            grouped[cluster_id] = {
                "name": name,
                "customer_ids": set(),
                "revenue": 0.0,
                "recencies": []
            }

        segment = grouped[cluster_id]
        segment["customer_ids"].add(row.id)

        spent = float(row.spent or 0)
        segment["revenue"] += spent

        if row.last_order:
            last_order = row.last_order

            if last_order.tzinfo is None:
                last_order = last_order.replace(tzinfo=timezone.utc)

            segment["recencies"].append(
                max(0, (now - last_order).days)
            )

    result = []

    for segment in grouped.values():
        customer_count = len(segment["customer_ids"])
        revenue = segment["revenue"]

        avg_recency = (
            sum(segment["recencies"]) / len(segment["recencies"])
            if segment["recencies"] else 0
        )

        avg_monetary = (
            revenue / customer_count
            if customer_count else 0
        )

        result.append({
            "name": segment["name"],
            "customers": customer_count,
            "share": round(
                customer_count / total_customers * 100, 2
            ) if total_customers else 0,
            "avgRecency": round(avg_recency, 2),
            "avgMonetary": round(avg_monetary, 2),
            "revenueShare": round(
                revenue / float(total_revenue) * 100, 2
            ) if total_revenue else 0
        })

    return {"segments": result}


@router.get("/{cluster_id}/customers")
def get_segment_customers(
    cluster_id: int,
    db: Session = Depends(get_db)
):
    results = (
        db.query(Customer)
        .join(
            CustomerSegment,
            Customer.id == CustomerSegment.customer_id
        )
        .filter(CustomerSegment.cluster_id == cluster_id)
        .all()
    )

    return results
