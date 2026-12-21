"""I. Settings: language, text size, voice, reminders, privacy."""

import streamlit as st

from letterlens import config, storage, ui
from letterlens.i18n import LANG_LABELS
from letterlens.ui import e, t

s = ui.settings()
st.markdown(f'<h1>{e(t("s_title"))}</h1>', unsafe_allow_html=True)

left, right = st.columns(2)
with left:
    with ui.card("s_lang", t("s_lang")):
        ui.lang_switch("lang_settings")
    with ui.card("s_size", t("s_size")):
        ui.setting_pills(t("s_size"), ["normal", "large", "xl"], s["size"], "size", "size_pick",
                         lambda k: t("size_" + k))
    with ui.card("s_voice", t("s_voice")):
        ui.setting_pills(t("s_voice"), list(ui.SPEEDS), ui.speed(), "speed", "speed_pick",
                         lambda k: t({"slow": "speed_slow", "normal": "speed_normal", "fast": "speed_fast"}[k]))
        ui.read_aloud(t("s_voice_test"))
with right:
    with ui.card("s_notify", t("s_notify")):
        days = st.select_slider(t("s_remind_days"), options=[1, 2, 3, 5, 7, 14], value=s["remind_days"])
        alerts = st.toggle(t("s_family_notify"), value=s["family_alerts"])
        if days != s["remind_days"] or alerts != s["family_alerts"]:
            ui.save_settings(remind_days=days, family_alerts=alerts)
            st.toast(t("s_saved"))
    with ui.card("s_ai", t("s_about_ai")):
        st.markdown(t("s_ai_on", model=config.MODEL) if ui.ai_ready() else t("s_ai_off"))

ui.section(t("s_privacy"))
with ui.card("s_privacy"):
    st.markdown(f"**{t('s_link')}**")
    st.caption(t("s_link_d"))
    if ui.private_link():
        st.code(ui.private_link(), language=None)
    if st.button(t("ob_redo")):
        ui.save_settings(setup_done=False)
        st.session_state["ob_step"] = 0
        ui.go("welcome")
    st.markdown(t("s_privacy_list"))
    with st.expander("🗑️ " + t("s_delete_all")):
        st.markdown(t("s_delete_d"))
        if st.button(t("s_delete_confirm"), type="primary"):
            storage.delete_space_data(ui.space())
            st.session_state["unmask"] = {}
            st.session_state.pop("letter", None)
            st.success(t("s_deleted"))
