import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import date, timedelta

# --- Configuration ---
# Use the full width of the browser
st.set_page_config(
    page_title="Stock Data Viewer",
    layout="wide",
    initial_sidebar_state="expanded"
)

# List of stock tickers to display
DEFAULT_TICKERS = ["AAPL", "MSFT", "GOOGL", "RELI.NS"]

st.title("📊 Simple Stock Data Dashboard")
st.markdown("---")

# --- Sidebar for Ticker Selection ---
selected_tickers = st.sidebar.multiselect(
    "Select Stock Tickers:",
    options=DEFAULT_TICKERS + ["TSLA", "AMZN", "HDFCBANK.NS", "TATAMOTORS.NS"], # Add more options
    default=DEFAULT_TICKERS
)

# --- Data Fetching Function ---
# Streamlit's cache ensures data is only fetched once per day, speeding up the app
@st.cache_data
def fetch_stock_data(ticker_list):
    """Fetches key data and 30-day historical data for a list of tickers."""
    
    # Define time frame for historical data (e.g., last 30 days)
    end_date = date.today()
    start_date = end_date - timedelta(days=30)
    
    data_dict = {}
    
    for ticker in ticker_list:
        try:
            # Fetch the Ticker object
            stock = yf.Ticker(ticker)
            
            # 1. Fetch historical data for the chart
            history = stock.history(start=start_date, end=end_date)
            
            # 2. Fetch current quote/info for metrics
            info = stock.info
            
            # Extract key metrics
            current_price = info.get('currentPrice')
            previous_close = info.get('previousClose')
            
            if current_price and previous_close:
                daily_change = current_price - previous_close
                percent_change = (daily_change / previous_close) * 100
            else:
                daily_change = 0
                percent_change = 0
                
            data_dict[ticker] = {
                "name": info.get('longName', ticker),
                "current_price": current_price,
                "daily_change": daily_change,
                "percent_change": percent_change,
                "history": history.rename(columns={'Close': f'{ticker} Close'}) # Rename for potential multi-line chart
            }
            
        except Exception as e:
            # Handle cases where ticker might be invalid
            st.warning(f"Could not fetch data for {ticker}. Check the ticker symbol.")
            
    return data_dict

# --- Main Application Logic ---
if selected_tickers:
    stock_data = fetch_stock_data(selected_tickers)
    
    # Create columns to display the metrics side-by-side
    num_cols = min(len(selected_tickers), 4) # Max 4 columns
    
    # Ensure we only try to create columns if there is valid data
    valid_data_keys = [t for t in selected_tickers if stock_data.get(t)]
    
    if valid_data_keys:
        cols = st.columns(num_cols)
        
        for i, ticker in enumerate(valid_data_keys):
            data = stock_data[ticker]
            
            with cols[i % num_cols]:
                # --- Display Key Metrics ---
                st.subheader(f"🏷️ {ticker}")
                
                # Format change with color
                change_str = f"{data['daily_change']:.2f} ({data['percent_change']:.2f}%)"
                # Delta color is "inverse" for red on negative, "normal" for green on positive
                delta_color = "inverse" if data['daily_change'] < 0 else "normal"

                st.metric(
                    label=f"Current Price ({data['name']})",
                    value=f"${data['current_price']:.2f}",
                    delta=change_str,
                    delta_color=delta_color
                )
        
        st.markdown("---")
        st.header("Historical Price Chart (Last 30 Days)")
        
        # Combine all historical 'Close' data into a single DataFrame for the chart
        history_dfs = [stock_data[ticker]['history'][[f'{ticker} Close']] 
                       for ticker in valid_data_keys 
                       if not stock_data[ticker]['history'].empty]
        
        if history_dfs:
            combined_history = pd.concat(history_dfs, axis=1)
            # Display the combined chart (all lines together)
            st.line_chart(combined_history)
        else:
             st.info("No historical data available for the selected tickers.")

else:
    st.info("Please select at least one stock ticker from the sidebar to view data.")
