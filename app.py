"""QuantLabAI application entry point."""



import streamlit as st

from quantlab.config import get_settings


# Load application settings
settings = get_settings()

# Page configuration
st.set_page_config(
    page_title=settings.app_name,
    page_icon="📈",
    layout="wide"
)

# Application header
st.title("📈 QuantLab AI")

st.subheader(
    "Quantitative Investment Research Platform"
)

st.write(
    "A personal research platform for systematic "
    "investment strategies and AI-powered market analysis."
)

# Application information
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Market", settings.market)

with col2:
    st.metric("Initial Capital", 
              f"{settings.currency} {settings.initial_capital:,.0f}")

with col3:
    st.metric("Environment", settings.environment)

st.divider()

# Development status
st.header("Platform Status")

components = {
    "Application": "Operational",
    "Configuration": "Loaded",
    "Market Data": "Not connected yet",
    "Strategy Engine": "Under development",
    "Backtesting Engine": "Under development",
    "Portfolio Management": "Under development",
}

for component, status in components.items():
    st.write(f"**{component}:** {status}")

st.divider()

st.info(
    "Day 1: Core application initialized. "
    "Market data integration comes next."
)

st.caption("QuantLab AI | Personal Quantitative Research")
