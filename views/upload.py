"""C. Add a letter: upload or camera -> read on our server -> hide personal details -> review if
unsure -> only then send the hidden text to the AI.
"""

import streamlit as st

from pathlib import Path

from letterlens import design

from reading import reading_scene
from words import COPY
from letterlens import config, analysis, documents, ocr, pii, safety, samples, storage, ui
from letterlens.pii import Finding
from letterlens.sample_letters import SAMPLES
from letterlens.ui import e, md, t

HERE = Path(__file__).resolve().parent.parent
st.session_state.setdefault("upl_n", 0)  # bumping this clears the upload boxes (deletes the photos)


def copy_label(key):
    return COPY[key][st.session_state.lang]


def clear_uploads() -> None:
    st.session_state["upl_n"] += 1
    st.session_state.pop("draft", None)
    st.session_state.pop("replace_page", None)
    st.session_state.pop("source", None)
    st.session_state["preview_index"] = 0


def finish(result: dict, report: dict, mapping: dict) -> None:
    if result.get("source") == "sample":
        st.session_state.animation = result["sample"]
    result["privacy"] = report
    letter_id = storage.save_letter(ui.space(), result)
    st.session_state["unmask"][letter_id] = mapping  # this browser session only
    st.session_state.pop("pending", None)
    st.session_state["letter"] = letter_id
    ui.go("analysis", letter=letter_id)


def run_sample(name: str) -> None:
    if ui.ai_ready():
        start_reading([(SAMPLES[name]["file"], (HERE / "samples" / SAMPLES[name]["file"]).read_bytes())])
    else:
        result = samples.sample_result(name, ui.lang())
        pages = [{"page": 1, "text": __import__("letterlens.sample_letters", fromlist=["text"]).text(name)}]
        findings = pii.protect(pages)["findings"]
        finish(result, {"summary": pii.summary(findings), "ocr": [{"page": 1, "method": "sample", "confidence": 100}],
                        "photo_deleted": True, "reviewed": 0}, {})


def start_reading(files: list[tuple[str, bytes]], prepared=None) -> None:
    """Steps 1-3 happen here, on our server. Nothing is sent anywhere yet."""
    with st.status(t("st1"), expanded=True) as status:
        overlay = st.empty()
        try:
            images, layers = zip(*prepared) if prepared else documents.prepare(files)
            status.update(label=t("st_ocr"))
            if not st.session_state.reduced:
                overlay.html(reading_scene(images[0], t("st_ocr"), copy_label("pause"), copy_label("resume")))
            pages, ocr_info = [], []
            for i, (img, layer) in enumerate(zip(images, layers), 1):
                st.write(t("st_ocr_page", n=i, total=len(images)))
                read = ocr.read_page(img, layer, ui.lang())
                pages.append({"page": i, "text": read["text"]})
                ocr_info.append({"page": i, "method": read["method"], "confidence": read["confidence"]})
            overlay.empty()
            del images, layers, files, prepared, img  # the photo is not kept
            clear_uploads()
            status.update(label=t("st_mask"))
            check = pii.protect(pages, {o["page"]: o["confidence"] for o in ocr_info})
        except (documents.DocumentError, ocr.OCRError) as err:
            overlay.empty()
            status.update(label=str(err), state="error")
            return
        status.update(label=t("st_masked"), state="complete")
    st.session_state.pop("auto_sent", None)
    st.session_state.pop("extra_hide", None)
    st.session_state["pending"] = {"pages": pages, "ocr": ocr_info, "findings": check["findings"],
                                   "needs_review": check["needs_review"]}
    st.rerun()


def extra_findings(pages: list[dict], extra: str) -> list[Finding]:
    """Things the person typed in 'anything else to hide?'."""
    out = []
    for word in [w.strip() for w in extra.split(",") if len(w.strip()) >= 2]:
        for p in pages:
            low, start = p["text"].lower(), 0
            while (i := low.find(word.lower(), start)) >= 0:
                out.append(Finding(p["page"], i, i + len(word), "OTHER", "mask", "person", p["text"][i:i + len(word)]))
                start = i + len(word)
    return out


