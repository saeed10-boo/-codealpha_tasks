import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from transformers import pipeline
from datetime import datetime, timedelta
import time

# Set up the page
st.set_page_config(page_title="Universal Asset Tracker", layout="wide", page_icon="📊")
st.title(" Stocks & Cryptocurrencies Tracking System")

# Initialize sentiment analysis pipeline
@st.cache_resource
def load_sentiment_pipeline():
    try:
        return pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")
    except Exception as e:
        st.error(f"Failed to load sentiment model: {str(e)}")
        return None

sentiment_pipeline = load_sentiment_pipeline()

# Sidebar for user inputs
st.sidebar.header("Asset Selection")
asset_type = st.sidebar.radio("Asset Type", ["Stock", "Cryptocurrency"], index=0)

if asset_type == "Stock":
    ticker = st.sidebar.text_input("Stock Ticker", value="AAPL").upper()
    # Add common stock examples
    st.sidebar.caption("Examples: AAPL, MSFT, TSLA, AMZN, GOOGL")
else:
    ticker = st.sidebar.text_input("Cryptocurrency Ticker", value="BTC-USD").upper()
    # Add common crypto examples
    st.sidebar.caption("Examples: BTC-USD, ETH-USD, ADA-USD, DOGE-USD, SOL-USD")

st.sidebar.header("Date Range")
col1, col2 = st.sidebar.columns(2)
with col1:
    start_date = st.date_input("Start Date", value=datetime.now() - timedelta(days=365))
with col2:
    end_date = st.date_input("End Date", value=datetime.now())

st.sidebar.header("Chart Settings")
interval = st.sidebar.selectbox("Interval", ["1d", "1wk", "1mo"], index=0)
chart_type = st.sidebar.selectbox("Chart Type", ["Candlestick", "Line"], index=0)

# Predefined watchlist
WATCHLIST = {
    "Stocks": ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "NVDA", "BRK-B"],
    "Cryptocurrencies": ["BTC-USD", "ETH-USD", "BNB-USD", "XRP-USD", "SOL-USD", "ADA-USD", "DOGE-USD"]
}

# Function to fetch asset data with retry logic
@st.cache_data(ttl=3600, show_spinner="Fetching asset data...")
def get_asset_data(ticker, start, end, interval, max_retries=3):
    for attempt in range(max_retries):
        try:
            asset = yf.Ticker(ticker)
            
            # Get history
            hist = asset.history(start=start, end=end, interval=interval)
            if hist.empty:
                raise ValueError(f"No data found for {ticker}")
            
            # Get info with fallback values
            info = asset.info
            asset_info = {
                'name': info.get('longName', info.get('shortName', ticker)),
                'sector': info.get('sector', info.get('industry', 'N/A')),
                'marketCap': info.get('marketCap', info.get('totalAssets', 'N/A')),
                'currentPrice': info.get('currentPrice', hist.iloc[-1]['Close'] if not hist.empty else 'N/A'),
                'high52': info.get('fiftyTwoWeekHigh', hist['High'].max() if not hist.empty else 'N/A'),
                'low52': info.get('fiftyTwoWeekLow', hist['Low'].min() if not hist.empty else 'N/A'),
                'peRatio': info.get('trailingPE', info.get('forwardPE', 'N/A')),
                'volumeAvg': info.get('averageVolume', hist['Volume'].mean() if not hist.empty else 'N/A'),
                'dividendYield': info.get('dividendYield', 0),
                'currency': info.get('currency', 'USD'),
                'about': info.get('longBusinessSummary', 'No description available.')
            }
            
            # Get news
            news = asset.news if hasattr(asset, 'news') else []
            
            return hist, asset_info, news
            
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            time.sleep(1)  # Wait before retrying

# Function to analyze news sentiment
def analyze_news_sentiment(news):
    if not sentiment_pipeline:
        return pd.DataFrame()
        
    results = []
    for item in news:
        try:
            title = item.get("title", "")
            if not title:
                continue
                
            sentiment = sentiment_pipeline(title[:512])[0]  # Truncate to model max length
            results.append({
                "title": title,
                "publisher": item.get("publisher", "Unknown"),
                "sentiment": sentiment["label"],
                "score": sentiment["score"],
                "date": pd.to_datetime(item.get("providerPublishTime", 0), unit='s') if item.get("providerPublishTime") else "N/A",
                "link": item.get("link", "#")
            })
        except Exception as e:
            continue
            
    return pd.DataFrame(results)

# Function to format large numbers
def format_number(num):
    if isinstance(num, (int, float)):
        if num >= 1e12:
            return f"${num/1e12:.2f}T"
        elif num >= 1e9:
            return f"${num/1e9:.2f}B"
        elif num >= 1e6:
            return f"${num/1e6:.2f}M"
        elif num >= 1e3:
            return f"${num/1e3:.2f}K"
        return f"${num:.2f}"
    return str(num)

