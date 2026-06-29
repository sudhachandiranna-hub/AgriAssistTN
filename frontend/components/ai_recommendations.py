
import html

import streamlit as st

from frontend.state.session import is_bookmarked, t, toggle_bookmark

INITIAL_VISIBLE = 3

# retrieve()'s _diversify() fills top_k slots regardless of how low the
# reranker scored a chunk -- it only caps how many chunks one scheme can
# take, never drops a chunk for being a bad match. So once fewer than
# top_k chunks are genuinely relevant, the leftover slots get backfilled
# with whatever scored next, however low. Caught live: a query that
# should have surfaced 2 real matches showed a 3rd card at "confidence
# 0% [check]" -- the cross-encoder correctly scored it near zero, nothing
# downstream checked that score before rendering it as a recommendation.
# 0.05 is a starting floor, not a calibrated one -- it's low enough to
# only catch true near-zero backfill, not a real match the reranker
# just wasn't fully confident about. Revisit once tested against more
# real queries.
MIN_CONFIDENCE = 0.05

_META_FIELD_ICONS = {
    "eligibility": "✅",
    "benefits": "🎁",
    "funding": "💰",
    "districts": "📍",
    "application": "🏢",
    "contact": "📞",
}
_META_FIELD_LABELS_TA = {
    "eligibility": "தகுதி",
    "benefits": "பலன்கள்",
    "funding": "நிதி",
    "districts": "மாவட்டங்கள்",
    "application": "விண்ணப்பிக்க",
    "contact": "தொடர்பு",
}
_META_FIELD_LABELS_EN = {
    "eligibility": "Eligibility",
    "benefits": "Benefits",
    "funding": "Funding",
    "districts": "Districts",
    "application": "How to apply",
    "contact": "Contact",
}
_FUNDING_KEYWORDS = [
    ("subsidy", "மானியம்"),
    ("loan", "கடன்"),
    ("training", "பயிற்சி"),
    ("insurance", "காப்பீடு"),
    ("scholarship", "உதவித்தொகை"),
]


def _strip_chunk_prefix(text: str) -> str:
    """Chunk text is stored as "Label — SchemeName: raw text" (see
    backend/processing/chunker.py). Strip that prefix back off for
    display so the card doesn't repeat the scheme name in every line."""
    return text.split(": ", 1)[1].strip() if ": " in text else text.strip()


def _funding_tag(texts: dict[str, str]) -> tuple[str, str] | None:
    """Heuristic funding-type tag from real funding/benefits text --
    same keyword-matching approach as backend/eligibility/checker.py's
    preference-note detection, not a fabricated category.

    Checked against the real chunks.jsonl data: the actual scraped text
    almost never has a separate "funding" field (from_tn_gov_raw() never
    sets one), and "subsidy" usually shows up inside the eligibility
    sentence ("...eligible to avail of the subsidy...") rather than
    benefits. So eligibility text is scanned too, not just funding/benefits."""
    combined = f"{texts.get('funding', '')} {texts.get('benefits', '')} {texts.get('eligibility', '')}".lower()
    for keyword, label_ta in _FUNDING_KEYWORDS:
        if keyword in combined:
            label_en = keyword.capitalize()
            return label_ta, label_en
    return None


def _group_by_scheme(chunks: list[dict]) -> list[dict]:
    order = []
    groups: dict[str, dict] = {}
    for c in chunks:
        sid = c["scheme_id"]
        if sid not in groups:
            groups[sid] = {
                "scheme_id": sid,
                "scheme_name": c["scheme_name"],
                "source_url": c.get("source_url", ""),
                "department": (c.get("metadata") or {}).get("department", ""),
                "score": 0.0,
            }
            order.append(sid)
        groups[sid]["score"] = max(groups[sid]["score"], c.get("rerank_score", 0.0))
    return [groups[sid] for sid in order]


def _field_texts_for_scheme(chunks: list[dict], scheme_id: str) -> dict[str, str]:
    return {
        c["field_type"]: _strip_chunk_prefix(c["text"])
        for c in chunks
        if c["scheme_id"] == scheme_id
    }


