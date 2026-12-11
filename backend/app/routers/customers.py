
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.customer import Customer
from app.models.order import Order
from app.models.customer_segment import CustomerSegment
from app.schemas.customer import CustomerCreate, CustomerUpdate

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("/")
def get_customers(
    limit: int = Query(default=200, ge=1, le=1000),
    q: str = "",
    db: Session = Depends(get_db)
):
    latest_orders = (
        db.query(
            Order.customer_id.label("customer_id"),
            func.count(Order.id).label("orders_count"),
            func.sum(Order.total_amount).label("spent"),
            func.max(Order.created_at).label("last_order")
        )
        .group_by(Order.customer_id)
        .subquery()
    )

    query = (
        db.query(Customer, latest_orders)
        .outerjoin(
            latest_orders,
            Customer.id == latest_orders.c.customer_id
        )
    )

    if q.strip():
        search = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Customer.name.ilike(search),
                Customer.external_id.ilike(search),
                Customer.city.ilike(search),
                Customer.state.ilike(search)
            )
        )

    rows = query.order_by(Customer.id.desc()).limit(limit).all()

    result = []
    now = datetime.now(timezone.utc)

    for customer, order_data in rows:
        last_order = order_data.last_order

        recency = None
        if last_order:
            if last_order.tzinfo is None:
                last_order = last_order.replace(tzinfo=timezone.utc)
            recency = max(0, (now - last_order).days)

        result.append({
            "id": customer.external_id or str(customer.id),
            "city": customer.city,
            "state": customer.state,
            "orders": order_data.orders_count or 0,
            "spent": float(order_data.spent or 0),
            "recency": recency
        })

    return result


@router.post("/")
def create_customer(
    customer: CustomerCreate,
    db: Session = Depends(get_db)
):
    external_id = customer.id.strip() if customer.id else None

    if external_id:
        existing = db.query(Customer).filter(
            Customer.external_id == external_id
        ).first()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Customer already exists"
            )

    new_customer = Customer(
        external_id=external_id,
        name=customer.name or external_id or "Customer",
        email=customer.email,
        phone=customer.phone,
        city=customer.city,
        state=customer.state
    )

    db.add(new_customer)

    try:
        db.commit()
        db.refresh(new_customer)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Customer already exists or email is duplicated"
        )

    return {
        "id": new_customer.external_id or str(new_customer.id),
        "city": new_customer.city,
        "state": new_customer.state,
        "orders": 0,
        "spent": 0,
        "recency": None
    }


@router.get("/{customer_id}")
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    return customer


@router.put("/{customer_id}")
def update_customer(
    customer_id: int,
    data: CustomerUpdate,
    db: Session = Depends(get_db)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(customer, key, value)

    try:
        db.commit()
        db.refresh(customer)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate customer data")

    return customer


@router.delete("/{customer_id}")
def delete_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(
        Customer.external_id == customer_id
    ).first()

    if not customer and customer_id.isdigit():
        customer = db.query(Customer).filter(
            Customer.id == int(customer_id)
        ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    has_orders = db.query(Order).filter(
        Order.customer_id == customer.id
    ).first()

    has_segment = db.query(CustomerSegment).filter(
        CustomerSegment.customer_id == customer.id
    ).first()

    if has_orders or has_segment:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete a customer linked to orders or segments"
        )

    db.delete(customer)
    db.commit()

    return {"message": "Customer deleted successfully"}
