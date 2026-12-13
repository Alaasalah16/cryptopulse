"""CryptoPulse — Coinbase WebSocket bridge (Step 1.6).

Reads settings from .env, subscribes to all configured products,
validates every trade, prints valid ones, and saves rejected
messages to a local Dead Letter Queue file. Press Ctrl+C to stop.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from websockets.sync.client import connect

from validation import validate_match

DLQ_PATH = Path("data/dlq/rejected.jsonl")


def load_config():
    load_dotenv()

    url = os.getenv("COINBASE_WS_URL")
    products = os.getenv("COINBASE_PRODUCTS")
    channels = os.getenv("COINBASE_CHANNELS")

    if not url or not products or not channels:
        raise SystemExit(
            "Missing settings. Check that .env exists and contains "
            "COINBASE_WS_URL, COINBASE_PRODUCTS and COINBASE_CHANNELS."
        )

    parsed_products = [p.strip() for p in products.split(",") if p.strip()]
    parsed_channels = [c.strip() for c in channels.split(",") if c.strip()]

    if not parsed_products or not parsed_channels:
        raise SystemExit(
            "Invalid settings. COINBASE_PRODUCTS and COINBASE_CHANNELS "
            "must contain at least one non-empty value."
        )

    return {
        "url": url.strip(),
        "products": parsed_products,
        "channels": parsed_channels,
    }


def send_to_dlq(raw, reasons):
    DLQ_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "received_at": datetime.now(timezone.utc).isoformat(),
        "reasons": reasons,
        "raw": raw,
    }
    with DLQ_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def main():
    config = load_config()
    print(f"Connecting to {config['url']}")
    print(f"Products: {config['products']}")

    subscribe_message = {
        "type": "subscribe",
        "product_ids": config["products"],
        "channels": config["channels"],
    }

    stats = {"valid": 0, "rejected": 0}

    with connect(config["url"]) as websocket:
        websocket.send(json.dumps(subscribe_message))

        try:
            while True:
                raw = websocket.recv()

                try:
                    message = json.loads(raw)
                except json.JSONDecodeError as exc:
                    send_to_dlq(raw, [f"not valid JSON: {exc}"])
                    stats["rejected"] += 1
                    continue

                if not isinstance(message, dict):
                    send_to_dlq(raw, ["JSON payload is not an object"])
                    stats["rejected"] += 1
                    continue

                msg_type = message.get("type")

                if msg_type == "match":
                    errors = validate_match(message, config["products"])
                    if errors:
                        send_to_dlq(raw, errors)
                        stats["rejected"] += 1
                        print(f"REJECTED -> DLQ: {errors}")
                        continue

                    stats["valid"] += 1
                    timestamp = str(message.get("time", ""))[11:19]
                    print(
                        f"{timestamp}  "
                        f"{str(message.get('product_id', '')):<10} "
                        f"{str(message.get('side', '')):<4} "
                        f"price={str(message.get('price', '')):>12}  "
                        f"size={message.get('size')}"
                    )
                elif msg_type == "subscriptions":
                    print("Subscription confirmed.\n")
                elif msg_type == "error":
                    print(f"ERROR from Coinbase: {message}")
                    break
        finally:
            print(
                f"\nValid trades: {stats['valid']} | "
                f"Rejected: {stats['rejected']}"
            )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped by user.")