def _render_scheme_card(g: dict, all_chunks: list[dict], index: int) -> None:
    confidence = round(g["score"] * 100)
    field_texts = _field_texts_for_scheme(all_chunks, g["scheme_id"])

    with st.container(key=f"scheme_card_{index}", border=True):
        head_l, head_r = st.columns([8, 1])
        with head_l:
            # scheme_name/department/chunk text below all come from scraped
            # tn.gov.in data, not free-typed farmer input -- lower risk than
            # item['query'] in right_panel.py, but still external text going
            # into unsafe_allow_html=True, so it's escaped on the same
            # principle (buildathon eval cross-check, 2026-06-29).
            st.markdown(
                f"""<span class="scheme-icon">📋</span>
                <span class="scheme-title-ta">&nbsp;{html.escape(g['scheme_name'])}</span>
                <span class="confidence-pill">{t('நம்பிக்கை', 'confidence')} {confidence}% ✓</span>""",
                unsafe_allow_html=True,
            )
        with head_r:
            bookmarked = is_bookmarked(g["scheme_id"])
            with st.container(key=f"bookmark_toggle_{index}"):
                if st.button(
                    "✅" if bookmarked else "🔖",
                    key=f"bookmark_btn_{g['scheme_id']}",
                    help=t("அகற்ற", "Saved -- click to remove") if bookmarked else t("புதிவு செய்ய", "Click to save"),
                ):
                    toggle_bookmark(g["scheme_id"], g["scheme_name"], g["source_url"])
                    st.rerun()

        tags_html = ""
        if g["department"]:
            tags_html += f'<span class="tag-pill">{html.escape(g["department"])}</span>'
        funding_tag = _funding_tag(field_texts)
        if funding_tag:
            tags_html += f'<span class="tag-pill tag-funding">💰 {t(*funding_tag)}</span>'
        if tags_html:
            st.markdown(tags_html, unsafe_allow_html=True)

        meta_rows = [
            f'<div class="scheme-meta-row"><span class="scheme-meta-icon">{_META_FIELD_ICONS[field]}</span> '
            f'<span class="scheme-meta-label">{t(_META_FIELD_LABELS_TA[field], _META_FIELD_LABELS_EN[field])}:</span> '
            f'<span class="scheme-meta-text">{html.escape(text[:140])}{"…" if len(text) > 140 else ""}</span></div>'
            for field, text in field_texts.items()
            if field in _META_FIELD_ICONS and text
        ]
        if meta_rows:
            st.markdown('<div class="scheme-meta-block">' + "".join(meta_rows) + "</div>", unsafe_allow_html=True)

        if g["source_url"]:
            # link_button (Streamlit 1.39.0, pinned in requirements.txt) has
            # no `key` param, unlike st.button -- that lands in a later
            # Streamlit version than this project uses. help= doubles as the
            # disambiguator instead: without something unique per call, two
            # identical (label, url) link_buttons in this loop would collide
            # on Streamlit's auto-generated widget id (same fix already used
            # in all_matches.py).
            st.link_button(t("🔗 மூலம் பார்க்க", "🔗 View source"), g["source_url"], help=g["scheme_name"])
        else:
            st.caption(t("மூல இணைப்பு இல்லை", "No source link available for this scheme"))


def render_ai_suggested() -> None:
    st.markdown(
        f'<div class="section-heading">{t("AI பரிந்துரைத்த திட்டங்கள்", "AI-suggested schemes")}</div>',
        unsafe_allow_html=True,
    )

    result = st.session_state.get("last_result")
    if result is None:
        st.markdown(
            f'<div class="profile-empty">🔍 {t("மேலே கேள்வி கேட்டு தொடங்குங்கள்", "Ask a question above to get started")}</div>',
            unsafe_allow_html=True,
        )
        return

    groups = _group_by_scheme(result.retrieved_chunks)
    groups = [g for g in groups if g["score"] >= MIN_CONFIDENCE]
    if not groups:
        st.markdown(
            f'<div class="scheme-desc">{html.escape(result.answer)}</div>',
            unsafe_allow_html=True,
        )
        st.caption(t("உங்கள் கேள்விக்கு பொருந்தும் திட்டம் கிடைக்கவில்லை.", "No exact matching scheme found for this question."))
        return

    # GPT's answer is synthesized across every retrieved chunk, so it can
    # legitimately name more than one scheme -- shown once, above the
    # per-scheme cards, rather than nested inside any single one of them.
    # Escaped before going into unsafe_allow_html=True: the answer is built
    # from scraped chunk text, so anything HTML-like in that source text
    # would otherwise render as live markup instead of as the literal text
    # GPT wrote (buildathon eval cross-check, 2026-06-29).
    st.markdown(f'<div class="scheme-desc ai-summary">{html.escape(result.answer)}</div>', unsafe_allow_html=True)

    show_more = st.session_state.get("show_more_schemes", False)
    visible = groups if show_more else groups[:INITIAL_VISIBLE]

    for i, g in enumerate(visible):
        _render_scheme_card(g, result.retrieved_chunks, i)

    if len(groups) > INITIAL_VISIBLE:
        if not show_more:
            remaining = len(groups) - INITIAL_VISIBLE
            if st.button(t(f"மேலும் காண்க ↓ ({remaining})", f"Show more ↓ ({remaining} more)"), key="show_more_schemes_btn"):
                st.session_state["show_more_schemes"] = True
                st.rerun()
        else:
            if st.button(t("குறைவாகக் காண்க ↑", "Show less ↑"), key="show_less_schemes_btn"):
                st.session_state["show_more_schemes"] = False
                st.rerun()