def send(pending: dict, unmask: set[int], extra: str) -> None:
    """Steps 4-5: hide, then send only the hidden text."""
    findings = pii._resolve(pending["findings"] + extra_findings(pending["pages"], extra))
    reviewed_safe = [f.value for i, f in enumerate(findings) if f.action == "uncertain" and i in unmask]
    masked, mapping = pii.apply(pending["pages"], findings, unmask)
    report = {"summary": pii.summary(findings), "ocr": pending["ocr"], "photo_deleted": True,
              "reviewed": len([f for f in findings if f.action == "uncertain"])}
    if not ui.ai_ready():
        st.session_state["local_only"] = {"pages": masked, "report": report}
        st.session_state.pop("pending", None)
        st.rerun()
    with st.status(t("st2"), expanded=True) as status:
        thinking = st.empty()
        thinking.html(f'<div class="thinking">{design.bot("think")}</div>')
        try:
            result = analysis.analyse(masked, ui.lang(), reviewed_safe)
        except pii.PrivacyHold:
            thinking.empty()
            status.update(label=t("pv_hold"), state="error")
            return
        except analysis.AnalysisError as err:
            thinking.empty()
            status.update(label=str(err), state="error")
            return
        thinking.empty()
        st.write("✓ " + t("st3"))
        st.write("✓ " + t("st4"))
        st.write("✓ " + t("st5"))
        status.update(label=t("st_done"), state="complete")
    finish(result, report, mapping)


# ---------------------------------------------------------------- page

design.heading(t("u_title"), t("u_sub"), "bounce")

if not ui.ai_ready():
    st.html(f'<div class="ll-demo">{e(t("demo_banner"))}</div>')

if sample := st.query_params.get("sample"):
    del st.query_params["sample"]
    clear_uploads()
    for item in ("pending", "local_only", "auto_sent"):
        st.session_state.pop(item, None)
    if sample in SAMPLES:
        run_sample(sample)

if source := st.query_params.get("source"):
    del st.query_params["source"]
    st.session_state.source = source
pending = st.session_state.get("pending")
local = st.session_state.get("local_only")

if local:
    # Demo mode with a real upload: show only what our own server could do. No AI result is invented.
    with ui.card("local", t("pv_local_t")):
        st.markdown(t("pv_local_d"))
        findings = safety.rule_findings(local["pages"], "")
        for f in findings:
            st.markdown(f"⚠️ **{t('ind_' + f['type'])}** — “{md(f['quote'])}”")
        if not findings:
            st.markdown(t("pv_local_none"))
    with ui.card("local_text", t("pv_text")):
        for p in local["pages"]:
            st.markdown(f'<div class="ll-doc">{ui.placeholders_html(p["text"])}</div>', unsafe_allow_html=True)
    if st.button(t("u_again")):
        st.session_state.pop("local_only", None)
        st.rerun()
    st.stop()

