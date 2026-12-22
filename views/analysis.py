"""D. Letter analysis: sender, simple explanation with evidence, details, scam check, original text."""

import streamlit as st

from urllib.parse import quote

from letterlens import ask, design, analysis, evidence, family, official, pii, storage, ui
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

# ---- language changed since this was explained? (samples and earlier versions switch by themselves)
if r["lang"] != ui.lang():
    with ui.card("relang"):
        st.markdown(t("a_lang_changed", lang=ui.LANG_LABELS[r["lang"]]))
        if r["source"] != "sample" and ui.ai_ready():
            if st.button(t("a_reexplain", lang=ui.LANG_LABELS[ui.lang()]), type="primary"):
                try:
                    with st.spinner(t("a_translating", lang=ui.LANG_LABELS[ui.lang()])):
                        if ui.explain_again(L, retry=True):
                            st.rerun()
                except Exception:
                    pass
            if problem := st.session_state.get(f"relang_failed_{L['id']}_{ui.lang()}"):
                st.error(problem)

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
        # The letter-specific advice if there is one, otherwise the general advice (never both: they repeat).
        generic = t("scam_high_advice") if scam["level"] == "high" else t("scam_caution_advice")
        st.markdown(f"**{t('scam_next')}:** {md(scam['advice']) if scam['advice'] else generic}")
    if scam["indicators"]:
        # One heading per kind of warning sign, with all its quotes underneath (not the same heading 3 times).
        groups = {}
        for ind in scam["indicators"]:
            groups.setdefault(ind["type"], []).append(ind)
        with st.expander(t("scam_trigger", n=len(groups)), expanded=scam["level"] == "high"):
            for kind, items in groups.items():
                st.markdown(f"**⚠️ {t('ind_' + kind)}**")
                for ind in items:
                    if ind.get("quote"):
                        st.markdown(f'<div class="ll-quote">“{ui.placeholders_html(ind["quote"])}”'
                                    f'<small>{e(t("proof_page", n=ind["page"]))}</small></div>', unsafe_allow_html=True)
                whys = list(dict.fromkeys(ind.get("why") or t("whyr_" + kind) for ind in items))
                for why in whys:
                    st.markdown(f"{t('scam_why')}: {md(why)}")

# ---- call to check: the REAL number for the agency, never one printed in a risky letter
if numbers := official.call_list(r):
    risky = scam["level"] != "low"
    with ui.card("call", "📞 " + t("call_title")):
        st.markdown(f"**{t('call_risky')}**" if risky else t("call_normal"))
        rows = []
        main = next((a for a in numbers if a["id"] != "scamshield"), None)
        for a in numbers:
            note = t("call_scamshield") if a["id"] == "scamshield" else (
                t("call_claims", name=a["name"]) if risky and a is main else a["hours"])
            rows.append(f'<a class="ll-dial" href="{official.tel(a["phone"])}">'
                        f'<span class="ic"></span><span><b>{e(a["name"])}</b><big>{e(a["phone"])}</big>'
                        f'<small>{e(note)}</small></span></a>')
        st.html("".join(rows))
        if risky and (odd := official.unofficial_numbers(r)):
            st.warning(t("call_not_official", numbers=", ".join(odd)))
        st.caption(t("call_checked"))

# ---- ask about this letter: speak or type a question, or tap a quick one
history = st.session_state.setdefault(f"qa_{L['id']}_{ui.lang()}", [])   # this session only; never saved
with ui.card("ask", "🎤 " + t("ask_title")):
    st.markdown(t("ask_hint"))
    heard = ui.listen(f"mic_{L['id']}")
    with st.container(key="ask_quick", horizontal=True, wrap=True, gap="small"):
        for kind in ask.QUICK:
            if st.button(t("ask_q_" + kind), key=f"askq_{kind}"):
                history.append(ask.quick(r, kind, t))
    with st.form(f"ask_form_{L['id']}", clear_on_submit=True, border=False):
        typed = st.text_input(t("ask_type"), max_chars=300)
        sent = st.form_submit_button(t("ask_send"), icon=":material/send:")
    question = (heard or (typed if sent else "") or "").strip()
    if question:
        if not ui.ai_ready():
            st.info(t("ask_needs_ai"))
        else:
            try:
                with st.spinner(t("ask_thinking")):
                    history.append(ask.ask(r, question, ui.lang()))
            except pii.PrivacyHold as err:
                st.warning(str(err))
            except analysis.AnalysisError as err:
                st.error(str(err))
    for n, item in enumerate(reversed(history[-4:])):
        st.markdown(f'<div class="ask-q">{e(t("ask_you"))}: “{ui.placeholders_html(item["question"])}”</div>'
                    f'<div class="ask-a">{ui.placeholders_html(item["answer"])}</div>', unsafe_allow_html=True)
        if item["covered"]:
            ui.chips((t("b_stated"), "ok"))
            ui.evidence_button(r, item, f"ask_{len(history) - n}")
        elif item["source"] == "ai":
            st.caption(t("ask_not_covered"))
        if n == 0:
            ui.read_aloud(item["answer"], ui.lang())
    if history and st.button(t("ask_clear"), key="ask_clear", type="tertiary"):
        history.clear()
        st.rerun()
    st.caption(t("ask_private"))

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

# ---- send to family on WhatsApp: preview first, the person picks the contact in WhatsApp
message = family.quick_message(L, t, ui.fmt_date)
with ui.card("wa", "💬 " + t("wa_title")):
    st.markdown(t("wa_hint"))
    st.html(f'<div class="ll-wa">{e(message)}</div>')
    st.link_button(t("f_send_wa"), "https://wa.me/?text=" + quote(message), type="primary", use_container_width=True)
    st.caption("🔒 " + t("f_never"))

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
