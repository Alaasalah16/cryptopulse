"""CryptoPulse — Coinbase WebSocket bridge (Step 1.5).

Reads settings from .env, subscribes to all configured products,
and prints one line per trade. Press Ctrl+C to stop.
"""
import json
import os

from dotenv import load_dotenv
from websockets.sync.client import connect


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

    return {
        "url": url,
        "products": [p.strip() for p in products.split(",")],
        "channels": [c.strip() for c in channels.split(",")],
    }


def main():
    config = load_config()
    print(f"Connecting to {config['url']}")
    print(f"Products: {config['products']}")

    subscribe_message = {
        "type": "subscribe",
        "product_ids": config["products"],
        "channels": config["channels"],
    }

    with connect(config["url"]) as websocket:
        websocket.send(json.dumps(subscribe_message))

        while True:
            message = json.loads(websocket.recv())
            msg_type = message.get("type")

            if msg_type == "match":
                print(
                    f"{message['time'][11:19]}  "
                    f"{message['product_id']:<10} "
                    f"{message['side']:<4} "
                    f"price={message['price']:>12}  "
                    f"size={message['size']}"
                )
            elif msg_type == "subscriptions":
                print("Subscription confirmed.\n")
            elif msg_type == "error":
                print(f"ERROR from Coinbase: {message}")
                break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped by user.")