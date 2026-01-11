import streamlit as st
import yfinance as yf
import requests
import time

# --- Configuration ---
st.set_page_config(page_title="StockGuard Pro", page_icon="📈")

def get_ticker(name):
    """Finds the stock ticker from a company name."""
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={name}&quotesCount=1"
    try:
        res = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}).json()
        return res['quotes'][0]['symbol']
    except:
        return None

def send_ntfy_push(topic, message, title="Stock Alert!", tags="chart_with_upwards_trend"):
    """
    Sends a free push notification via ntfy.sh.
    Using 'tags' for emojis prevents encoding errors in headers.
    """
    url = f"https://ntfy.sh/{topic}"
    try:
        # We send the raw message in the body and use the 'X-Tags' header for icons
        requests.post(url, 
                      data=message.encode('utf-8'),
                      headers={
                          "Title": title,
                          "Priority": "high",
                          "X-Tags": tags  # ntfy converts tag names into emojis automatically
                      })
    except Exception as e:
        st.error(f"Failed to send notification: {e}")

# --- UI Setup ---
st.title("📈 StockGuard: 24/7 Pro Monitor")

with st.sidebar:
    st.header("⚙️ Settings")
    ntfy_topic = st.text_input("ntfy Topic Name", placeholder="e.g. my_private_stock_123")
    check_interval = st.slider("Check every (minutes)", 1, 60, 5)

company_name = st.text_input("Enter Company Name", "Apple")
threshold = st.number_input("Alert threshold (%)", min_value=0.1, value=5.0, step=0.5)

if st.button("🚀 Start Protection & Send Test Alert"):
    if not ntfy_topic:
        st.error("Please enter an ntfy topic name in the sidebar!")
    else:
        ticker = get_ticker(company_name)
        if ticker:
            stock = yf.Ticker(ticker)
            initial_data = stock.history(period="5d")
            
            if not initial_data.empty:
                current_price = initial_data['Close'].iloc[-1]
                st.success(f"Link Established! Monitoring {ticker}.")
                
                # --- INITIAL NOTIFICATION ---
                # We use tag names instead of raw emojis to avoid Latin-1 errors
                start_msg = f"StockGuard active for {ticker}. Price: ${current_price:.2f}. Limit: {threshold}%."
                send_ntfy_push(ntfy_topic, start_msg, title="Monitor Started", tags="green_circle,rocket")
                
                # --- MONITORING LOOP ---
                base_price = current_price
                status_window = st.empty()
                
                while True:
                    live_data = stock.history(period="1d", interval="1m")
                    
                    if not live_data.empty:
                        live_price = live_data['Close'].iloc[-1]
                        change = ((live_price - base_price) / base_price) * 100
                        
                        status_window.metric(label=f"Tracking {ticker}", 
                                             value=f"${live_price:.2f}", 
                                             delta=f"{change:.2f}%")
                        
                        if abs(change) >= threshold:
                            msg = f"MOVEMENT: {ticker} moved {change:.2f}%! Current: ${live_price:.2f}"
                            send_ntfy_push(ntfy_topic, msg, title="Price Alert", tags="warning,moneybag")
                            st.warning("Alert Sent!")
                            # base_price = live_price # Uncomment to track the NEXT move from here
                    else:
                        status_window.info(f"Market currently closed for {ticker}. Waiting...")

                    time.sleep(check_interval * 60)
            else:
                st.error("No data found for this ticker.")
        else:
            st.error("Company not found.")