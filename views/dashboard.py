"""Home dashboard and entry points for reading a letter."""
from datetime import date
from urllib.parse import quote

import streamlit as st

from letterlens import design, storage, ui
from letterlens.ui import e, md, t
from words import COPY

state = st.session_state
letters = ui.letters()
# Uploaded letters explained in another language: explain the recent ones again now, so
# Home isn't a mix of languages (samples and earlier explanations already switched above).
stale = [L for L in letters[:6] if L["result"].get("lang") != ui.lang() and L["result"].get("source") != "sample"]
if stale and ui.ai_ready():
    changed = False
    with st.spinner(t("a_translating", lang=ui.LANG_LABELS[ui.lang()])):
        for L in stale:
            try:
                changed = bool(ui.explain_again(L)) or changed
            except Exception:   # keep Home working; the letter page shows why if it fails again
                pass
    if changed:
        letters = ui.letters()
deadlines = [d for d in ui.letter_deadlines(letters) if not d["done"]]
pending = [(letter, i, step) for letter in letters
           for i, step in enumerate(letter["result"]["steps"]) if i not in letter["done"]]
shared = {share["letter"] for share in storage.list_shares(ui.space()) if "deadlines" in share["fields"]}
labels = {key: values[state.lang] for key, values in COPY.items()}
greeting = labels["hello"].format(name=state.display_name) if state.display_name else t("d_hello")


def heading(icon, key):
    st.markdown(f"### :material/{icon}: {t(key)}")


design.heading(greeting, t("d_sub"), "hello")

left, right = st.columns([1.15, 1], gap="medium")
with left, st.container(key="dashboard_actions"):
    st.subheader(t("d_upload_t"), anchor=False)
    if st.button(labels["camera"], icon=":material/photo_camera:", key="camera",
                 type="primary", width="stretch"):
        ui.go("upload", source="camera")
    if st.button(labels["gallery"], icon=":material/image:", key="gallery", width="stretch"):
        ui.go("upload", source="gallery")
    if st.button(labels["demo"], icon=":material/description:", key="demo",
                 type="tertiary", width="stretch"):
        ui.go("upload", sample="payment")

with right, ui.card("deadlines"):
    heading("event", "d_deadlines")
    if not deadlines:
        st.write(t("d_no_deadlines"))
    for d in deadlines[:4]:
        label, cls = ui.due_label(d["date"])
        st.markdown(f"**{md(d['title'])}**")
        ui.chips((ui.fmt_date(d["date"]), ""), (label, cls),
                 (t("sample_tag"), "muted") if d["letter"]["result"]["source"] == "sample" else ("", ""))
        soon = (date.fromisoformat(d["date"]) - date.today()).days <= ui.settings()["remind_days"]
        if soon and d["letter"]["result"]["source"] != "sample" and ui.settings()["family_alerts"] and d["letter"]["id"] in shared:
            msg = t("tell_family_msg", title=d["title"], date=ui.fmt_date(d["date"]))
            st.link_button(t("tell_family"), "https://wa.me/?text=" + quote(msg))
    if deadlines and st.button(t("nav_calendar"), icon=":material/arrow_forward:", key="dash_calendar"):
        ui.go("calendar")

with right:
    with ui.card("pending"):
        heading("checklist", "d_pending")
        if not pending:
            st.write(t("d_no_pending"))
        previous = None
        for letter, i, step in pending[:6]:
            if previous != letter["id"]:
                previous = letter["id"]
                prefix = t("sample_tag") + " · " if letter["result"]["source"] == "sample" else ""
                st.caption(md(prefix + letter["result"]["sender"]["name"]))
            if st.button(md(step["title"]), key=f"task_{letter['id']}_{i}",
                         icon=":material/arrow_forward:", width="stretch"):
                ui.go("plan", letter=letter["id"])

with left, ui.card("recent"):
    heading("mail", "d_recent")
    if not letters:
        st.write(t("d_none"))
    for index, letter in enumerate(letters[:6]):
        if index:
            st.divider()
        result = letter["result"]
        done, total = ui.progress(letter)
        st.html(f'<div class="ll-eyebrow">{e(ui.category(result["category"]))} · '
                f'{e(result["sender"]["name"])}</div><strong>{e(result["title"])}</strong>')
        risk = result["scam"]["level"]
        ui.chips((t("steps_done", done=done, total=total), "ok" if total and done == total else ""),
                 (t(f"scam_{risk}"), {"low": "ok", "caution": "warn", "high": "due"}[risk]),
                 (t("sample_tag"), "muted") if result["source"] == "sample" else ("", ""))
        if total:
            st.progress(done / total)
        if st.button(t("d_open"), key=f"open_{letter['id']}"):
            ui.go("analysis", letter=letter["id"])

with right:
    with ui.card("family_activity"):
        heading("group", "d_family")
        activity = storage.list_activity(ui.space(), 5)
        if not activity:
            st.write(t("d_no_family"))
        for item in activity:
            key = "f_reviewed" if item["kind"] == "reviewed" else "f_note"
            text = t(key, name=item["member_name"] or "?")
            if item["text"]:
                text += f' “{item["text"]}”'
            st.markdown(md(text))

st.html(f'<div class="privacy">{e(labels["privacy"])}</div>')
