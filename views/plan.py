"""E. Action plan: ordered steps with evidence, priority, deadline, completion and 'Show me how'."""

import streamlit as st

from letterlens import deadlines, storage, ui
from letterlens.guides import GUIDES
from letterlens.ui import e, md, t

L = ui.current_letter()
if not L:
    st.info(t("no_letter"))
    st.stop()
r = L["result"]
ui.demo_banner(r)


def toggle(index: int) -> None:
    done = set(L["done"])
    done.symmetric_difference_update({index})
    storage.set_done(ui.space(), L["id"], list(done))


done, total = ui.progress(L)
st.markdown(f'<h1 style="margin-bottom:0">{e(t("p_title"))}</h1><p class="ll-muted">{e(r["title"])} · {e(r["sender"]["name"])}</p>',
            unsafe_allow_html=True)
with ui.card("progress"):
    st.markdown(f'<div class="ll-big">{e(t("p_progress", done=done, total=total))}</div>', unsafe_allow_html=True)
    st.progress(done / total if total else 1.0)
    if total and done == total:
        st.success(t("p_all_done"))

if not r["steps"]:
    with ui.card("none"):
        st.markdown(t("p_none"))

for i, s in enumerate(r["steps"]):
    is_done = i in L["done"]
    with ui.card(f"{'stepdone' if is_done else 'step'}_{i}", t("p_step", n=i + 1)):
        top, tick = st.columns([5, 1], vertical_alignment="center")
        with top:
            st.markdown(f'<div style="font-weight:800;font-size:1.15em">{e(s["title"])}</div>', unsafe_allow_html=True)
        with tick:
            st.checkbox(t("p_mark"), value=is_done, key=f"done_{L['id']}_{i}", on_change=toggle, args=(i,))
        st.markdown(md(s["explanation"]))
        dl = s["deadline"]
        due = []
        if dl["status"] == "confirmed":
            label, cls = ui.due_label(dl["date"])
            due = [(f"📅 {t('p_by', date=ui.fmt_date(dl['date']))}", ""), (label, cls if not is_done else "")]
        elif dl["status"] == "unclear":
            due = [(f"📅 {t('p_date_unclear')}", "warn")]
        ui.chips((t("p_priority_" + s["priority"]), s["priority"]), ui.label_chip(s["tag"]), *due)
        if s["tag"] == "stated":
            st.markdown(f'<div class="ll-quote">“{ui.placeholders_html(s["evidence"]["quote"])}”'
                        f'<small>{e(t("proof_page", n=s["evidence"]["page"]))}</small></div>', unsafe_allow_html=True)
        b1, b2, b3 = st.columns([2, 2, 2])
        with b1:
            ui.evidence_button(r, s, f"step_{i}")
        if s.get("guide", "none") in GUIDES:
            if b2.button(t("p_show_how"), key=f"how_{i}", type="primary"):
                ui.go("guide", letter=L["id"], step=str(i))
        if dl["status"] == "confirmed":
            b3.download_button(t("p_reminder"), deadlines.make_ics([(f"{L['id']}-{i}", s["title"], dl["date"])],
                                                                   ui.settings()["remind_days"]),
                               file_name=f"letter-lens-{i + 1}.ics", mime="text/calendar", key=f"ics_{i}")

if r["needs_check"]:
    ui.section("⚠️ " + t("p_needs_check_t"))
    st.caption(t("p_needs_check_d"))
    for i, s in enumerate(r["needs_check"]):
        with ui.card(f"needs_{i}"):
            st.markdown(f"~~{md(s['title'])}~~")
            reason = t("p_reason_amount", amounts=", ".join(s["amounts_not_in_letter"])) if s["amounts_not_in_letter"] \
                else t("p_reason_quote")
            ui.chips((t("b_verify"), "warn"))
            st.caption(reason)

acts = [a for a in storage.list_activity(ui.space(), 50) if a["letter"] == L["id"]]
if acts:
    ui.section(t("d_family"))
    with ui.card("plan_family"):
        for a in acts[:5]:
            key = "f_reviewed" if a["kind"] == "reviewed" else "f_note"
            st.markdown(f"👨‍👩‍👧 {t(key, name=md(a['member_name'] or '?'))}" + (f": “{md(a['text'])}”" if a["text"] else ""))

c1, c2 = st.columns(2)
if c1.button("👨‍👩‍👧 " + t("p_ask_family"), width="stretch"):
    ui.go("family", letter=L["id"])
if c2.button("📄 " + t("p_back_letter"), width="stretch"):
    ui.go("analysis", letter=L["id"])
