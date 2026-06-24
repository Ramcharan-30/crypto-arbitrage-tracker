import sqlite3
import os

DB_PATH = "arbitrage_log.db"

def initialize_database():
    """
    Initializes the SQLite database and creates the logs table if it doesn't exist.
    """
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    
    # Create table schema for structured arbitrage metrics
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS arbitrage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp REAL,
            buy_exchange TEXT,
            sell_exchange TEXT,
            buy_price REAL,
            sell_price REAL,
            gross_spread REAL,
            net_profit REAL
        )
    """)
    
    connection.commit()
    connection.close()

def log_opportunity(opportunity: dict):
    """
    Inserts a detected profitable arbitrage opportunity into the ledger.
    """
    if not opportunity or opportunity.get("status") != "PROFITABLE":
        return

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    
    cursor.execute("""
        INSERT INTO arbitrage_logs (
            timestamp, buy_exchange, sell_exchange, buy_price, sell_price, gross_spread, net_profit
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        opportunity["timestamp"],
        opportunity["buy_exchange"],
        opportunity["sell_exchange"],
        opportunity["buy_price"],
        opportunity["sell_price"],
        opportunity["gross_spread"],
        opportunity["net_profit"]
    ))
    
    connection.commit()
    connection.close()
    print(f" -> Successfully logged profitable opportunity to database: +${opportunity['net_profit']}")

def fetch_historical_logs():
    """
    Helper function to inspect logged opportunities.
    """
    if not os.path.exists(DB_PATH):
        return []
        
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    cursor.execute("SELECT * FROM arbitrage_logs ORDER BY id DESC")
    rows = cursor.fetchall()
    connection.close()
    return rows

if __name__ == "__main__":
    print("Initializing test database...")
    initialize_database()
    
    # Mock a profitable event to test insertion
    mock_opportunity = {
        "status": "PROFITABLE",
        "timestamp": 1710000000000.0,
        "buy_exchange": "mexc",
        "sell_exchange": "gate",
        "buy_price": 64500.0,
        "sell_price": 64900.0,
        "gross_spread": 400.0,
        "net_profit": 124.50
    }
    
    log_opportunity(mock_opportunity)
    logs = fetch_historical_logs()
    print(f"Current recorded logs count: {len(logs)}")