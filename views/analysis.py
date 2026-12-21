"""D. Letter analysis: sender, simple explanation with evidence, details, scam check, original text."""

import streamlit as st

from letterlens import design, analysis, evidence, storage, ui
from letterlens.ui import e, md, t

L = ui.current_letter()
if not L:
    st.info(t("no_letter"))
    if st.button(t("w_start"), type="primary"):
        ui.go("upload")
    st.stop()
r = L["result"]
design.heading(t("nav_letter"), r["title"], "notice" if r["scam"]["level"] != "low" else "hello")
ui.demo_banner(r)

# ---- language changed since this was explained?
if r["lang"] != ui.lang():
    with ui.card("relang"):
        st.markdown(t("a_lang_changed", lang=ui.LANG_LABELS[r["lang"]]))
        if r["source"] == "sample":
            from letterlens import samples
            if st.button(t("a_reexplain", lang=ui.LANG_LABELS[ui.lang()]), type="primary"):
                new = samples.sample_result(r["sample"], ui.lang())
                new["privacy"] = r.get("privacy")
                storage.replace_result(ui.space(), L["id"], new)
                st.rerun()
        elif ui.ai_ready():
            if st.button(t("a_reexplain", lang=ui.LANG_LABELS[ui.lang()]), type="primary"):
                with st.spinner(t("st2")):
                    try:
                        # The stored text is already hidden; the privacy check runs again inside analyse().
                        new = analysis.analyse(r["pages"], ui.lang(), r.get("reviewed_safe", []))
                        new["privacy"] = r.get("privacy")
                        storage.replace_result(ui.space(), L["id"], new)
                        st.rerun()
                    except Exception as err:  # message is safe: no letter text in it
                        st.error(str(err) if isinstance(err, analysis.AnalysisError) else t("pv_hold"))

# ---- header
sender_ok = evidence.is_backed(r["sender"]["evidence"])
with ui.card("from", t("a_from")):
    st.markdown(f'<div class="ll-big">{e(r["sender"]["name"])}</div>', unsafe_allow_html=True)
    ui.chips((ui.category(r["category"]), "info"),
             (t("action_yes") if r["action_required"] else t("action_no"), "due" if r["action_required"] else "ok"),
             (t("b_stated"), "ok") if sender_ok else (t("b_verify"), "warn"))


# ---- scam check (shown early: it matters most)
scam = r["scam"]
with ui.card(f"scam_{scam['level']}", "🛡️ " + t("scam_title")):
    icon = {"low": "✅", "caution": "⚠️", "high": "🚨"}[scam["level"]]
    st.markdown(f'<div class="ll-big">{icon} {e(t("scam_" + scam["level"]))}</div>', unsafe_allow_html=True)
    if scam["level"] == "low":
        st.markdown(t("scam_low_note"))
    else:
        st.markdown(f"**{t('scam_next')}:** {t('scam_high_advice') if scam['level'] == 'high' else t('scam_caution_advice')}")
        if scam["advice"]:
            st.markdown(md(scam["advice"]))
    if scam["indicators"]:
        with st.expander(t("scam_trigger", n=len(scam["indicators"])), expanded=scam["level"] == "high"):
            for ind in scam["indicators"]:
                st.markdown(f"**⚠️ {t('ind_' + ind['type'])}**")
                if ind.get("quote"):
                    st.markdown(f'<div class="ll-quote">“{ui.placeholders_html(ind["quote"])}”'
                                f'<small>{e(t("proof_page", n=ind["page"]))}</small></div>', unsafe_allow_html=True)
                why = ind.get("why") or t("whyr_" + ind["type"])
                st.markdown(f"{t('scam_why')}: {md(why)}")

# ---- the five questions
ui.section(t("a_explain"))
QUESTIONS = [("about", "q_about"), ("why", "q_why"), ("meaning", "q_meaning")]
for key, q in QUESTIONS:
    c = r["explain"][key]
    with ui.card(f"q_{key}", t(q)):
        st.markdown(md(c["text"]))
        ui.chips(ui.label_chip(c["tag"]))
        ui.evidence_button(r, c, f"ex_{key}")

with ui.card("q_todo", t("q_todo")):
    if r["steps"]:
        for i, s in enumerate(r["steps"], 1):
            st.markdown(f"**{i}.** {md(s['title'])}")
    else:
        st.markdown(t("p_none"))
    if st.button(t("a_plan_btn"), type="primary", key="to_plan"):
        ui.go("plan", letter=L["id"])

c = r["explain"]["if_no_action"]
with ui.card("q_if_no_action", t("q_if_not")):
    st.markdown(md(c["text"]) if c["tag"] != "not_stated" or c["text"] else t("b_not_stated"))
    ui.chips(ui.label_chip(c["tag"]))
    ui.evidence_button(r, c, "ex_if")

# ---- details and contacts
left, right = st.columns(2)
with left, ui.card("details", t("a_details")):
    if not r["details"]:
        st.markdown(t("b_not_stated"))
    for i, d in enumerate(r["details"]):
        st.markdown(f'**{e(d["label"])}:** {ui.placeholders_html(d["value"])}', unsafe_allow_html=True)
        ui.chips(ui.label_chip("stated" if evidence.is_backed(d["evidence"]) else "needs_check"))
        ui.evidence_button(r, d, f"det_{i}")
with right, ui.card("contacts", "☎️ " + t("a_contacts")):
    if not r["contacts"]:
        st.markdown(t("b_not_stated"))
    for i, c in enumerate(r["contacts"]):
        st.markdown(f"**{md(c['value'])}**")
        ui.chips(ui.label_chip("stated" if evidence.is_backed(c["evidence"]) else "needs_check"))
        ui.evidence_button(r, c, f"con_{i}")
    st.caption(t("a_contacts_note"))

if r["unclear"]:
    st.warning(f"**{t('a_unclear')}:** " + "; ".join(md(u) for u in r["unclear"]))

# ---- read aloud
spoken = " ".join([r["sender"]["name"] + "."] + [r["explain"][k]["text"] for k in ("about", "meaning")]
                  + [s["title"] + "." for s in r["steps"]])
with ui.card("listen"):
    ui.read_aloud(spoken, r["lang"])

# ---- original (hidden) text with evidence highlighted
ui.section(t("a_original"))
with ui.card("original"):
    st.caption("🔒 " + t("a_photo_gone"))
    for p in r["pages"]:
        if len(r["pages"]) > 1:
            st.markdown(f"**{t('proof_page', n=p['page'])}**")
        st.markdown(ui.doc_html(r, p), unsafe_allow_html=True)
    rep = r.get("privacy") or {}
    if rep:
        hidden = rep.get("summary", {}).get("mask", {})
        st.markdown(f"**{t('pv_report')}:** " + (", ".join(f"{t('pii_' + k)} × {n}" for k, n in hidden.items()) or "—"))
        ui.chips(*[(f"{t('proof_page', n=o['page'])}: {t('ocr_' + o['method'])}"
                    + (f" {int(o['confidence'])}%" if o["method"] == "ocr" else ""), "muted") for o in rep.get("ocr", [])])

st.caption(t("disclaimer"))
st.caption(t("read_by", model=r["model"]) if r["source"] == "ai" else t("demo_sample_note"))

with st.expander("🗑️ " + t("a_delete")):
    st.markdown(t("a_delete_d"))
    if st.button(t("a_delete"), key="del_letter"):
        storage.delete_letter(ui.space(), L["id"])
        st.session_state.pop("letter", None)
        st.session_state["unmask"].pop(L["id"], None)
        st.toast(t("a_deleted"))
        ui.go("dashboard")
