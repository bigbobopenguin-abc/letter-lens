"""I. Settings: one full page, each part explained in a sentence.

You (name, language, text size, motion) · Reading aloud (speed + test) · Help (How it works,
setup again) · Reminders · AI status · Privacy (private link, delete) · Log out.
"""

import streamlit as st

import preferences
from letterlens import config, design, storage, ui
from letterlens.ui import t
from words import COPY

s = ui.settings()
state = st.session_state


def word(key: str) -> str:
    return COPY[key][state.get("lang", 0)]


def save_name() -> None:
    state.display_name = state.get("settings_name", "").strip()[:40]
    preferences.remember()


def save_motion() -> None:
    state.reduced = bool(state.get("settings_motion"))
    preferences.remember()


design.heading(t("s_title"), state="focus")

left, right = st.columns(2)
with left:
    with ui.card("s_you", t("s_you")):
        st.text_input(word("name"), value=state.get("display_name", ""), max_chars=40, key="settings_name",
                      placeholder=word("nickname"), on_change=save_name)
        st.markdown(f"**{t('s_lang')}**")
        ui.lang_switch("lang_settings")
        st.markdown(f"**{t('s_size')}**")
        ui.setting_pills(t("s_size"), ["normal", "large", "xl"], s["size"], "size", "size_pick",
                         lambda k: t("size_" + k))
        st.toggle(word("motion"), value=bool(state.get("reduced")), key="settings_motion", on_change=save_motion)
        st.caption(t("s_motion_d"))

    with ui.card("s_voice", t("s_voice")):
        st.markdown(t("s_voice_d"))
        ui.setting_pills(t("s_voice"), list(ui.SPEEDS), ui.speed(), "speed", "speed_pick",
                         lambda k: t({"slow": "speed_slow", "normal": "speed_normal", "fast": "speed_fast"}[k]))
        ui.read_aloud(t("s_voice_test"))

with right:
    with ui.card("s_help", t("s_help")):
        st.markdown(t("s_help_d"))
        if st.button(t("s_how_btn"), type="primary", width="stretch", key="how_it_works"):
            ui.go("about")
        if st.button(t("ob_redo"), width="stretch", key="setup_again"):
            ui.save_settings(setup_done=False)
            state["ob_step"] = 1
            ui.go("dashboard")

    with ui.card("s_notify", t("s_notify")):
        days = st.select_slider(t("s_remind_days"), options=[1, 2, 3, 5, 7, 14], value=s["remind_days"])
        alerts = st.toggle(t("s_family_notify"), value=s["family_alerts"])
        if days != s["remind_days"] or alerts != s["family_alerts"]:
            ui.save_settings(remind_days=days, family_alerts=alerts)
            st.toast(t("s_saved"))

    with ui.card("s_ai", t("s_about_ai")):
        st.markdown(t("s_ai_on", model=config.MODEL) if ui.ai_ready() else t("s_ai_off"))
        st.markdown(t("s_store_online") if storage.backend() == "postgres" else t("s_store_local"))

ui.section(t("s_privacy"))
with ui.card("s_privacy"):
    st.markdown(f"**{t('s_link')}**")
    st.caption(t("s_link_d"))
    if ui.private_link():
        st.code(ui.private_link(), language=None)
    st.markdown(t("s_privacy_list"))
    with st.expander("🗑️ " + t("s_delete_all")):
        st.markdown(t("s_delete_d"))
        if st.button(t("s_delete_confirm"), type="primary"):
            storage.delete_space_data(ui.space())
            state["unmask"] = {}
            state.pop("letter", None)
            st.success(t("s_deleted"))

with ui.card("s_logout"):
    st.caption(t("s_logout_d"))
    st.button(word("logout"), icon=":material/logout:", key="logout", width="stretch",
              on_click=preferences.logout)
