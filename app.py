
import streamlit as st

from frontend.views import (
    overview,
    knowledge_hub,
)


st.set_page_config(
    page_title="QuantLab AI",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


with st.sidebar:

    st.title("QuantLab AI")

    st.caption(
        "Quantitative Research Terminal"
    )

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Overview",
            "Market Explorer",
            "Strategy Lab",
            "Risk Analytics",
            "Trade Journal",
            "Strategy Library",
            "Financial Indicators",
            "Risk & Performance Library",
            "Market Data Fundamentals",
            "Research Notes",
            "Interactive Financial Calculators",
            "Data Explorer",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    st.caption("Version 0.1.0")
    st.caption("Research and paper trading only")


if page == "Overview":

    overview.render()

elif page in knowledge_hub.CATEGORIES:

    knowledge_hub.render(page)

elif page == "Interactive Financial Calculators":

    knowledge_hub.calculators()

else:

    st.title(page)

    st.info(
        "This module will be implemented "
        "in the upcoming frontend phases."
    )
