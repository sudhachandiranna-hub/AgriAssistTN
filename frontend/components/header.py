import streamlit as st

from frontend.state.session import HELPLINE, t


def render_header() -> None:
    with st.container(key="app_header"):
        col_left, col_center, col_right = st.columns([1.3, 1.8, 2.1], vertical_alignment="center")

        with col_left:
            st.markdown(
                """
                <div class="header-left">
                  <div class="emblem">🪷</div>
                  <div class="dept-name">
                    <span class="dept-name-ta">தமிழ்நாடு அரசு</span>
                    <span class="dept-name-en">Government of Tamil Nadu</span>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_center:
            st.markdown(
                f"""
                <div class="header-center">
                  <div class="app-logo">🌾</div>
                  <div class="app-title-block">
                    <div class="app-title-row">
                      <span class="app-title-ta">{t('விவசாய AI உதவியாளர்', 'Agriculture AI Assistant')}</span>
                      <span class="badge-beta">Beta</span>
                    </div>
                    <div class="app-title-en">{t('Agriculture AI Assistant', 'விவசாய AI உதவியாளர்')}</div>
                    <div class="app-tagline">{t('உங்கள் விவசாயத் தீர்வுகள் – இப்போது AI உடன்', 'Your farming answers, now with AI')}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_right:
            # All five pieces (globe/active-language/toggle/help/contact) used
            # to sit in 5 separate st.columns with hand-picked width ratios --
            # since none of those ratios matched the actual text width, each
            # gap ended up a different size (16px, then 33px, then 33px, then
            # 22px, measured live). One flex row with a single gap value fixes
            # that: every gap is now the same number by construction.
            with st.container(key="header_actions"):
                is_en = st.session_state["language"] == "English"
                active_label = "English" if is_en else "தமிழ்"
                other_label = "தமிழ்" if is_en else "English"
                # lang_label / help_label: wrapping these markdown spans in
                # their own st.container is not decoration -- it changes
                # which Streamlit DOM node they are. A bare st.markdown's
                # outer div carries the "stElementContainer" class, which
                # Streamlit's OWN stylesheet sets width:100% on; a nested
                # st.container's outer div is "stVerticalBlockBorderWrapper",
                # which has no such default. Confirmed live (DevTools,
                # getBoundingClientRect) that without this wrapper the two
                # markdown children randomly measured at either their real
                # text width or the full 643px row width depending on which
                # !important rule landed later in the stylesheet that
                # particular page load -- a genuine race, not something
                # CSS specificity alone can pin down. Matching the buttons'
                # already-reliable container structure sidesteps the race
                # instead of trying to win it.
                with st.container(key="lang_label"):
                    st.markdown(
                        f'<span class="lang-globe">🌐</span><span class="lang-active">{active_label}</span>',
                        unsafe_allow_html=True,
                    )
                with st.container(key="lang_toggle_btn"):
                    if st.button(f"| {other_label}", key="lang_toggle_real"):
                        st.session_state["language"] = other_label
                        st.rerun()
                with st.container(key="help_label"):
                    st.markdown(
                        f'<span class="help-link" title="{t("விரைவில் வரும்", "Coming soon")}">❓ {t("உதவி", "Help")}</span>',
                        unsafe_allow_html=True,
                    )
                with st.container(key="contact_btn"):
                    if st.button(t("✏️ தொடர்புக்கு", "✏️ Contact"), key="contact_real"):
                        st.toast(
                            t(f"📞 உதவி அலைபேசி: {HELPLINE}", f"📞 Helpline: {HELPLINE}"),
                            icon="📞",
                        )
