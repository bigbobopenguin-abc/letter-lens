"""F. 'Show me how': a step-by-step phone walkthrough with illustrative screens."""

import streamlit as st

from letterlens import ui
from letterlens.guides import GUIDES
from letterlens.ui import e, t

L = ui.current_letter()
step_index = st.query_params.get("step")
if not L or step_index is None or not step_index.isdigit() or int(step_index) >= len(L["result"]["steps"]):
    st.info(t("g_none"))
    st.stop()
r = L["result"]
action = r["steps"][int(step_index)]
guide = GUIDES.get(action.get("guide"))
if not guide:
    st.info(t("g_none"))
    st.stop()

lang = ui.lang()
steps = guide["steps"]
pos_key = f"guide_pos_{L['id']}_{step_index}"
pos = min(st.session_state.get(pos_key, 0), len(steps) - 1)
step = steps[pos]

# Things from the letter that help on the phone (placeholders unless shown on this phone).
reveal = st.session_state.get("reveal_" + L["id"], False)
mapping = st.session_state["unmask"].get(L["id"], {})


def from_letter(value: str) -> str:
    if reveal:
        for ph, original in mapping.items():
            value = value.replace(ph, original)
    return value


values = {"quote": action["evidence"]["quote"] if action["tag"] == "stated" else ""}
for d in r["details"]:
    if d["kind"] in ("account", "reference") and "reference" not in values:
        values["reference"] = from_letter(d["value"])
    if d["kind"] == "amount" and "amount" not in values:
        values["amount"] = d["value"]
for c in r["contacts"]:
    values.setdefault(c["kind"], c["value"])

st.markdown(f'<div class="ll-eyebrow">{e(t("g_title"))} · {e(action["title"])}</div>'
            f'<h1 style="margin:.1em 0 .2em">{guide["icon"]} {e(guide["title"][lang])}</h1>', unsafe_allow_html=True)
st.progress((pos + 1) / len(steps), text=t("g_step", n=pos + 1, total=len(steps)))

phone, words = st.columns([2, 3], vertical_alignment="center")
with phone:
    st.markdown(ui.phone_screen(step["screen"], values), unsafe_allow_html=True)
with words:
    with ui.card(f"guide_{pos}", t("g_step", n=pos + 1, total=len(steps))):
        if step.get("warning"):
            st.markdown(f'<div class="ll-warnscreen" style="text-align:left">⚠️ {e(t("g_stop"))}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="ll-big" style="margin:.3em 0">{e(step["title"][lang])}</div>', unsafe_allow_html=True)
        st.markdown(step["text"][lang])
        if step["screen"]["kind"] == "letter" and values["quote"]:
            st.markdown(f'<div class="ll-quote">“{ui.placeholders_html(values["quote"])}”<small>{e(t("g_from_letter"))}</small></div>',
                        unsafe_allow_html=True)
        if step["screen"]["kind"] in ("form", "warning") and (values.get("reference") or values.get("amount")):
            st.markdown(f"**{t('g_need')}** ({t('g_from_letter')}):")
            if values.get("amount"):
                st.markdown(f"- {t('g_field_amount')}: **{values['amount']}**")
            if values.get("reference"):
                st.markdown(f'- {e(t("g_field_ref"))}: <b>{ui.placeholders_html(values["reference"])}</b>', unsafe_allow_html=True)
                if mapping:
                    st.toggle(t("g_reveal"), key="reveal_" + L["id"], help=t("g_reveal_help"))
                else:
                    st.caption(t("g_see_letter"))
        if step["screen"]["kind"] == "call" and values.get("phone"):
            st.markdown(f"📞 **{values['phone']}** ({t('g_from_letter')})")
        ui.read_aloud(f"{step['title'][lang]}. {step['text'][lang]}")

b1, b2, b3 = st.columns(3)
if b1.button(t("g_back"), disabled=pos == 0, width="stretch"):
    st.session_state[pos_key] = pos - 1
    st.rerun()
if pos < len(steps) - 1:
    if b3.button(t("g_next"), type="primary", width="stretch"):
        st.session_state[pos_key] = pos + 1
        st.rerun()
elif b3.button(t("g_finish"), type="primary", width="stretch"):
    st.session_state[pos_key] = 0
    ui.go("plan", letter=L["id"])
if b2.button(t("g_exit"), width="stretch"):
    ui.go("plan", letter=L["id"])
st.caption("ℹ️ " + t("g_disclaimer"))
