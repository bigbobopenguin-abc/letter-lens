"""B. Dashboard: recent letters, deadlines, things to do, family activity."""

from datetime import date

import streamlit as st

from letterlens import storage, ui
from letterlens.ui import e, t

letters = storage.list_letters(ui.space())
deadlines = [d for d in ui.letter_deadlines(letters) if not d["done"]]
pending = [(L, i, s) for L in letters for i, s in enumerate(L["result"]["steps"]) if i not in L["done"]]
shares = storage.list_shares(ui.space())
shared_letters = {s["letter"] for s in shares if "deadlines" in s["fields"]}

st.markdown(f'<h1 style="margin-bottom:0">{e(t("d_hello"))}</h1><p class="ll-muted">{e(t("d_sub"))}</p>',
            unsafe_allow_html=True)

# Deadline alert: soon or overdue, with an optional "tell family" message.
soon = [d for d in deadlines if (date.fromisoformat(d["date"]) - date.today()).days <= ui.settings()["remind_days"]]
for d in soon[:2]:
    label, _ = ui.due_label(d["date"])
    with st.container(border=True, key=f"card_alert_{d['letter']['id']}_{d['index']}"):
        st.markdown(f"⏰ **{d['title']}** — {label} ({ui.fmt_date(d['date'])})")
        if ui.settings()["family_alerts"] and d["letter"]["id"] in shared_letters:
            from urllib.parse import quote
            msg = t("tell_family_msg", title=d["title"], date=ui.fmt_date(d["date"]))
            st.link_button("💬 " + t("tell_family"), "https://wa.me/?text=" + quote(msg))

top_l, top_r = st.columns([1, 1])
with top_l, ui.card("upload_cta"):
    st.markdown(f'<div class="ll-big">📷 {e(t("d_upload_t"))}</div><p class="ll-muted">{e(t("d_upload_b"))}</p>',
                unsafe_allow_html=True)
    if st.button(t("w_start"), type="primary", key="dash_upload"):
        ui.go("upload")
with top_r, ui.card("deadlines", t("d_deadlines")):
    if not deadlines:
        st.markdown(t("d_no_deadlines"))
    for d in deadlines[:4]:
        label, cls = ui.due_label(d["date"])
        st.markdown(f"**{d['title']}**")
        ui.chips((f"📅 {ui.fmt_date(d['date'])}", ""), (label, cls))

left, right = st.columns([3, 2])
with left:
    ui.section(t("d_recent"))
    if not letters:
        with ui.card("empty"):
            st.markdown(t("d_none"))
    for L in letters[:6]:
        r = L["result"]
        done, total = ui.progress(L)
        with ui.card(f"letter_{L['id']}"):
            st.markdown(f'<div class="ll-eyebrow">{e(ui.category(r["category"]))} · {e(r["sender"]["name"])}</div>'
                        f'<div style="font-weight:800;font-size:1.1em">{e(r["title"])}</div>', unsafe_allow_html=True)
            scam = r["scam"]["level"]
            ui.chips((t("steps_done", done=done, total=total), "ok" if total and done == total else ""),
                     ("🛡️ " + t(f"scam_{scam}"), {"low": "ok", "caution": "warn", "high": "due"}[scam]),
                     (t("sample_tag"), "muted") if r["source"] == "sample" else ("", ""))
            if total:
                st.progress(done / total)
            if st.button(t("d_open"), key=f"open_{L['id']}"):
                ui.go("analysis", letter=L["id"])
with right:
    ui.section(t("d_pending"))
    with ui.card("pending"):
        if not pending:
            st.markdown(t("d_no_pending"))
        for L, i, s in pending[:6]:
            st.markdown(f"⬜ {s['title']}")
        if pending and st.button(t("a_plan_btn"), key="dash_plan"):
            ui.go("plan", letter=pending[0][0]["id"])
    ui.section(t("d_family"))
    with ui.card("family_activity"):
        acts = storage.list_activity(ui.space(), 5)
        if not acts:
            st.markdown(t("d_no_family"))
        for a in acts:
            key = "f_reviewed" if a["kind"] == "reviewed" else "f_note"
            st.markdown(f"👨‍👩‍👧 {t(key, name=a['member_name'] or '?')}" + (f": “{a['text']}”" if a["text"] else ""))
