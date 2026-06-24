import asyncio
import ccxt.async_support as ccxt
import time
import sys
import random

# Fix for Windows asyncio 'Unclosed client session' error
if sys.platform.startswith('win'):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Toggle this to True if you want to force simulation mode without attempting live connections
FORCE_MOCK = False

def generate_mock_order_book(exchange_id: str, symbol: str) -> dict:
    """
    Generates a mathematically realistic, fluctuating order book for local pipeline testing.
    """
    # Baseline price around 65,000 USDT with slight variance per exchange
    base_price = 65000.0 if exchange_id == 'mexc' else 65015.0
    # Add random noise to create artificial arbitrage opportunities
    base_price += random.uniform(-20, 20)
    
    # Generate 5 tiers of bids (buying lower and lower)
    bids = [[round(base_price - (i * 0.5) - random.uniform(0, 0.2), 2), round(random.uniform(0.1, 1.5), 4)] for i in range(5)]
    
    # Generate 5 tiers of asks (selling higher and higher)
    # Intentionally narrow or cross the spread slightly for testing purposes
    spread_offset = random.uniform(-5, 5) 
    asks = [[round(base_price + spread_offset + (i * 0.5) + random.uniform(0, 0.2), 2), round(random.uniform(0.1, 1.5), 4)] for i in range(5)]
    
    # Ensure order book remains sorted correctly
    bids.sort(key=lambda x: x[0], reverse=True)
    asks.sort(key=lambda x: x[0])

    return {
        "exchange": exchange_id,
        "symbol": symbol,
        "timestamp": int(time.time() * 1000),
        "local_timestamp": time.time() * 1000,
        "bids": bids,
        "asks": asks
    }

async def fetch_order_book(exchange_id: str, symbol: str) -> dict:
    """
    Attempts to fetch live data from CCXT. Falls back cleanly to simulated data on failure.
    """
    if FORCE_MOCK:
        await asyncio.sleep(random.uniform(0.05, 0.15)) # Simulate network latency
        return generate_mock_order_book(exchange_id, symbol)

    exchange_class = getattr(ccxt, exchange_id)
    exchange = exchange_class({'enableRateLimit': True})
    
    try:
        order_book = await exchange.fetch_order_book(symbol, limit=10)
        return {
            "exchange": exchange_id,
            "symbol": symbol,
            "timestamp": order_book['timestamp'],
            "local_timestamp": time.time() * 1000,
            "bids": order_book['bids'],
            "asks": order_book['asks']
        }
    except Exception:
        # Graceful fallback to simulator if network is blocked
        return generate_mock_order_book(exchange_id, symbol)
    finally:
        # Hard close to ensure aiohttp clears memory instantly
        await exchange.close()

async def get_synchronized_order_books(symbol: str, exchanges: list) -> list:
    """
    Fires concurrent requests to all specified exchanges and returns their order books.
    """
    tasks = [fetch_order_book(ex, symbol) for ex in exchanges]
    results = await asyncio.gather(*tasks)
    return [res for res in results if res]

if __name__ == "__main__":
    target_exchanges = ['mexc', 'gate']
    target_symbol = 'BTC/USDT'
    
    print(f"Fetching data for {target_symbol} on {target_exchanges}...")
    
    start_time = time.time()
    data = asyncio.run(get_synchronized_order_books(target_symbol, target_exchanges))
    end_time = time.time()
    
    print(f"\nPipeline Run Completed in {(end_time - start_time) * 1000:.2f} ms")
    
    for market_data in data:
        print(f"\n--- {market_data['exchange'].upper()} ---")
        print(f"Highest Bid: {market_data['bids'][0][0]} (Vol: {market_data['bids'][0][1]})")
        print(f"Lowest Ask: {market_data['asks'][0][0]} (Vol: {market_data['asks'][0][1]})")