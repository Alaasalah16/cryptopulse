# CryptoPulse

A real-time market data platform that streams live trades for **crypto, gold (PAXG) and the euro (EURC)**, detects unusual trading activity, and serves analytics through a live dashboard.

> Learning project — built phase by phase to learn data engineering.
> This project analyzes public market data only. It is not financial advice.

## Tracked markets

| Pair | Asset |
|---|---|
| BTC-USD | Bitcoin |
| ETH-USD | Ethereum |
| PAXG-USD | Gold (PAX Gold, 1 token = 1 troy ounce) |
| EURC-USDC | Euro (EURC stablecoin) |

## Planned architecture

Coinbase WebSocket → Python Bridge → Kafka → Spark Structured Streaming
→ Bronze / Silver / Gold (Parquet + PostgreSQL) → Streamlit Dashboard

## Progress

- [✓] Phase 0 — Project setup
- [ ] Phase 1 — Ingestion (WebSocket bridge)
- [ ] Phase 2 — Kafka
- [ ] Phase 3 — Spark Bronze/Silver
- [ ] Phase 4 — Gold + PostgreSQL
- [ ] Phase 5 — Dashboard

## Requirements

- Docker Desktop
- Python 3.12
- Git

## Setup

```bash
git clone https://github.com/Alaasalah16/cryptopulse.git
cd cryptopulse
copy .env.example .env
```

Then review `.env` and adjust the values if needed.
## Running the ingestion bridge

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python ingestion/coinbase_bridge.py
```

Rejected messages are saved to `data/dlq/rejected.jsonl`.

## Running the tests

```bash
pytest -v
```