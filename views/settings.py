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
        sizes = ["normal", "large", "xl"]
        size = st.radio(t("s_size"), sizes, index=sizes.index(s["size"]), format_func=lambda k: t("size_" + k),
                        horizontal=True, label_visibility="collapsed", key="size_pick")
        if size != s["size"]:
            ui.save_settings(size=size)
            st.rerun()
    with ui.card("s_voice", t("s_voice")):
        rates = {0.7: t("speed_slow"), 0.85: t("speed_normal"), 1.0: t("speed_fast")}
        rate = st.radio(t("s_voice"), list(rates), index=list(rates).index(s["rate"]) if s["rate"] in rates else 1,
                        format_func=rates.get, horizontal=True, label_visibility="collapsed", key="rate_pick")
        if rate != s["rate"]:
            ui.save_settings(rate=rate)
            st.rerun()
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
    try:
        from urllib.parse import urlsplit
        u = urlsplit(st.context.url)
        st.code(f"{u.scheme}://{u.netloc}/home?space={ui.space()}", language=None)
    except Exception:
        pass
    st.markdown(t("s_privacy_list"))
    with st.expander("🗑️ " + t("s_delete_all")):
        st.markdown(t("s_delete_d"))
        if st.button(t("s_delete_confirm"), type="primary"):
            storage.delete_space_data(ui.space())
            st.session_state["unmask"] = {}
            st.session_state.pop("letter", None)
            st.success(t("s_deleted"))
