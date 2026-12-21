"""A. Welcome page."""

import streamlit as st

from letterlens import onboarding, storage, ui
from letterlens.ui import e, t

# First visit: a short, big-button setup before anything else.
if onboarding.needed():
    onboarding.show()
    st.stop()

# People who already have letters go straight to their dashboard.
if storage.list_letters(ui.space()) and not st.session_state.get("stay_welcome"):
    ui.go("dashboard")

with ui.card("hero"):
    left, right = st.columns([3, 2], vertical_alignment="center")
    with left:
        st.markdown(f'<div class="ll-eyebrow">{e(t("w_kicker"))}</div>'
                    f'<div class="ll-h1">{e(t("w_title"))}</div>'
                    f'<p style="font-size:1.1em;color:#4A4A42">{e(t("w_sub"))}</p>', unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        if b1.button(t("w_start"), type="primary", width="stretch"):
            ui.go("upload")
        if b2.button(t("w_try"), width="stretch"):
            ui.go("upload", sample="payment")
        st.caption("🔒 " + t("w_private"))
    with right:
        st.markdown(
            '<div style="background:#fff;border:1px solid #E4DCCB;border-radius:18px;padding:18px;'
            'box-shadow:0 10px 30px rgba(60,50,30,.10);transform:rotate(1.5deg)">'
            '<div class="ll-eyebrow">SAMPLE TOWN COUNCIL</div>'
            '<div style="font-family:Georgia,serif;font-size:.85em;color:#555;line-height:1.7">'
            'Please make full payment <mark class="ll-mark focus">by 15 January 2027</mark> to avoid further action…</div>'
            f'<div class="ll-chips" style="margin-top:10px"><span class="ll-chip ok">{e(t("b_stated"))}</span>'
            f'<span class="ll-chip due">📅 15 Jan 2027</span></div></div>', unsafe_allow_html=True)

ui.section(t("w_why"))
feats = [("f1", "🧾"), ("f2", "📱"), ("f3", "👨‍👩‍👧"), ("f4", "🛡️")]
cols = st.columns(4)
for col, (key, icon) in zip(cols, feats):
    with col, ui.card(f"feature_{key}"):
        st.markdown(f'<div style="font-size:1.8em">{icon}</div><div style="font-weight:800;margin:4px 0">{e(t(key + "_t"))}</div>'
                    f'<div class="ll-muted" style="font-size:.9em">{e(t(key + "_d"))}</div>', unsafe_allow_html=True)

ui.section(t("w_how"))
with ui.card("how"):
    for i, key in enumerate(["w_step1", "w_step2", "w_step3"], 1):
        st.markdown(f"**{i}.** {t(key)}")
