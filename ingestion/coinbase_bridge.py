"""CryptoPulse — Coinbase WebSocket bridge (Step 1.7).

Reads settings from .env, subscribes to all configured products,
validates every trade, saves rejected messages to a local Dead Letter
Queue, and reconnects automatically with exponential backoff.
Press Ctrl+C to stop.
"""
import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from websockets.exceptions import WebSocketException
from websockets.sync.client import connect

from validation import validate_match

DLQ_PATH = Path("data/dlq/rejected.jsonl")

RECV_TIMEOUT_SECONDS = 30
INITIAL_BACKOFF_SECONDS = 1
MAX_BACKOFF_SECONDS = 60
STABLE_SESSION_SECONDS = 60


class FatalError(Exception):
    """An error that retrying will not fix (for example, a bad product id)."""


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


def print_trade(message):
    print(
        f"{message['time'][11:19]}  "
        f"{message['product_id']:<10} "
        f"{message['side']:<4} "
        f"price={message['price']:>12}  "
        f"size={message['size']}"
    )


def handle_message(raw, config, stats):
    try:
        message = json.loads(raw)
    except json.JSONDecodeError as exc:
        send_to_dlq(raw, [f"not valid JSON: {exc}"])
        stats["rejected"] += 1
        return

    if not isinstance(message, dict):
        send_to_dlq(raw, ["JSON payload is not an object"])
        stats["rejected"] += 1
        return

    msg_type = message.get("type")

    if msg_type == "match":
        errors = validate_match(message, config["products"])
        if errors:
            send_to_dlq(raw, errors)
            stats["rejected"] += 1
            print(f"REJECTED -> DLQ: {errors}")
            return
        stats["valid"] += 1
        print_trade(message)
    elif msg_type == "subscriptions":
        print("Subscription confirmed.\n")
    elif msg_type == "error":
        raise FatalError(f"Coinbase rejected the request: {message}")


def run_session(config, stats):
    """Open one connection and process messages until it breaks."""
    subscribe_message = {
        "type": "subscribe",
        "product_ids": config["products"],
        "channels": config["channels"],
    }

    print(f"Connecting to {config['url']} ...")
    with connect(config["url"], open_timeout=10) as websocket:
        websocket.send(json.dumps(subscribe_message))
        while True:
            raw = websocket.recv(timeout=RECV_TIMEOUT_SECONDS)
            handle_message(raw, config, stats)


def main():
    config = load_config()
    print(f"Products: {config['products']}")

    stats = {"valid": 0, "rejected": 0, "reconnects": 0}
    backoff = INITIAL_BACKOFF_SECONDS

    try:
        while True:
            started = time.monotonic()
            try:
                run_session(config, stats)
            except (WebSocketException, OSError) as exc:
                if time.monotonic() - started > STABLE_SESSION_SECONDS:
                    backoff = INITIAL_BACKOFF_SECONDS

                wait = backoff + random.uniform(0, 1)
                stats["reconnects"] += 1
                print(
                    f"\nConnection lost ({type(exc).__name__}: {exc}). "
                    f"Reconnecting in {wait:.1f}s "
                    f"(attempt {stats['reconnects']})..."
                )
                time.sleep(wait)
                backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)
    except FatalError as exc:
        print(f"\nFATAL: {exc}")
    finally:
        print(
            f"\nValid trades: {stats['valid']} | "
            f"Rejected: {stats['rejected']} | "
            f"Reconnects: {stats['reconnects']}"
        )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped by user.")