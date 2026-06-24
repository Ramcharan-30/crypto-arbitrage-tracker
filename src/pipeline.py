import pandas as pd
import numpy as np

def analyze_arbitrage(order_books: list) -> dict:
    """
    Ingests synchronized order books, processes them via Pandas,
    and returns metrics if a net-profitable arbitrage opportunity exists.
    """
    if len(order_books) < 2:
        return {}

    # Define trading parameters and exchange friction models
    trade_volume = 0.5  # Target trade size in BTC
    fee_structures = {
        'mexc': {'taker_fee': 0.0010, 'withdrawal_fee': 15.0}, # 0.10% fee, $15 gas
        'gate': {'taker_fee': 0.0015, 'withdrawal_fee': 12.0}  # 0.15% fee, $12 gas
    }

    records = []
    for ob in order_books:
        records.append({
            'exchange': ob['exchange'],
            'best_bid': ob['bids'][0][0],
            'bid_vol': ob['bids'][0][1],
            'best_ask': ob['asks'][0][0],
            'ask_vol': ob['asks'][0][1],
            'timestamp': ob['local_timestamp']
        })
    
    # Load into a Pandas DataFrame for structured querying
    df = pd.DataFrame(records)

    # Cross-join the DataFrame with itself to evaluate all directional pairs
    # Pair layout: Buy on Exchange A (row) -> Sell on Exchange B (col)
    cross_pairs = df.merge(df, how='cross', suffixes=('_buy', '_sell'))
    
    # Filter out self-matching pairs (e.g., buying and selling on MEXC simultaneously)
    cross_pairs = cross_pairs[cross_pairs['exchange_buy'] != cross_pairs['exchange_sell']].copy()

    # Calculate Raw Metrics using NumPy Vectorization
    cross_pairs['raw_spread'] = cross_pairs['best_bid_sell'] - cross_pairs['best_ask_buy']
    cross_pairs['gross_profit'] = cross_pairs['raw_spread'] * trade_volume

    # Compute Fee Friction dynamically
    def calculate_net_profit(row):
        ex_buy = row['exchange_buy']
        ex_sell = row['exchange_sell']
        
        # Total cost base of purchasing asset
        buy_value = row['best_ask_buy'] * trade_volume
        sell_value = row['best_bid_sell'] * trade_volume
        
        # Calculate proportional transaction costs
        fee_buy = buy_value * fee_structures[ex_buy]['taker_fee']
        fee_sell = sell_value * fee_structures[ex_sell]['taker_fee']
        
        # Fixed pipeline network transfer fee
        gas_fee = fee_structures[ex_buy]['withdrawal_fee']
        
        total_friction = fee_buy + fee_sell + gas_fee
        return row['gross_profit'] - total_friction

    # Apply the profit calculator across the vectorized matrix
    cross_pairs['net_profit'] = cross_pairs.apply(calculate_net_profit, axis=1)

    # Sort pairs to bubble the most profitable window to the top tier
    profitable_opportunities = cross_pairs[cross_pairs['net_profit'] > 0]

    if not profitable_opportunities.empty:
        best_deal = profitable_opportunities.sort_values(by='net_profit', ascending=False).iloc[0]
        return {
            "status": "PROFITABLE",
            "buy_exchange": best_deal['exchange_buy'],
            "sell_exchange": best_deal['exchange_sell'],
            "buy_price": best_deal['best_ask_buy'],
            "sell_price": best_deal['best_bid_sell'],
            "gross_spread": round(best_deal['raw_spread'], 2),
            "net_profit": round(best_deal['net_profit'], 2),
            "timestamp": best_deal['timestamp_buy']
        }
        
    return {"status": "UNPROFITABLE", "net_profit": round(cross_pairs['net_profit'].max(), 2)}

# Integration testing block
if __name__ == "__main__":
    import asyncio
    from fetcher import get_synchronized_order_books

    async def test_pipeline():
        print("Running pipeline math check...")
        books = await get_synchronized_order_books('BTC/USDT', ['mexc', 'gate'])
        metrics = analyze_arbitrage(books)
        
        print("\n--- Pipeline Calculation Analysis ---")
        if metrics["status"] == "PROFITABLE":
            print(f" Arbitrage Opportunity Found!")
            print(f"Action: Buy on {metrics['buy_exchange'].upper()} @ {metrics['buy_price']} -> Sell on {metrics['sell_exchange'].upper()} @ {metrics['sell_price']}")
            print(f"Gross Spread: ${metrics['gross_spread']}")
            print(f"Net Profit (After Fees): ${metrics['net_profit']}")
        else:
            print(f"No Profitable Arbitrage. Best pair net outcome: ${metrics['net_profit']}")

    asyncio.run(test_pipeline())