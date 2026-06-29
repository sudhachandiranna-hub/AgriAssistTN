
import html

import streamlit as st

from frontend.state.session import t

INITIAL_VISIBLE = 5


def render_all_matches() -> None:
    result = st.session_state.get("last_result")
    if result is None:
        return

    matches = getattr(result, "all_matches", [])
    if not matches:
        return

    st.markdown(
        f'<div class="section-heading">{t("பொருந்தும் அனைத்து திட்டங்களும்", "All matching schemes")} '
        f'<span class="tag-pill">{len(matches)}</span></div>',
        unsafe_allow_html=True,
    )
    st.caption(
        t(
            "இவை AI பரிந்துரைகள் அல்ல — இந்த தேடல் வார்த்தைகளில் பெரும்பாலானவை இடம்பெறும் திட்டங்கள், தகுதி வடிகட்டி இல்லாமல்.",
            "Not the AI's curated picks — schemes whose text shares most of these search keywords, with no eligibility filtering applied.",
        )
    )

    show_more = st.session_state.get("show_more_all_matches", False)
    visible = matches if show_more else matches[:INITIAL_VISIBLE]

    with st.container(key="all_matches_card", border=True):
        for i, m in enumerate(visible):
            row_l, row_r = st.columns([5, 1])
            with row_l:
                st.markdown(
                    f"""<div class="activity-item">📄 {html.escape(m['scheme_name'])}
                    <div class="activity-time">{t('பொருந்திய பிரிவு', 'matched in')}: {html.escape(m['matched_field'])}</div></div>""",
                    unsafe_allow_html=True,
                )
            with row_r:
                if m["source_url"]:
                    # link_button (Streamlit 1.39.0, pinned in requirements.txt)
                    # has no `key` param -- that lands in a later Streamlit
                    # version than this project uses. `help` doubles as the
                    # disambiguator instead: source_url repeats across
                    # schemes scraped from the same gov page, and without
                    # something unique per call, two identical (label, url)
                    # link_buttons in this loop would collide on Streamlit's
                    # auto-generated widget ID.
                    st.link_button(t("🔗 மூலம்", "🔗 Source"), m["source_url"], help=m["scheme_name"])

    if len(matches) > INITIAL_VISIBLE:
        if not show_more:
            remaining = len(matches) - INITIAL_VISIBLE
            if st.button(t(f"மேலும் காண்க ↓ ({remaining})", f"Show more ↓ ({remaining} more)"), key="show_more_all_matches_btn"):
                st.session_state["show_more_all_matches"] = True
                st.rerun()
        else:
            if st.button(t("குறைவாகக் காண்க ↑", "Show less ↑"), key="show_less_all_matches_btn"):
                st.session_state["show_more_all_matches"] = False
                st.rerun()
