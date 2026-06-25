import streamlit as st
import asyncio
import time
import pandas as pd
import plotly.graph_objects as go
from src.fetcher import get_synchronized_order_books
from src.pipeline import analyze_arbitrage
from src.database import initialize_database, fetch_historical_logs

# Configure the web page layout
st.set_page_config(page_title="Arbitrage Tracker", layout="wide", page_icon="📈")

# Ensure database is ready
initialize_database()

# Sidebar Controls
st.sidebar.header("⚙️ Pipeline Controls")
target_symbol = st.sidebar.selectbox("Target Asset Pair", ['BTC/USDT'])
exchanges = ['mexc', 'gate']
refresh_rate = st.sidebar.slider("Refresh Rate (seconds)", 1, 5, 2)
run_pipeline = st.sidebar.checkbox("🟢 Start Live Tracking", value=False)

st.title("📈 Quantitative Arbitrage Dashboard")
st.markdown("Real-time order book synchronization and net-profit spread analysis.")

# Create UI placeholders that we will overwrite in a loop
col1, col2, col3 = st.columns(3)
metric_status = col1.empty()
metric_profit = col2.empty()
metric_spread = col3.empty()

st.markdown("---")
chart_placeholder = st.empty()
st.markdown("---")
st.subheader("🗄️ Execution Ledger (Persisted SQLite Logs)")
log_placeholder = st.empty()

def render_spread_chart(best_bid, best_ask):
    """Generates a visual comparison of the actionable spread."""
    fig = go.Figure(data=[
        go.Bar(name='Highest Bid (Sell Here)', x=['Price'], y=[best_bid], marker_color='#ef4444'),
        go.Bar(name='Lowest Ask (Buy Here)', x=['Price'], y=[best_ask], marker_color='#22c55e')
    ])
    fig.update_layout(barmode='group', title="Current Spread Dynamics", yaxis_range=[min(best_bid, best_ask) - 50, max(best_bid, best_ask) + 50])
    return fig

# Core Live Loop
if run_pipeline:
    while run_pipeline:
        # Fetch and process data safely synchronously within Streamlit
        books = asyncio.run(get_synchronized_order_books(target_symbol, exchanges))
        metrics = analyze_arbitrage(books)
        
        if metrics:
            # Update Top Metrics
            is_profitable = metrics.get("status") == "PROFITABLE"
            status_color = "green" if is_profitable else "red"
            
            metric_status.metric(label="Actionable Status", value=metrics.get("status", "EVALUATING"))
            metric_profit.metric(label="Net Profit (After Fees)", value=f"${metrics.get('net_profit', 0.0)}")
            
            if is_profitable:
                metric_spread.metric(label="Gross Spread", value=f"${metrics.get('gross_spread', 0.0)}")
                chart = render_spread_chart(metrics['sell_price'], metrics['buy_price'])
                chart_placeholder.plotly_chart(chart, use_container_width=True)
            else:
                metric_spread.metric(label="Gross Spread", value="N/A (Friction Too High)")
                chart_placeholder.info("Waiting for actionable spread...")

        # Update Historical Table
        logs = fetch_historical_logs()
        if logs:
            df = pd.DataFrame(logs, columns=['ID', 'Timestamp', 'Buy Ex.', 'Sell Ex.', 'Buy Price', 'Sell Price', 'Gross', 'Net Profit'])
            # Convert timestamp to human-readable
            df['Timestamp'] = pd.to_datetime(df['Timestamp'], unit='ms').dt.strftime('%H:%M:%S')
            log_placeholder.dataframe(df.head(10), use_container_width=True)
            
        time.sleep(refresh_rate)
        st.rerun() # Forces the UI to update
else:
    st.info("👈 Check 'Start Live Tracking' in the sidebar to initiate the data pipeline.")
    
    # Still show historical data even if paused
    logs = fetch_historical_logs()
    if logs:
        df = pd.DataFrame(logs, columns=['ID', 'Timestamp', 'Buy Ex.', 'Sell Ex.', 'Buy Price', 'Sell Price', 'Gross', 'Net Profit'])
        df['Timestamp'] = pd.to_datetime(df['Timestamp'], unit='ms').dt.strftime('%H:%M:%S')
        log_placeholder.dataframe(df.head(10), use_container_width=True)