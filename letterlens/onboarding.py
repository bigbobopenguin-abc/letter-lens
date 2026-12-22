"""First-time setup: language, text size, reading speed, then save the private link.

Big buttons, one choice per row, few words. Shown on the welcome page until finished.
"""

from urllib.parse import quote

import streamlit as st

from letterlens import design, storage, ui
from letterlens.i18n import LANG_LABELS
from letterlens.ui import e, t

# Shown before a language is chosen, so it is written in all four.
LANG_TITLE = "Choose your language<br>选择语言<br>Pilih bahasa<br>மொழியைத் தேர்ந்தெடுக்கவும்"


def needed() -> bool:
    """New households, or a redo from Settings. Older households with letters skip it."""
    s = ui.settings()
    if "setup_done" in s:          # finished, or asked to redo it from Settings
        return not s["setup_done"]
    return not storage.list_letters(ui.space())


def _step(n: int) -> None:
    st.session_state["ob_step"] = n


def _pick(field: str, value, next_step: int | None = None) -> None:
    ui.save_settings(**{field: value})
    if next_step is not None:
        _step(next_step)


def _finish() -> None:
    ui.save_settings(setup_done=True)
    st.session_state.pop("ob_step", None)


def _choices(options: dict, field: str, current, key: str, next_step: int | None = None) -> None:
    """One full-width button per option; the current one gets a light box and a tick,
    so it never looks like the solid "Next" button."""
    for value, label in options.items():
        picked = value == current
        with st.container(key=("choice_on_" if picked else "choice_") + f"{key}_{value}"):
            st.button(label, key=f"{key}_{value}", width="stretch",
                      on_click=_pick, args=(field, value, next_step))


def _nav(back: int | None, next_step: int | None) -> None:
    left, right = st.columns(2)
    if back is not None:
        left.button(t("g_back"), key=f"ob_back_{back}", width="stretch", on_click=_step, args=(back,))
    if next_step is not None:
        right.button(t("g_next"), key=f"ob_next_{next_step}", type="primary", width="stretch",
                     on_click=_step, args=(next_step,))


def show() -> None:
    step = st.session_state.setdefault("ob_step", 1)
    s = ui.settings()
    design.heading(t("ob_step", n=step + 1), state=("hello", "focus", "bounce", "notice")[step])
    with st.container(key="onboard_wrap"), ui.card("onboard"):
        st.progress((step + 1) / 4)

        if step == 0:
            st.markdown(f'<div class="ll-big" style="line-height:1.5">{LANG_TITLE}</div>', unsafe_allow_html=True)
            _choices(dict(LANG_LABELS), "lang", s["lang"], "ob_lang", next_step=1)

        elif step == 1:
            st.markdown(f'<div class="ll-big">{e(t("ob_size_t"))}</div>', unsafe_allow_html=True)
            _choices({k: f'{"A" * (i + 1)}  {t("size_" + k)}' for i, k in enumerate(["normal", "large", "xl"])},
                     "size", s["size"], "ob_size")
            st.markdown(f'<div class="ll-quote" style="margin-top:8px;font-size:var(--body);line-height:1.5">{e(t("ob_size_preview"))}</div>',
                        unsafe_allow_html=True)
            _nav(0, 2)

        elif step == 2:
            st.markdown(f'<div class="ll-big">{e(t("ob_speed_t"))}</div>', unsafe_allow_html=True)
            st.caption(t("ob_speed_d"))
            names = {"slow": "speed_slow", "normal": "speed_normal", "fast": "speed_fast"}
            _choices({k: t(v) for k, v in names.items()}, "speed", ui.speed(), "ob_speed")
            ui.read_aloud(t("s_voice_test"))
            _nav(1, 3)

        else:
            st.markdown(f'<div class="ll-big">🔒 {e(t("ob_link_t"))}</div>', unsafe_allow_html=True)
            st.markdown(t("ob_link_d"))
            link = ui.private_link()
            if link:
                st.code(link, language=None)
                st.caption(t("ob_copy"))
                st.link_button(t("ob_wa"), "https://wa.me/?text=" + quote(t("ob_wa_msg", link=link)),
                               width="stretch")
            st.caption("📱 " + t("ob_home"))
            st.button(t("ob_done"), key="ob_done", type="primary", width="stretch", on_click=_finish)
            _nav(2, None)
