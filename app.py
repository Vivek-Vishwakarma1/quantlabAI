
import streamlit as st

from frontend.views import (
    overview,
    strategy_library,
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
            "Research Notes",
            "Data Explorer",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    st.caption("Version 0.1.0")
    st.caption("Research and paper trading only")


if page == "Overview":

    overview.render()

elif page == "Strategy Library":

    strategy_library.render()

else:

    st.title(page)

    st.info(
        "This module will be implemented "
        "in the upcoming frontend phases."
    )