# Main app
def main():
    try:
        # Watchlist selector
        st.sidebar.header("Quick Select")
        selected_watchlist = st.sidebar.selectbox("Watchlist", list(WATCHLIST.keys()))
        selected_asset = st.sidebar.selectbox(f"Select {selected_watchlist[:-1]}", WATCHLIST[selected_watchlist])
        
        # Use the selected asset if user hasn't manually entered one
        if not ticker:
            ticker_to_use = selected_asset
        else:
            ticker_to_use = ticker
        
        # Get all data
        with st.spinner(f"Loading data for {ticker_to_use}..."):
            data, asset_info, news = get_asset_data(ticker_to_use, start_date, end_date, interval)
        
        if data.empty:
            st.warning(f"No data found for {ticker_to_use}. Please check the ticker symbol.")
            return
            
        # Display basic info
        col1, col2, col3 = st.columns([2,1,1])
        with col1:
            st.subheader(f"{asset_info['name']} ({ticker_to_use})")
            st.caption(asset_info['about'][:200] + "..." if len(asset_info['about']) > 200 else asset_info['about'])
            
        with col2:
            current_price = asset_info['currentPrice']
            prev_close = data.iloc[-2]["Close"] if len(data) > 1 else current_price
            change = current_price - prev_close
            pct_change = (change / prev_close) * 100
            st.metric("Current Price", 
                     f"{asset_info['currency']} {current_price:.2f}", 
                     f"{change:.2f} ({pct_change:.2f}%)")
            
        with col3:
            st.write(f"**Sector/Industry:** {asset_info['sector']}")
            st.write(f"**Market Cap:** {format_number(asset_info['marketCap'])}")

        # Tabs for different views
        tab1, tab2, tab3 = st.tabs(["Chart", "Statistics", "News & Sentiment"])

        with tab1:
            # Plot the asset data
            fig = go.Figure()
            
            if chart_type == "Candlestick":
                fig.add_trace(go.Candlestick(
                    x=data.index,
                    open=data['Open'],
                    high=data['High'],
                    low=data['Low'],
                    close=data['Close'],
                    name="Price"
                ))
            else:
                fig.add_trace(go.Scatter(
                    x=data.index,
                    y=data['Close'],
                    mode='lines',
                    name="Price"
                ))
                
            fig.update_layout(
                title=f"{ticker_to_use} Price History",
                xaxis_title="Date",
                yaxis_title=f"Price ({asset_info['currency']})",
                hovermode="x unified",
                height=600,
                xaxis_rangeslider_visible=True
            )
            st.plotly_chart(fig, use_container_width=True)

        with tab2:
            # Show additional metrics
            st.subheader("Key Statistics")
            cols = st.columns(4)
            metrics = [
                ("52 Week High", format_number(asset_info['high52'])),
                ("52 Week Low", format_number(asset_info['low52'])),
                ("PE Ratio", f"{asset_info['peRatio']:.2f}" if isinstance(asset_info['peRatio'], (int, float)) else asset_info['peRatio']),
                ("Avg Volume", format_number(asset_info['volumeAvg'])),
                ("Dividend Yield", f"{asset_info['dividendYield']*100:.2f}%" if asset_info['dividendYield'] else "N/A"),
                ("Currency", asset_info['currency']),
                ("Start Price", f"{data.iloc[0]['Close']:.2f}"),
                ("End Price", f"{data.iloc[-1]['Close']:.2f}")
            ]
            
            for i, (k, v) in enumerate(metrics):
                cols[i%4].metric(k, v)
                
            # Performance metrics
            st.subheader("Performance Metrics")
            start_price = data.iloc[0]['Close']
            end_price = data.iloc[-1]['Close']
            total_return = ((end_price - start_price) / start_price) * 100
            
            vol_30d = data['Close'].pct_change().std() * (252**0.5)  # Annualized volatility
            sharpe_ratio = (data['Close'].pct_change().mean() / data['Close'].pct_change().std()) * (252**0.5) if data['Close'].pct_change().std() != 0 else 0
            
            perf_cols = st.columns(4)
            perf_cols[0].metric("Total Return", f"{total_return:.2f}%")
            perf_cols[1].metric("30D Volatility", f"{vol_30d:.2%}")
            perf_cols[2].metric("Sharpe Ratio", f"{sharpe_ratio:.2f}")
            perf_cols[3].metric("Days Analyzed", len(data))

        with tab3:
            # News and sentiment analysis
            st.subheader("Latest News & Sentiment Analysis")
            
            if news:
                news_df = analyze_news_sentiment(news)
                
                if not news_df.empty:
                    # Display sentiment summary
                    sentiment_counts = news_df["sentiment"].value_counts()
                    pos_percent = sentiment_counts.get("POSITIVE", 0) / len(news_df) * 100
                    neg_percent = sentiment_counts.get("NEGATIVE", 0) / len(news_df) * 100
                    
                    st.write(f"""
                    <div style="background-color:#f0f2f6;padding:10px;border-radius:5px;margin-bottom:20px">
                        <div style="display:flex;justify-content:space-between">
                            <span style="color:green;font-weight:bold">Positive: {pos_percent:.1f}%</span>
                            <span style="color:red;font-weight:bold">Negative: {neg_percent:.1f}%</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Display news with sentiment
                    for _, row in news_df.iterrows():
                        with st.expander(f"{row['date']} - {row['publisher']}: {row['title']}"):
                            sentiment_color = "green" if row['sentiment'] == "POSITIVE" else "red"
                            st.write(f"Sentiment: <span style='color:{sentiment_color};font-weight:bold'>{row['sentiment']}</span> (confidence: {row['score']:.2%})", unsafe_allow_html=True)
                            st.write(f"[Read more]({row['link']})")
                else:
                    st.info("No news available for sentiment analysis.")
            else:
                st.info("No recent news found for this asset.")

    except Exception as e:
        st.error(f"Error: {str(e)}")
        st.info("Please try a different ticker or check your input parameters.")

if __name__ == "__main__":
    main()