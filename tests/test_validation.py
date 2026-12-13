"""Automated tests for ingestion/validation.py (Step 1.8)."""
import pytest

from validation import validate_match

PRODUCTS = ["BTC-USD", "ETH-USD", "PAXG-USD", "EURC-USDC"]

GOOD = {
    "type": "match",
    "trade_id": 1184351234,
    "product_id": "BTC-USD",
    "price": "48243.61",
    "size": "0.00000022",
    "side": "buy",
    "time": "2026-12-13T09:37:02.780114Z",
}


def test_valid_message_has_no_errors():
    assert validate_match(GOOD, PRODUCTS) == []


@pytest.mark.parametrize(
    "changes, expected_error",
    [
        ({"product_id": "DOGE-USD"}, "unexpected product_id"),
        ({"size": "-1"}, "size must be positive"),
        ({"price": "0"}, "price must be positive"),
        ({"price": "abc"}, "price is not a number"),
        ({"price": None}, "price is not a number"),
        ({"trade_id": -5}, "invalid trade_id"),
        ({"trade_id": "123"}, "invalid trade_id"),
        ({"side": "hold"}, "invalid side"),
        ({"time": "yesterday"}, "invalid time"),
    ],
)
def test_one_broken_field_gives_one_error(changes, expected_error):
    message = {**GOOD, **changes}
    errors = validate_match(message, PRODUCTS)

    assert len(errors) == 1
    assert expected_error in errors[0]


def test_missing_field_stops_early():
    message = {k: v for k, v in GOOD.items() if k != "price"}
    errors = validate_match(message, PRODUCTS)

    assert errors == ["missing fields: ['price']"]