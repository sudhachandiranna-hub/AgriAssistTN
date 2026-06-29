
import streamlit as st

from frontend.state.session import t

_HERO_ILLUSTRATION_SVG = """
<svg class="hero-illustration" viewBox="0 0 220 200" xmlns="http://www.w3.org/2000/svg">
  <circle cx="165" cy="40" r="22" fill="#FFE9B8"/>
  <path d="M0 175 Q110 150 220 175 L220 200 L0 200 Z" fill="#CDE8D2"/>
  <rect x="15" y="150" width="6" height="40" fill="#7BAE7F"/>
  <ellipse cx="18" cy="148" rx="16" ry="10" fill="#3FA34D"/>
  <rect x="190" y="120" width="6" height="70" fill="#7BAE7F"/>
  <ellipse cx="193" cy="118" rx="14" ry="9" fill="#3FA34D"/>
  <rect x="95" y="120" width="16" height="55" rx="3" fill="#43A047"/>
  <circle cx="103" cy="100" r="34" fill="#FFFFFF" opacity="0.0"/>
  <ellipse cx="103" cy="186" rx="40" ry="6" fill="#1B6B3C" opacity="0.08"/>
  <circle cx="103" cy="98" r="14" fill="#F2C9A0"/>
  <path d="M89 92 Q103 76 117 92 Q119 84 103 80 Q87 84 89 92 Z" fill="#2E7D32"/>
  <rect x="86" y="108" width="34" height="46" rx="10" fill="#2E7D32"/>
  <rect x="80" y="118" width="14" height="32" rx="6" fill="#2E7D32"/>
  <rect x="112" y="112" width="22" height="16" rx="2" fill="#FFFFFF" stroke="#1B6B3C" stroke-width="1.5"/>
  <rect x="86" y="150" width="14" height="30" rx="5" fill="#114F2A"/>
  <rect x="106" y="150" width="14" height="30" rx="5" fill="#114F2A"/>
</svg>
"""

QUICK_PROMPTS = [
    ("🌱", "நெல் மானியம்", "Paddy Subsidy"),
    ("💧", "நீர் பாசனம்", "Irrigation"),
    ("🚜", "விவசாய கருவிகள்", "Farm Equipment"),
    ("👩", "பெண் விவசாயிகள்", "Women Farmers"),
]

QUICK_ACCESS = [
    # icon, Tamil label, English label, CSS key slug (slug stays
    # plain ASCII so each tile can get its own icon-chip color below --
    # Tamil text in a CSS class selector is asking for trouble).
    ("🌱", "விதை மானியம்", "Seed Subsidy", "seed"),
    ("💧", "நீர் பாசனம்", "Irrigation", "irrigation"),
    ("🚜", "விவசாய கருவிகள்", "Farm Equipment", "equipment"),
    ("👩", "பெண் விவசாயிகள்", "Women Farmers", "women"),
    ("🍃", "இயற்கை விவசாயம்", "Natural Farming", "organic"),
    ("📖", "பயிற்சி & பயிலரங்குகள்", "Training & Workshops", "training"),
    ("🗂️", "அனைத்து திட்டங்கள்", "All Schemes", "all"),
]


def render_hero_search() -> None:
    with st.container(key="hero_card"):
        st.markdown(_HERO_ILLUSTRATION_SVG, unsafe_allow_html=True)

        st.markdown(
            f'<div class="hero-title">{t("எதைக் குறித்தும் தெரிந்து கொள்ள விரும்புநீர்களா?", "What would you like to know?")}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="hero-subtitle">{t("தமிழ் அல்லது ஆங்கிலத்தில் கேள்விகள்", "Ask in Tamil or English")}</div>',
            unsafe_allow_html=True,
        )

        with st.container(key="search_row"):
            # Plain st.text_input + a sibling st.button (the old code here)
            # never submits on Enter -- Streamlit only commits the typed
            # value into session_state on Enter, it does not click a
            # nearby button. Wrapping both in st.form makes Enter (in any
            # input inside the form) trigger the form_submit_button just
            # like clicking it, which is the actual fix for "I typed
            # subsidy and pressed Enter, nothing happened."
            with st.form(key="search_form", clear_on_submit=False, border=False):
                col_input, col_btn = st.columns([5, 1])
                with col_input:
                    st.text_input(
                        "search",
                        value=st.session_state.get("search_query", ""),
                        placeholder=t("உதா: நெல் சாகுபடிக்கு மானியம் இருக்கா?", "e.g. Is there a subsidy for paddy farming?"),
                        label_visibility="collapsed",
                        key="search_input",
                    )
                with col_btn:
                    submitted = st.form_submit_button(t("🔍 தேடு", "🔍 Search"), use_container_width=True)
            if submitted:
                st.session_state["pending_query"] = st.session_state["search_input"]
                st.rerun()

        st.markdown(f'<div class="try-label">{t("முயற்சி செய்யுங்கள்:", "Try asking:")}</div>', unsafe_allow_html=True)
        with st.container(key="quick_prompts"):
            cols = st.columns(len(QUICK_PROMPTS))
            for col, (icon, label_ta, label_en) in zip(cols, QUICK_PROMPTS):
                with col:
                    label = t(label_ta, label_en)
                    if st.button(label, icon=icon, key=f"prompt_{label_ta}"):
                        st.session_state["search_query"] = label
                        st.session_state["pending_query"] = label
                        st.rerun()


def render_quick_access() -> None:
    st.markdown(f'<div class="section-heading">{t("விரைவு அணுகல்", "Quick Access")}</div>', unsafe_allow_html=True)
    with st.container(key="quick_access"):
        cols = st.columns(len(QUICK_ACCESS))
        for col, (icon, label_ta, label_en, slug) in zip(cols, QUICK_ACCESS):
            with col:
                label = t(label_ta, label_en)
                with st.container(key=f"qa_{slug}"):
                    if st.button(label, icon=icon, key=f"qa_btn_{slug}", use_container_width=True):
                        st.session_state["search_query"] = label
                        st.session_state["pending_query"] = label
                        st.rerun()
