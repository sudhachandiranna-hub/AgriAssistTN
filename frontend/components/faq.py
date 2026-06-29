
import streamlit as st

from frontend.state.session import t

FAQS = [
    ("நெல் சாகுபடிக்கு என்ன மானியம் கிடைக்கும்?", "What subsidy is available for paddy cultivation?"),
    ("நான் இந்த திட்டத்திற்கு தகுதியானவரா?", "Am I eligible for this scheme?"),
    ("விண்ணப்பிக்க தேவையான ஆவணங்கள் என்ன?", "What documents are needed to apply?"),
]


def render_faq_chips() -> None:
    st.markdown(
        f'<div class="section-heading">{t("மக்கள் அதிகம் கேட்கும் கேள்விகள்", "Frequently Asked Questions")}</div>',
        unsafe_allow_html=True,
    )
    with st.container(key="faq_chips"):
        cols = st.columns(len(FAQS))
        for col, (q_ta, q_en) in zip(cols, FAQS):
            with col:
                question = t(q_ta, q_en)
                if st.button(f"{question}  ›", key=f"faq_{q_ta}", use_container_width=True):
                    st.session_state["search_query"] = question
                    st.rerun()
