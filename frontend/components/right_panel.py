import html

import streamlit as st

from backend.eligibility.checker import FarmerProfile, KNOWN_CROPS, TN_DISTRICTS
from frontend.services.backend_bridge import get_memory
from frontend.state.session import t, toggle_bookmark

GENDER_VALUES = ["", "male", "female"]

# Standard Indian Agriculture Census landholding classes (in hectares,
# converted to acres: 1 hectare = 2.471 acres). This is a real published
# classification, not an invented "farmer tier" -- just a label derived
# from the land size the farmer already entered.
_LAND_CLASSES = [
    (2.47, "விளிம்புநிலை விவசாயி", "Marginal farmer"),
    (4.94, "சிறு விவசாயி", "Small farmer"),
    (9.88, "இடைநிலை விவசாயி", "Semi-medium farmer"),
    (24.71, "நடுத்தர விவசாயி", "Medium farmer"),
]
_LAND_CLASS_LARGE = ("பெரிய விவசாயி", "Large farmer")


def _land_class_label(acres: float) -> tuple[str, str]:
    for cap, label_ta, label_en in _LAND_CLASSES:
        if acres <= cap:
            return label_ta, label_en
    return _LAND_CLASS_LARGE


def _gender_labels() -> list[str]:
    return ["", t("ஆண்", "Male"), t("பெண்", "Female")]


def render_profile_card() -> None:
    p = st.session_state["farmer_profile"]
    has_profile = any([p.get("district"), p.get("crop"), p.get("gender"), p.get("land_size_acres")])

    with st.container(key="profile_card", border=True):
        st.markdown(
            f'<span class="profile-avatar">👨‍🌾</span><span class="profile-name">{t("சுயவிவரம்", "Profile")}</span>',
            unsafe_allow_html=True,
        )

        if has_profile:
            if p.get("district"):
                st.markdown(
                    f'<div class="profile-field">📍 {html.escape(p["district"])}</div>', unsafe_allow_html=True
                )
            if p.get("crop"):
                st.markdown(
                    f'<div class="profile-field">🌾 {html.escape(p["crop"].title())}</div>', unsafe_allow_html=True
                )
            if p.get("land_size_acres"):
                acres = p["land_size_acres"]
                st.markdown(
                    f'<div class="profile-field">📏 {acres:g} {t("ஏக்கர்", "acres")}</div>',
                    unsafe_allow_html=True,
                )
                land_class_ta, land_class_en = _land_class_label(acres)
                st.markdown(
                    f'<span class="profile-tier">{t(land_class_ta, land_class_en)}</span>',
                    unsafe_allow_html=True,
                )
            if p.get("gender"):
                gender_label = t("ஆண்", "Male") if p["gender"] == "male" else t("பெண்", "Female")
                st.markdown(f'<div class="profile-field">🏷️ {gender_label}</div>', unsafe_allow_html=True)
        else:
            st.markdown(
                f"""<div class="profile-empty">
                    <span class="pe-icon">📝</span>
                    {t('சுயவிவரம் இதுவரை இல்லை. நிரப்பினால் இன்னும் துல்லியமான பரிந்துரைகள் கிடைக்கும் (கட்டாயமில்லை).',
                       'No profile yet. Adding one improves scheme matching -- it is optional.')}
                </div>""",
                unsafe_allow_html=True,
            )

        with st.container(key="edit_profile"):
            popover_label = t("✏️ திருத்த", "✏️ Edit") if has_profile else t("➕ சுயவிவரம் சேர்க்க", "➕ Add profile")
            with st.popover(popover_label, use_container_width=True):
                _render_profile_form(p)


def _render_profile_form(p: dict) -> None:
    district_options = [""] + TN_DISTRICTS
    crop_options = [""] + [c.title() for c in KNOWN_CROPS]
    gender_labels = _gender_labels()

    cur_district = p.get("district", "")
    cur_crop = (p.get("crop") or "").title()
    cur_gender_idx = GENDER_VALUES.index(p.get("gender", "")) if p.get("gender", "") in GENDER_VALUES else 0

    with st.form("profile_form", border=False):
        district = st.selectbox(
            t("மாவட்டம்", "District"),
            district_options,
            index=district_options.index(cur_district) if cur_district in district_options else 0,
        )
        crop = st.selectbox(
            t("பயிர்", "Crop"),
            crop_options,
            index=crop_options.index(cur_crop) if cur_crop in crop_options else 0,
        )
        gender_label = st.selectbox(
            t("பாலினம் (விரும்பினால் மட்டும்)", "Gender (optional)"),
            gender_labels,
            index=cur_gender_idx,
            help=t(
                "இது தகுதியை தீர்மானிக்காது -- ஒதுக்கீடு தகவலுக்கு மட்டும்.",
                "Never gates eligibility -- shown only for quota/preference context.",
            ),
        )
        land_size = st.number_input(
            t("நில அளவு (ஏக்கர்)", "Land size (acres)"),
            min_value=0.0,
            value=float(p.get("land_size_acres") or 0.0),
            step=0.5,
        )

        if st.form_submit_button(t("சேமி", "Save"), use_container_width=True):
            new_profile = {
                "district": district,
                "crop": crop.lower(),
                "gender": GENDER_VALUES[gender_labels.index(gender_label)],
                "land_size_acres": land_size if land_size > 0 else None,
            }
            st.session_state["farmer_profile"] = new_profile
            # Full replace, not merge_profile() -- an explicit edit should
            # be able to clear a field, which merge_profile deliberately
            # never does (that rule is for incidental conversational
            # extraction, not a deliberate form save).
            get_memory().profile = FarmerProfile(
                district=new_profile["district"],
                crop=new_profile["crop"],
                gender=new_profile["gender"],
                land_size_acres=new_profile["land_size_acres"],
            )
            st.rerun()


