
import streamlit as st

from frontend.data_loader import DOCS_DIR


STRATEGIES = {
    "Buy and Hold": "buy_and_hold.md",
    "SMA Crossover": "sma_crossover.md",
    "SMA Fixed Stop": "strategies/sma_fixed_stop.md",
    "SMA ATR Stop": "strategies/sma_atr_stop.md",
    "SMA ATR Trailing": "strategies/sma_atr_trailing.md",
}


def render():

    st.title("Strategy Library")

    st.caption(
        "Understand the mathematics, execution rules "
        "and limitations of each investment strategy."
    )

    selected = st.selectbox(
        "Select a strategy",
        options=list(STRATEGIES.keys()),
    )

    path = DOCS_DIR / STRATEGIES[selected]

    if not path.exists():

        st.info(
            "Documentation for this strategy "
            "has not been created yet."
        )

        return

    content = path.read_text(
        encoding="utf-8"
    )

    st.download_button(
        label="Download strategy notes",
        data=content,
        file_name=path.name,
        mime="text/markdown",
    )

    st.divider()

    st.markdown(content)
