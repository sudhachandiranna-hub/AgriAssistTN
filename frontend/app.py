
import os


os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import sys
import time
from pathlib import Path

import streamlit as st

# Allow `from frontend...` imports when launched as `streamlit run frontend/app.py`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_t_torch = time.perf_counter()
try:
    import torch

    torch.classes.__path__ = []
except ImportError:
    pass


_t_components = time.perf_counter()
from frontend.state.session import init_session_state, t, record_query
from frontend.services.backend_bridge import ask
from frontend.components.header import render_header
from frontend.components.nav_sidebar import render_sidebar
from frontend.components.hero_search import render_hero_search, render_quick_access
from frontend.components.ai_recommendations import render_ai_suggested
from frontend.components.all_matches import render_all_matches
from frontend.components.faq import render_faq_chips
from frontend.components.right_panel import (
    render_profile_card,
    render_conversation_history,
    render_bookmarks,
    render_gov_info,
)
from frontend.components.footer import render_footer
print(
    f"[timing] frontend component imports "
    f"(pulls in backend_bridge -> pipeline -> reranker -> sentence_transformers): "
    f"{time.perf_counter() - _t_components:.3f}s"
)
# --- end timing block ---


def load_css() -> None:
    css_path = Path(__file__).resolve().parent / "assets" / "css" / "styles.css"
    st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title="விவசாய AI உதவியாளர் (Beta)",
        page_icon="🌾",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    load_css()
    init_session_state()

    if st.session_state.get("pending_query"):
        query = st.session_state.pop("pending_query")
        with st.spinner(
            t(
                "தேடுகிறோம், தரவரிசைப்படுத்துகிறோம், பதிலளிக்கிறோம்... சில நொடிகள் ஆகலாம்",
                "Searching, ranking, and answering... this can take a few seconds",
            )
        ):
            st.session_state["last_result"] = ask(query)
        record_query(query)

    render_header()
    render_sidebar()

    main_col, side_col = st.columns([2.6, 1], gap="large")

    with main_col:
        render_hero_search()
        render_quick_access()
        render_ai_suggested()
        render_all_matches()
        render_faq_chips()

    with side_col:
        render_profile_card()
        render_conversation_history()
        render_bookmarks()
        render_gov_info()

    render_footer()


if __name__ == "__main__":
    main()