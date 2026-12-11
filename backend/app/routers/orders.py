
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, cast, String, func
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.order import Order
from app.models.customer import Customer
from app.schemas.order import OrderCreate, OrderUpdate

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("/")
def get_orders(
    limit: int = Query(default=200, ge=1, le=1000),
    q: str = "",
    state: str = "",
    db: Session = Depends(get_db)
):
    query = (
        db.query(Order, Customer)
        .join(Customer, Order.customer_id == Customer.id)
    )

    if q.strip():
        search = f"%{q.strip()}%"
        query = query.filter(
            or_(
                cast(Order.id, String).ilike(search),
                Customer.external_id.ilike(search),
                Customer.name.ilike(search)
            )
        )

    if state.strip():
        query = query.filter(
            func.upper(func.coalesce(Order.state, Customer.state)) ==
            state.strip().upper()
        )

    rows = (
        query.order_by(Order.created_at.desc(), Order.id.desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "id": str(order.id),
            "date": order.created_at.isoformat() if order.created_at else None,
            "customer": customer.external_id or str(customer.id),
            "state": order.state or customer.state,
            "items": order.items_count or 0,
            "total": float(order.total_amount or 0),
            "status": order.status
        }
        for order, customer in rows
    ]


@router.post("/")
def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    new_order = Order(
        customer_id=order.customer_id,
        total_amount=order.total_amount,
        status=order.status or "pending",
        state=order.state,
        items_count=order.items_count
    )

    db.add(new_order)

    try:
        db.commit()
        db.refresh(new_order)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Invalid order data")

    return new_order


@router.get("/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return order


@router.put("/{order_id}")
def update_order(
    order_id: int,
    data: OrderUpdate,
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(order, key, value)

    try:
        db.commit()
        db.refresh(order)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Invalid order data")

    return order


@router.delete("/{order_id}")
def delete_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    db.delete(order)
    db.commit()

    return {"message": "Order deleted successfully"}
