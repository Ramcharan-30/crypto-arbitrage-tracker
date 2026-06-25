# 📈 Quantitative Crypto Arbitrage Dashboard

A full-stack, asynchronous financial data application designed to ingest real-time order book data across multiple cryptocurrency exchanges, calculate risk-free spatial arbitrage spreads, and visualize live market inefficiencies through an interactive web interface.

![Python](https://img.shields.io/badge/Python-3.x-blue?style=flat-square&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=flat-square&logo=streamlit)
![Pandas](https://img.shields.io/badge/Pandas-Data_Pipeline-150458?style=flat-square&logo=pandas)

## 🚀 Project Overview

In quantitative finance, spatial arbitrage exploits transient price discrepancies across separated markets. This application continuously parses market depth, calculates bid-ask spreads, and evaluates net profitability by dynamically applying exchange-specific taker fees and network gas constraints.

Instead of a standard terminal output, this project wraps the high-frequency asynchronous backend inside a **Streamlit web dashboard**, allowing users to visually track spreads, monitor real-time charts, and query a persistent database of historical opportunities.

### Key Technical Features
* **Asynchronous Data Ingestion:** Utilizes `asyncio` and `ccxt` to fire concurrent REST API requests to multiple exchanges, minimizing network round-trip latency.
* **Vectorized Processing:** Leverages `pandas` and `numpy` to evaluate hundreds of potential market pairs simultaneously using matrix operations.
* **Interactive Web UI:** Built with `Streamlit` and `Plotly` to render live data tables, metric cards, and dynamic bar charts reflecting immediate market depth.
* **Simulation Engine (TDD):** Includes a decoupled mock data generator that mimics live order books, enabling local testing and bypassing regional API restrictions.
* **Persistent Telemetry:** Automatically writes profitable trigger states (`net_profit > 0`) to a local SQLite database for backtesting.

---

## 🛠️ Technology Stack
* **Frontend & Server:** Streamlit, Plotly
* **Data Processing Pipeline:** Pandas, NumPy
* **Asynchronous Engine:** Python `asyncio`, `aiohttp`
* **Exchange API Aggregation:** CCXT
* **Database:** SQLite3

---

## ⚙️ System Architecture

```mermaid
graph LR
    A[Exchange APIs] -->|Async Requests| B(Fetcher Module)
    B -->|Structured JSON| C(Pandas Pipeline)
    C -->|Friction Calc| D{Net Profitable?}
    D -- Yes --> E[(SQLite Ledger)]
    D -- No --> F[Log Status]
    E -.-> G((Streamlit UI))
    F -.-> G

