from typing import List, Optional

from app.core.clock import local_date
from app.core.logger import get_logger, get_request_id
from app.db.database import SessionLocal
from app.models.order import Order

logger = get_logger("app.tools.order_tools")


def order_dates(order: Order) -> dict:
    """The order's dates in India: placed, delivered, expected (None when not known)."""
    return {
        "ordered_at": local_date(order.created_at),
        "delivered_at": local_date(order.delivered_at),
        "expected_at": local_date(order.expected_at),
    }


def fetch_order_from_db(order_id: str, user_id: str) -> Optional[dict]:
    """
    Fetch an order from the DB, filtered by BOTH order_id AND user_id.
    Returns the order as a dict, or None if not found.
    """
    db = SessionLocal()

    try:
        order = db.query(Order).filter(Order.order_id == order_id, Order.user_id == user_id).first()

        if not order:
            logger.info(f"request_id={get_request_id()} | Order not found | order_id={order_id} | user_id={user_id}")
            return None

        logger.info(f"request_id={get_request_id()} | Order fetched | order_id={order_id}")
        return {
            "order_id": order.order_id,
            "user_id": order.user_id,
            "product_name": order.product_name,
            "status": order.status,
            "carrier": order.carrier,
            "tracking_id": order.tracking_id,
            **order_dates(order),
        }

    finally:
        db.close()


def fetch_user_orders(user_id: str) -> List[dict]:
    """Fetch all orders for a given user"""
    db = SessionLocal()
    try:
        # Newest first; id breaks ties, or Postgres returns tied rows in storage order, which
        # shifts after updates (it changed the router prompt between CI runs on 2026-11-24).
        orders = (
            db.query(Order).filter(Order.user_id == user_id).order_by(Order.created_at.desc(), Order.id.desc()).all()
        )

        return [
            {
                "order_id": o.order_id,
                "product_name": o.product_name,
                "status": o.status,
                "tracking_id": o.tracking_id,
                "created_at": o.created_at.isoformat() if o.created_at else None,
                **order_dates(o),
            }
            for o in orders
        ]

    finally:
        db.close()


def cancel_order_in_db(order_id: str, user_id: str) -> bool:
    """
    Set an order's status to 'cancelled'. Only succeeds for orders in 'processing' status
    that belong to the given user. Returns True on success, False otherwise.
    """
    db = SessionLocal()
    try:
        order = (
            db.query(Order)
            .filter(Order.order_id == order_id, Order.user_id == user_id, Order.status == "processing")
            .first()
        )
        if not order:
            logger.info(
                f"request_id={get_request_id()} | Cancel failed — not found or not cancellable"
                f" | order_id={order_id} | user_id={user_id}"
            )
            return False
        order.status = "cancelled"
        db.commit()
        logger.info(f"request_id={get_request_id()} | Order cancelled | order_id={order_id}")
        return True
    finally:
        db.close()