def render_conversation_history() -> None:
    st.markdown(
        f'<div class="section-heading">{t("உரையாடல் வரலாறு", "Conversation History")} '
        f'<span class="view-all" title="{t("விரைவில் வரும்", "Coming soon")}">{t("அனைத்தையும் பார்க்க", "View all")}</span></div>',
        unsafe_allow_html=True,
    )
    with st.container(key="history_card", border=True):
        history = st.session_state["conversation_history"]
        if not history:
            st.markdown(
                f"""<div class="profile-empty">
                    <span class="pe-icon">🕘</span>
                    {t('இதுவரை தேடல்கள் இல்லை. மேலே ஒரு கேள்வி கேளுங்கள்.',
                       'No searches yet. Ask a question above.')}
                </div>""",
                unsafe_allow_html=True,
            )
        for item in history:
            # item["query"] is the farmer's own raw typed text -- rendered
            # with unsafe_allow_html=True for the surrounding <div> styling,
            # so it must be escaped or a query like "<img src=x onerror=...>"
            # would execute as live HTML in the farmer's own browser on every
            # future render of this sidebar (found during the buildathon
            # eval cross-check, 2026-06-29).
            st.markdown(
                f"""<div class="activity-item">{html.escape(item['query'])}
                <div class="activity-time">{html.escape(item['when'])}</div></div>""",
                unsafe_allow_html=True,
            )


def render_bookmarks() -> None:
    st.markdown(
        f'<div class="section-heading">{t("புதிவுசெய்த திட்டங்கள்", "Bookmarked Schemes")} '
        f'<span class="view-all" title="{t("விரைவில் வரும்", "Coming soon")}">{t("அனைத்தையும் பார்க்க", "View all")}</span></div>',
        unsafe_allow_html=True,
    )
    bookmarks = st.session_state.get("bookmarks", [])
    with st.container(key="bookmarks_card", border=True):
        if not bookmarks:
            st.markdown(
                f"""<div class="profile-empty">
                    <span class="pe-icon">🔖</span>
                    {t('இதுவரை எதையும் புதிவுசெய்யவில்லை. ஒரு திட்டத்தின் 🔖 ஐ அழுத்தினால் இங்கே சேமிக்கப்படும்.',
                       'Nothing saved yet -- tap 🔖 on any AI-suggested scheme to bookmark it here.')}
                </div>""",
                unsafe_allow_html=True,
            )
        for i, b in enumerate(bookmarks):
            with st.container(key=f"bookmark_row_{i}"):
                row_l, row_r = st.columns([5, 1])
                with row_l:
                    st.markdown(
                        f'<div class="bookmark-item">🔖 {html.escape(b["scheme_name"])}</div>',
                        unsafe_allow_html=True,
                    )
                with row_r:
                    # Unlike link_button, st.button DOES take a key --
                    # scheme_id is already a safe per-row disambiguator.
                    # help= here is just the hover tooltip, not a collision
                    # workaround.
                    if st.button("✕", key=f"unbookmark_{b['scheme_id']}", help=t("அகற்ற", "Remove")):
                        toggle_bookmark(b["scheme_id"], b["scheme_name"], b.get("source_url", ""))
                        st.rerun()


def render_gov_info() -> None:
    st.markdown(f'<div class="section-heading">{t("அரசு தகவல்", "Government Info")}</div>', unsafe_allow_html=True)
    with st.container(key="gov_info_card", border=True):
        st.markdown(
            f"""
            <div class="gov-info-item"><span class="check">✔</span>{t("அதிகாரப்பூர்வ அரசு தகவல்", "Official government information")}</div>
            <div class="gov-info-item"><span class="check">✔</span>{t("கடைசியாக புதுப்பிக்கப்பட்டது", "Last updated")}: 20 Oct 2024</div>
            <div class="gov-info-item"><span class="check">✔</span>{t("துறை", "Department")}: {t("வேளாண்மை - விவசாய நலத்துறை", "Agriculture - Farmers Welfare Department")}</div>
            <div class="gov-info-item"><span class="check">✔</span>{t("மூலம்", "Source")}: agriculture.tn.gov.in</div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(
            t("முழுதாக பார்க்க →", "View full info →"),
            key="gov_info_view_btn",
            help=t("விரைவில் வரும்", "Coming soon"),
        ):
            st.toast(t("விரைவில் வரும்", "Coming soon"), icon="🚧")
