import streamlit as st

from frontend.state.session import HELPLINE, t


def render_footer() -> None:
    st.markdown(
        f"""
        <div class="app-footer">
          <span>🛡️ {t("பாதுகாப்பானது", "Secure")} &middot; SSL {t("பாதுகாப்பு", "Protected")}</span>
          <span>👥 {t("எங்கள் நோக்கம்", "Our Mission")} &middot; {t("விவசாயிகளின் வளர்ச்சிக்காக", "For Farmer Growth")}</span>
          <span>🎧 {t("உதவி அலைபேசி", "Helpline")} &middot; {HELPLINE}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
