"""Step 1.4 — First contact with the Coinbase WebSocket feed.

Connects, subscribes to Bitcoin trades, prints 5 raw messages, then exits.
"""
import json

from websockets.sync.client import connect

URL = "wss://ws-feed.exchange.coinbase.com"

subscribe_message = {
    "type": "subscribe",
    "product_ids": ["BTC-USD"],
    "channels": ["matches"],
}

with connect(URL) as websocket:
    websocket.send(json.dumps(subscribe_message))
    print("Subscribed. Waiting for messages...\n")

    for i in range(5):
        raw = websocket.recv()
        print(f"--- message {i + 1} ---")
        print(raw)
        print()

print("Done. Connection closed.")