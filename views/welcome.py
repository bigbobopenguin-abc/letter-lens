"""A. Welcome page."""

import streamlit as st

from letterlens import design, ui
from letterlens.ui import e, t

design.heading(t("w_title"), t("w_sub"), "hello")
with ui.card("hero"):
    b1, b2 = st.columns(2)
    if b1.button(t("w_start"), type="primary", width="stretch"):
        ui.go("upload")
    if b2.button(t("w_try"), width="stretch"):
        ui.go("upload", sample="payment")
    st.caption(t("w_private"))

ui.section(t("ab_problem_t"))
with ui.card("problem"):
    st.markdown(t("ab_problem"))

ui.section(t("w_why"))
feats = [("f1", "🧾"), ("f4", "🛡️"), ("f6", "📞"), ("f5", "🎤"), ("f2", "📱"), ("f3", "👨‍👩‍👧")]
cols = st.columns(3) + st.columns(3)
for col, (key, icon) in zip(cols, feats):
    with col, ui.card(f"feature_{key}"):
        st.markdown(f'<div style="font-size:1.8em">{icon}</div><div style="font-weight:800;margin:4px 0">{e(t(key + "_t"))}</div>'
                    f'<div class="ll-muted" style="font-size:.9em">{e(t(key + "_d"))}</div>', unsafe_allow_html=True)

ui.section(t("w_how"))
with ui.card("how"):
    for i, key in enumerate(["w_step1", "w_step2", "w_step3"], 1):
        st.markdown(f"**{i}.** {t(key)}")

ui.section(t("ab_privacy_t"))
flow = [("1", "📷", "ab_p1"), ("2", "🗑️", "ab_p2"), ("3", "🙈", "ab_p3"), ("4", "🤖", "ab_p4")]
cols = st.columns(4)
for col, (n, icon, key) in zip(cols, flow):
    with col, ui.card(f"privacy_{n}"):
        st.markdown(f'<div class="ab-step"><span>{n}</span>{icon}</div><div style="font-weight:800;margin:6px 0 4px">{e(t(key + "_t"))}</div>'
                    f'<div class="ll-muted" style="font-size:.9em">{e(t(key))}</div>', unsafe_allow_html=True)

ui.section(t("ab_limits_t"))
with ui.card("limits"):
    st.markdown(t("ab_limits"))

ui.section(t("ab_team_t"))
with ui.card("team"):
    st.markdown(t("ab_team"))