if pending:
    # ---- privacy review (always shown when anything is uncertain)
    findings = pending["findings"]
    summ = pii.summary(findings)
    with ui.card("privacy", "🔒 " + t("pv_title")):
        st.markdown(t("pv_sub"))
        st.markdown(f"✅ {t('pv_photo_deleted')}")
        hidden = [f for f in findings if f.action == "mask"]
        kept = [f for f in findings if f.action == "keep"]
        unsure = [(i, f) for i, f in enumerate(findings) if f.action == "uncertain"]
        ui.chips(*[(f"🙈 {t('pii_' + k)} × {n}", "ok") for k, n in summ["mask"].items()])
        if kept:
            st.markdown(f"**{t('pv_kept', n=len(kept))}**")
            for f in kept:
                why = t("pv_why_letterhead") if f.why == "letterhead" else t("pv_why_contact")
                st.markdown(f"- {t('pii_' + f.type)}: `{f.value.strip()}` — {why}")
        for o in pending["ocr"]:
            if o["method"] == "ocr" and o["confidence"] < pii.LOW_CONFIDENCE:
                st.warning(t("pv_ocr_low", p=o["page"], c=int(o["confidence"])))
    unmask: set[int] = set()
    if pending["needs_review"]:
        with ui.card("review", "⚠️ " + t("pv_review", n=len([u for u in unsure if u[1].type != 'OCR']))):
            st.markdown(t("pv_review_d"))
            for i, f in unsure:
                if f.type == "OCR":
                    continue
                keep_hidden = st.checkbox(f"{t('pii_' + f.type)}: “{f.value.strip()}”", value=True, key=f"rv_{i}")
                if not keep_hidden:
                    unmask.add(i)
    extra = st.text_input(t("pv_add"), key="extra_hide", placeholder=t("pv_add_ph"))
    preview, _ = pii.apply(pending["pages"], pii._resolve(findings + extra_findings(pending["pages"], extra)), unmask)
    with st.expander(t("pv_text"), expanded=pending["needs_review"]):
        for p in preview:
            st.markdown(f'<div class="ll-doc">{ui.placeholders_html(p["text"])}</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    if c1.button(t("pv_send") if ui.ai_ready() else t("pv_send_local"), type="primary", width="stretch"):
        send(pending, unmask, extra)
    if c2.button(t("u_cancel"), width="stretch"):
        st.session_state.pop("pending", None)
        st.rerun()
    if not pending["needs_review"] and ui.ai_ready() and not st.session_state.get("auto_sent"):
        st.session_state["auto_sent"] = True  # nothing uncertain: go straight on
        send(pending, unmask, extra)
    st.stop()

st.session_state.pop("auto_sent", None)

# ---- input
with ui.card("input"):
    st.markdown(f'<div class="ll-eyebrow">{e(t("u_lang"))}</div>', unsafe_allow_html=True)
    ui.lang_switch("lang_upload")
    state = st.session_state
    draft = state.setdefault("draft", [])
    source = state.get("source", "gallery" if not draft else None)
    if source:
        if source == "camera":
            photo = st.camera_input(t("u_take"), key=f"cam_{state.upl_n}")
            incoming = [("camera.jpg", photo.getvalue())] if photo else []
        else:
            files = st.file_uploader(t("u_drop"), type=["jpg", "jpeg", "png", "webp", "pdf"],
                                     accept_multiple_files=True, key=f"files_{state.upl_n}")
            incoming = [(f.name, f.getvalue()) for f in files]
        if incoming:
            try:
                images, layers = documents.prepare(incoming)
                replace = state.get("replace_page")
                if len(draft) + len(images) - int(replace is not None) > config.MAX_PAGES:
                    raise documents.DocumentError(f"Please add at most {config.MAX_PAGES} pages.")
            except documents.DocumentError as err:
                st.error(str(err))
            else:
                idx = len(draft) if replace is None else replace
                draft[idx:idx + int(replace is not None)] = list(zip(images, layers))
                state.preview_index = idx
                state.upl_n += 1
                state.pop("replace_page", None)
                state.source = None
                st.rerun()
        if not draft and st.button(copy_label("gallery" if source == "camera" else "camera")):
            state.source = "gallery" if source == "camera" else "camera"
            st.rerun()
        if st.button(t("u_cancel")):
            state.pop("replace_page", None)
            state.source = None
            if not draft:
                state.pop("source")
                ui.go("dashboard")
            st.rerun()
    elif draft:
        i = min(state.get("preview_index", 0), len(draft)-1)
        st.caption(f"{copy_label('page')} {i+1} / {len(draft)}")
        with st.container(key=f"photo_{i%2}"):
            st.image(draft[i][0], width="stretch")
        if len(draft)>1:
            with st.container(horizontal=True):
                st.button(copy_label("previous"), disabled=i==0, on_click=state.update, args=({"preview_index": i-1},))
                st.button(copy_label("next"), disabled=i+1==len(draft), on_click=state.update, args=({"preview_index": i+1},))
        with st.container(horizontal=True):
            if st.button(copy_label("retake")):
                state.replace_page, state.source = i, "camera"
                st.rerun()
            if st.button(copy_label("remove")):
                draft.pop(i)
                if not draft:
                    clear_uploads()
                st.rerun()
        if len(draft)<config.MAX_PAGES:
            with st.expander(copy_label("more")):
                for mode in ("camera", "gallery"):
                    if st.button(copy_label(mode)):
                        state.source = mode
                        st.rerun()
        if not ocr.available():
            st.info(t("u_no_ocr"))
        if st.button(t("u_go"), type="primary", width="stretch"):
            start_reading([], prepared=draft)
    else:
        state.source = "gallery"
        st.rerun()
    st.caption("🔒 " + t("u_privacy"))

ui.section(t("u_samples"))
cols = st.columns(3)
for col, (name, icon) in zip(cols, [("payment", "receipt_long"), ("scam", "report"), ("appointment", "event")]):
    with col, ui.card(f"sample_{name}"):
        st.markdown(f"### :material/{icon}: {t('s_' + name)}")
        if not ui.ai_ready():
            st.caption(t("s_prepared"))
        if st.button(t("s_open"), key=f"sample_btn_{name}", width="stretch"):
            clear_uploads()
            run_sample(name)
