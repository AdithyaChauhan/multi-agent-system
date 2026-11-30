"""What matters about an order today, computed in code (Phase 6, cause 4 and 5).

One list of statuses, so "in transit" (orders table), "In Transit" (carrier) and `in_transit` (code)
are the same thing. Every order reply carries the order's key date and what can be done now, from the
order's own dates and the one clock (`app.core.clock`), never from text the model wrote.
"""

from datetime import date, timedelta

from app.core.clock import day_text, today

RETURN_DAYS = 30
STATUSES = ("processing", "shipped", "in_transit", "out_for_delivery", "delivered", "cancelled")
ALIASES = {"canceled": "cancelled"}
ON_ITS_WAY = {"shipped", "in_transit", "out_for_delivery"}
NOT_ARRIVED = {"processing"} | ON_ITS_WAY


def status_key(status) -> str:
    """'In Transit', 'in transit' and 'in-transit' all become 'in_transit'; unknown words pass through."""
    key = (status or "").strip().lower().replace("-", " ").replace(" ", "_")
    return ALIASES.get(key, key)


def return_window(order: dict, on: date | None = None) -> dict | None:
    """For a delivered order with a delivery date: the last day to return it, and the days left."""
    delivered = order.get("delivered_at")
    if status_key(order.get("status")) != "delivered" or not delivered:
        return None
    until = delivered + timedelta(days=RETURN_DAYS)
    return {"delivered": delivered, "until": until, "days_left": (until - (on or today())).days}


def is_late(order: dict, on: date | None = None) -> bool:
    expected = order.get("expected_at")
    return status_key(order.get("status")) in ON_ITS_WAY and bool(expected) and expected < (on or today())


def return_sentence(window: dict) -> str:
    """'It can be returned until 18 Dec 2026 (20 days left).', or that the window has closed."""
    left = window["days_left"]
    if left < 0:
        return f"The {RETURN_DAYS}-day return window closed on {day_text(window['until'])}."
    days = "today is the last day" if left == 0 else f"{left} day{'s' if left != 1 else ''} left"
    return f"It can be returned until {day_text(window['until'])} ({days})."


def arrival_sentence(order: dict, on: date | None = None) -> str:
    """For an order on its way: when it's expected, and whether that date has passed ('' if unknown)."""
    expected = order.get("expected_at")
    if status_key(order.get("status")) not in ON_ITS_WAY or not expected:
        return ""
    if is_late(order, on):
        return f"It was expected by {day_text(expected)}, so it's late."
    return f"It's expected by {day_text(expected)}."


def date_line(order: dict, on: date | None = None) -> str:
    """The key date of an order and what it allows now, after a sentence naming the order ('' if unknown)."""
    key = status_key(order.get("status"))
    window = return_window(order, on)
    if window:
        return f"It was delivered on {day_text(window['delivered'])}. {return_sentence(window)}"
    if key in ON_ITS_WAY:
        return arrival_sentence(order, on)
    if key == "processing":
        ordered = order.get("ordered_at")
        placed = f"It was ordered on {day_text(ordered)}. " if ordered else ""
        return f"{placed}It hasn't shipped yet, so it can still be cancelled."
    return ""
