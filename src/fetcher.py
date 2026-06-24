import asyncio
import ccxt.async_support as ccxt
import time

async def fetch_order_book(exchange_id: str, symbol: str) -> dict:
    """
    Asynchronously fetches the order book for a given symbol from a specific exchange.
    """
    # Dynamically initialize the exchange class from CCXT
    exchange_class = getattr(ccxt, exchange_id)
    exchange = exchange_class({
        'enableRateLimit': True,  # Respects the exchange's rate limits automatically
    })
    
    try:
        # Fetch the order book depth (limit to top 10 bids/asks for efficiency)
        order_book = await exchange.fetch_order_book(symbol, limit=10)
        
        # Structure the extracted data uniformly
        return {
            "exchange": exchange_id,
            "symbol": symbol,
            "timestamp": order_book['timestamp'],  # Exchange-provided timestamp (ms)
            "local_timestamp": time.time() * 1000, # System timestamp for latency tracking
            "bids": order_book['bids'],            # [[price, volume], ...]
            "asks": order_book['asks']             # [[price, volume], ...]
        }
    except Exception as e:
        print(f"Error fetching data from {exchange_id}: {e}")
        return {}
    finally:
        # Always close the HTTP session to prevent memory leaks
        await exchange.close()

async def get_synchronized_order_books(symbol: str, exchanges: list) -> list:
    """
    Fires concurrent requests to all specified exchanges and returns their order books.
    """
    # Create a list of asynchronous tasks
    tasks = [fetch_order_book(ex, symbol) for ex in exchanges]
    
    # Run tasks concurrently and gather results when all are completed
    results = await asyncio.gather(*tasks)
    
    # Filter out empty results from failed requests
    return [res for res in results if res]

# Self-contained testing block
if __name__ == "__main__":
    # Target common exchanges and a highly liquid pair
    target_exchanges = ['binance', 'kraken']
    target_symbol = 'BTC/USDT'
    
    print(f"Testing asynchronous fetch for {target_symbol} on {target_exchanges}...")
    
    # Run the async loop
    start_time = time.time()
    data = asyncio.run(get_synchronized_order_books(target_symbol, target_exchanges))
    end_time = time.time()
    
    print(f"\nFetch completed in {(end_time - start_time) * 1000:.2f} ms")
    for market_data in data:
        print(f"\n--- {market_data['exchange'].upper()} ---")
        print(f"Highest Bid: {market_data['bids'][0][0]} (Vol: {market_data['bids'][0][1]})")
        print(f"Lowest Ask: {market_data['asks'][0][0]} (Vol: {market_data['asks'][0][1]})")