
import streamlit as st

from frontend.state.session import t

NAV_ITEMS = [
    ("🗂️", "அனைத்து திட்டங்கள்", "All Schemes"),
    ("🏢", "துறைகள்", "Departments"),
    ("💡", "விவசாய உதவிக்குறிப்புகள்", "Farming Tips"),
    ("☀️", "வானிலை தகவல்", "Weather Info"),
    ("🔔", "செய்திகள் & அறிவிப்புகள்", "News & Notices"),
    ("📍", "மையங்களை கண்டறியவும்", "Find Centers"),
    ("📞", "முகவர் தொடர்பு", "Contact Officer"),
    ("❓", "கருத்து & பரிந்துரை", "Feedback"),
]


def render_sidebar() -> None:
    with st.sidebar:
        with st.container(key="nav_home"):
            st.button(f"🏠  {t('முகப்பு', 'Home')}", key="nav_home_btn", use_container_width=True)

        for i, (icon, label_ta, label_en) in enumerate(NAV_ITEMS):
            label = t(label_ta, label_en)
            with st.container(key=f"nav_item_{i}"):
                if st.button(
                    f"{icon}  {label}",
                    key=f"nav_{label_ta}",
                    use_container_width=True,
                    help=t("இந்தப் பிரிவு விரைவில் வரும்", "This section is coming soon"),
                ):
                    st.toast(f"'{label}' {t('பிரிவு விரைவில் வரும்', 'is coming soon')}", icon="🚧")
