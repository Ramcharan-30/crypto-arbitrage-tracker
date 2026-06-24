import asyncio
import time
from src.fetcher import get_synchronized_order_books
from src.pipeline import analyze_arbitrage
from src.database import initialize_database, log_opportunity, fetch_historical_logs

async def main():
    # Initialize the persistence layer
    print("Initializing Arbitrage Tracker Database...")
    initialize_database()
    
    target_symbol = 'BTC/USDT'
    exchanges = ['mexc', 'gate']
    polling_interval = 2.0  # Pause for 2 seconds between market ticks
    
    print(f"\nStarting Core Algorithmic Loop for {target_symbol}...")
    print("Press Ctrl+C to stop tracking.\n")
    print(f"{'Time':<12} | {'Status':<12} | {'Net Profit':<12} | {'Action'}")
    print("-" * 65)
    
    while True:
        # 1. Asynchronously extract order books concurrently
        books = await get_synchronized_order_books(target_symbol, exchanges)
        
        # 2. Run the processing and evaluation pipeline
        metrics = analyze_arbitrage(books)
        
        current_time = time.strftime("%H:%M:%S", time.localtime())
        
        # 3. Handle outcomes based on profitability constraints
        if metrics.get("status") == "PROFITABLE":
            profit_str = f"+${metrics['net_profit']}"
            buy_ex = metrics['buy_exchange'].upper()
            sell_ex = metrics['sell_exchange'].upper()
            
            print(f"{current_time:<12} | \033[92m{'PROFITABLE':<12}\033[0m | {profit_str:<12} | Buy {buy_ex} -> Sell {sell_ex}")
            log_opportunity(metrics)
        else:
            profit_str = f"${metrics['net_profit']}"
            print(f"{current_time:<12} | \033[91m{'NO_PROFIT':<12}\033[0m | {profit_str:<12} | Spread too narrow after fees")
        
        # Throttle the loop to prevent unintentional local resource consumption
        await asyncio.sleep(polling_interval)

if __name__ == "__main__":
    # Wrap the entire async execution context to catch Ctrl+C cleanly
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nStopping Arbitrage Tracker...")
        logs = fetch_historical_logs()
        print(f"Tracking session terminated. Total opportunities stored in database: {len(logs)}")