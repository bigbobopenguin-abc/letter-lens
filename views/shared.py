"""What a family helper sees from a share link: only the ticked parts, read-only, plus review and notes."""

import streamlit as st

from letterlens import deadlines, family, storage, ui
from letterlens.ui import e, md, t

token = st.query_params.get("share", "")
shared = storage.open_share(token)
st.markdown('<div class="ll-brand"><div class="ll-logo">🔍</div>Letter Lens</div>', unsafe_allow_html=True)
if not shared:
    st.error(t("sv_invalid"))
    st.stop()

# Show it in the owner's language unless the helper picks another.
st.session_state["settings"] = {**shared["settings"], "lang": st.session_state.get("sv_lang", shared["settings"]["lang"])}
codes = list(ui.LANG_LABELS)
pick = st.radio("lang", codes, index=codes.index(ui.lang()), format_func=ui.LANG_LABELS.get, horizontal=True,
                label_visibility="collapsed", key="sv_lang_pick")
if pick != ui.lang():
    st.session_state["sv_lang"] = pick
    st.rerun()

view = family.shared_view(shared["letter"], shared["share"]["fields"])
st.markdown(f'<h1 style="margin-bottom:0">{e(t("sv_title"))}</h1><p class="ll-muted">{e(t("sv_sub"))}</p>',
            unsafe_allow_html=True)
st.markdown(f'<div class="ll-chips"><span class="ll-chip ok">🔒 {e(t("f_never"))}</span></div>', unsafe_allow_html=True)
if view["source"] == "sample":
    st.markdown(f'<div class="ll-demo">🧪 {e(t("demo_sample_note"))}</div>', unsafe_allow_html=True)

with ui.card("sv_letter", t("a_from")):
    st.markdown(f'<div class="ll-big">{e(view["sender"])}</div>', unsafe_allow_html=True)
    st.markdown(f"**{md(view['title'])}**")
    if "scam" in view:
        ui.chips(("🛡️ " + t("scam_" + view["scam"]), {"low": "ok", "caution": "warn", "high": "due"}[view["scam"]]))
    for line in view.get("summary", []):
        st.markdown(md(line))

if "actions" in view:
    with ui.card("sv_actions", t("p_title")):
        done = sum(a["done"] for a in view["actions"])
        st.progress(done / len(view["actions"]) if view["actions"] else 1.0, text=t("p_progress", done=done, total=len(view["actions"])))
        for a in view["actions"]:
            due = ""
            if a.get("deadline") and a["deadline"]["status"] == "confirmed":
                due = f" — 📅 {ui.fmt_date(a['deadline']['date'])}"
            st.markdown(f"{'✅' if a['done'] else '⬜'} {md(a['title'])}{due}")
for key, title in (("amounts", "fld_amounts"), ("refs", "fld_refs")):
    if view.get(key):
        with ui.card(f"sv_{key}", t(title)):
            for a in view[key]:
                st.markdown(f'**{e(a["label"])}:** {ui.placeholders_html(a["value"])}', unsafe_allow_html=True)
if view.get("contacts"):
    with ui.card("sv_contacts", t("fld_contacts")):
        for c in view["contacts"]:
            st.markdown(f"- {md(c)}")
if view.get("deadlines"):
    st.download_button("🗓️ " + t("sv_ics"),
                       deadlines.make_ics([(f"{token[:8]}-{i}", d["title"], d["date"]) for i, d in enumerate(view["deadlines"])],
                                          shared["settings"]["remind_days"]),
                       file_name="letter-lens-family.ics", mime="text/calendar")

with ui.card("sv_help", t("sv_help")):
    if st.button(t("sv_reviewed_btn"), type="primary"):
        storage.add_activity(token, "reviewed")
        st.success(t("sv_thanks"))
    with st.form("note", clear_on_submit=True, border=False):
        note = st.text_area(t("sv_note"), max_chars=500)
        if st.form_submit_button(t("sv_send")) and note.strip():
            storage.add_activity(token, "note", note)
            st.success(t("sv_thanks"))
