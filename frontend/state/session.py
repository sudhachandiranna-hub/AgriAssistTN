import datetime

import streamlit as st

HELPLINE = "1800 425 1515"

DEFAULT_PROFILE = {
    "district": "",
    "crop": "",
    "gender": "",
    "land_size_acres": None,
}

MAX_HISTORY = 10

# Bookmarks are now a real, fully-wired feature (🔖 on any AI-suggested
# scheme card toggles a real entry here -- see toggle_bookmark() below). This
# used to default to 3 hardcoded mock entries so the sidebar wouldn't look
# empty in screenshots, before that wiring existed. Left in place after the
# wiring went live, every new session opened with 3 "bookmarked" schemes the
# farmer never actually saved -- indistinguishable from real ones, no "demo
# data" label. Found during the buildathon eval cross-check (2026-06-29) and
# removed: an empty list is the honest starting state now that the feature
# is real.


def t(ta: str, en: str) -> str:

    return en if st.session_state.get("language") == "English" else ta


def is_bookmarked(scheme_id: str) -> bool:
    return any(b.get("scheme_id") == scheme_id for b in st.session_state.get("bookmarks", []))


def toggle_bookmark(scheme_id: str, scheme_name: str, source_url: str) -> None:
    """Add scheme_id to st.session_state["bookmarks"] if absent, else remove
    it. Shared by ai_recommendations.py (🔖 on a scheme card) and
    right_panel.py (✕ to remove from the bookmarks list) so both write the
    same shape and neither can drift out of sync with the other."""
    bookmarks = st.session_state.get("bookmarks", [])
    if is_bookmarked(scheme_id):
        st.session_state["bookmarks"] = [b for b in bookmarks if b.get("scheme_id") != scheme_id]
    else:
        entry = {"scheme_id": scheme_id, "scheme_name": scheme_name, "source_url": source_url}
        st.session_state["bookmarks"] = [entry] + bookmarks


def init_session_state() -> None:
    defaults = {
        "language": "English",
        "search_query": "",
        "farmer_profile": dict(DEFAULT_PROFILE),  # copy -- DEFAULT_PROFILE is one shared module object
        "conversation_history": [],
        "bookmarks": [],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def record_query(query: str) -> None:
    query = query.strip()
    if not query:
        return
    history = st.session_state.get("conversation_history", [])
    if history and history[0]["query"] == query:
        return
    entry = {"query": query, "when": datetime.datetime.now().strftime("%I:%M %p")}
    st.session_state["conversation_history"] = [entry] + history[: MAX_HISTORY - 1]
