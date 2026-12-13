"""Quick manual check of the validation rules (Step 1.6).

Builds fake broken messages on purpose and checks that each one is caught.
"""
from validation import validate_match

PRODUCTS = ["BTC-USD", "ETH-USD", "PAXG-USD", "EURC-USDC"]

good = {
    "type": "match",
    "trade_id": 1184351234,
    "product_id": "BTC-USD",
    "price": "48243.61",
    "size": "0.00000022",
    "side": "buy",
    "time": "2026-12-13T09:37:02.780114Z",
}

cases = {
    "valid message": good,
    "missing price": {k: v for k, v in good.items() if k != "price"},
    "unknown product": {**good, "product_id": "DOGE-USD"},
    "negative size": {**good, "size": "-1"},
    "price not a number": {**good, "price": "abc"},
    "price is null": {**good, "price": None},
    "bad side": {**good, "side": "hold"},
    "bad time": {**good, "time": "yesterday"},
}

for name, message in cases.items():
    errors = validate_match(message, PRODUCTS)
    status = "VALID  " if not errors else "INVALID"
    print(f"{status} | {name:<20} | {errors}")