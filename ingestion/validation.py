"""Validation rules for Coinbase 'match' messages (Step 1.6)."""
from datetime import datetime
from decimal import Decimal, InvalidOperation

REQUIRED_FIELDS = ("trade_id", "product_id", "price", "size", "side", "time")
VALID_SIDES = {"buy", "sell"}


def validate_match(message, allowed_products):
    """Return a list of problems. An empty list means the message is valid."""
    errors = []

    missing = [field for field in REQUIRED_FIELDS if field not in message]
    if missing:
        errors.append(f"missing fields: {missing}")
        return errors

    if message["product_id"] not in allowed_products:
        errors.append(f"unexpected product_id: {message['product_id']}")

    if not isinstance(message["trade_id"], int) or message["trade_id"] <= 0:
        errors.append(f"invalid trade_id: {message['trade_id']}")

    for field in ("price", "size"):
        try:
            value = Decimal(message[field])
            if value <= 0:
                errors.append(f"{field} must be positive: {message[field]}")
        except (InvalidOperation, TypeError):
            errors.append(f"{field} is not a number: {message[field]}")

    if message["side"] not in VALID_SIDES:
        errors.append(f"invalid side: {message['side']}")

    try:
        datetime.fromisoformat(message["time"])
    except (ValueError, TypeError):
        errors.append(f"invalid time: {message['time']}")

    return errors