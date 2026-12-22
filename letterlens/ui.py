"""Shared screen pieces: theme, navigation, cards, evidence pop-up, read-aloud, phone mock-ups."""

import html
import hashlib
import json
from datetime import date

import streamlit as st

from . import config, evidence, storage
from .i18n import LANG_LABELS, tr

GREEN = "#1E5A45"
LABEL_STYLE = {  # evidence label -> (css class, i18n key)
    "stated": ("ok", "b_stated"),
    "explained": ("info", "b_explained"),
    "general": ("muted", "b_general"),
    "not_stated": ("muted", "b_not_stated"),
    "needs_check": ("warn", "b_verify"),
}
SIZES = {"normal": 17, "large": 20, "xl": 23}


# ---------------------------------------------------------------- state

def space() -> str:
    return st.session_state["space"]


def settings() -> dict:
    return st.session_state["settings"]


def lang() -> str:
    return settings()["lang"]


def t(key: str, **kw) -> str:
    return tr(key, lang(), **kw)


def e(text) -> str:
    return html.escape(str(text))


def save_settings(**changes) -> None:
    st.session_state["settings"] = {**settings(), **changes}
    storage.save_settings(space(), st.session_state["settings"])
    if st.session_state.get("started") and ("lang" in changes or "size" in changes):
        import preferences
        st.session_state.lang = list(LANG_LABELS).index(lang())
        st.session_state.scale = list(SIZES).index(settings()["size"])
        preferences.remember()


def private_link() -> str:
    """The household's own link (opens their letters). Empty if the URL is unknown."""
    try:
        from urllib.parse import urlsplit
        u = urlsplit(st.context.url)
        return f"{u.scheme}://{u.netloc}/home?space={space()}"
    except Exception:
        return ""


def nav_params(**extra) -> dict:
    return {"space": space(), **extra}


def go(page: str, **params) -> None:
    """Switch page, keeping the private space id in the link."""
    st.switch_page(st.session_state["pages"][page], query_params=nav_params(**params))


def with_versions(new: dict, old: dict) -> dict:
    """Attach the earlier explanation(s) to a new one, so switching back costs nothing."""
    versions = dict(old.get("versions", {}))
    versions[old["lang"]] = {k: v for k, v in old.items() if k != "versions"}
    versions.pop(new["lang"], None)
    new["versions"] = versions
    return new


def in_language(L: dict) -> dict:
    """Show the letter in the app's language when that costs nothing: an explanation
    already made in that language, or a prepared sample. Others keep their language
    until opened (the letter page explains them again)."""
    r, want = L["result"], lang()
    if r.get("lang") == want:
        return L
    new = r.get("versions", {}).get(want)
    if new is None and r.get("source") == "sample" and r.get("sample"):
        from . import samples
        made = samples.sample_result(r["sample"], want)
        if made["lang"] == want:
            made["privacy"] = r.get("privacy")
            new = made
    if new is None:
        return L
    new = with_versions(dict(new), r)
    storage.swap_result(space(), L["id"], new)
    return {**L, "result": new}


def explain_again(L: dict, retry: bool = False) -> dict | None:
    """An uploaded letter explained in another language: ask the AI again, in the app's
    language, from the already-hidden text (the privacy check runs again inside analyse()).
    A letter is only marked after a real failure (so leaving the page mid-way just means it
    is tried again next time), and a failed one waits for a tap. None if nothing was done."""
    r, want = L["result"], lang()
    if r.get("lang") == want or r.get("source") == "sample" or not r.get("pages") or not ai_ready():
        return None
    failed = f"relang_failed_{L['id']}_{want}"
    if st.session_state.get(failed) and not retry:
        return None
    from . import analysis
    try:
        new = analysis.analyse(r["pages"], want, r.get("reviewed_safe", []))
    except Exception as err:   # the message is safe: no letter text in it
        st.session_state[failed] = str(err) if isinstance(err, analysis.AnalysisError) else t("pv_hold")
        raise
    st.session_state.pop(failed, None)
    new["privacy"] = r.get("privacy")
    new = with_versions(new, r)
    storage.swap_result(space(), L["id"], new)
    return {**L, "result": new}


def _translate(items: list[dict]) -> list[dict]:
    """Uploaded letters still in another language: explain them again now (with a spinner),
    so no page shows a mix of languages. Failures are kept for the letter page to show."""
    stale = [L for L in items if L["result"].get("lang") != lang() and L["result"].get("source") != "sample"
             and not st.session_state.get(f"relang_failed_{L['id']}_{lang()}")]
    if not stale or not ai_ready():
        return items
    done = {}
    with st.spinner(t("a_translating", lang=LANG_LABELS[lang()])):
        for L in stale:
            try:
                if new := explain_again(L):
                    done[L["id"]] = new
            except Exception:   # noted in session state; the letter page shows the message
                pass
    return [done.get(L["id"], L) for L in items]


def letters(recent: int = 6) -> list[dict]:
    """All this household's letters, each in the app's language (the most recent few are
    explained again by the AI if needed; older ones when opened)."""
    items = [in_language(L) for L in storage.list_letters(space())]
    return _translate(items[:recent]) + items[recent:]


def current_letter() -> dict | None:
    """The letter named in the link (?letter=...), or the one last opened, in the app's language."""
    letter_id = st.query_params.get("letter") or st.session_state.get("letter")
    L = storage.get_letter(space(), letter_id) if letter_id else None
    if L:
        st.session_state["letter"] = L["id"]
        L = _translate([in_language(L)])[0]
    return L


def fmt_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    if lang() == "zh":
        return f"{d.year}年{d.month}月{d.day}日"
    return f"{d.day} {d:%b %Y}"


def due_label(iso: str) -> tuple[str, str]:
    """('Overdue' | 'Due today' | 'In 5 days', css class)"""
    n = (date.fromisoformat(iso) - date.today()).days
    if n < 0:
        return t("overdue"), "due"
    if n == 0:
        return t("due_today"), "due"
    return t("due_in", n=n), "soon" if n <= settings()["remind_days"] else ""


# ---------------------------------------------------------------- theme

CSS = """
<style>
:root { --ll-fs: __FS__px; --g:#1E5A45; --g2:#2F7A5F; --ink:#1F2421; --muted:#6B6A60; --line:#E4DCCB;
        --card:#FFFDF8; --mint:#E2F1E8; --peach:#FBE6D6; --ll-sky:#DFEAF6; --butter:#FBF1CE; --rose:#F9E0DC; }
html, body, .stApp { font-size: var(--ll-fs); }
.block-container { padding-top: 1rem; padding-bottom: 4rem; max-width: 980px; }
header[data-testid="stHeader"] { background: transparent; height: 0; }
.stMarkdown p, .stMarkdown li, [data-testid="stWidgetLabel"] p, .stCheckbox p, .stRadio p { font-size: var(--ll-fs); line-height: 1.55; }
button p { font-size: calc(var(--ll-fs) * .95) !important; font-weight: 700; }
h1, h2, h3 { font-family: Fraunces, Georgia, serif !important; letter-spacing: -.01em; color: var(--ink); }
@keyframes ll-rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@keyframes ll-pulse { 0% { box-shadow: 0 0 0 0 rgba(30,90,69,.55); } 70% { box-shadow: 0 0 0 14px rgba(30,90,69,0); } 100% { box-shadow: 0 0 0 0 rgba(30,90,69,0); } }
@keyframes ll-scan { 0% { top: 8%; } 50% { top: 84%; } 100% { top: 8%; } }

/* brand bar */
.ll-brand { display:flex; align-items:center; gap:10px; font-family:Fraunces,Georgia,serif; font-weight:600; font-size:1.35rem; color:var(--ink); }
.ll-logo { width:38px; height:38px; border-radius:12px; display:grid; place-items:center; background:var(--g); color:#fff; font-size:20px; box-shadow:0 4px 10px rgba(30,90,69,.25); }
.ll-demo { background:var(--butter); border:1px solid #EBD98F; color:#5C4B05; border-radius:14px; padding:7px 12px; font-size:.74em; font-weight:700; margin:4px 0; line-height:1.4; }
.ll-h1 { font-family:Fraunces,Georgia,serif; font-weight:600; font-size:clamp(1.55em, 5.5vw, 2.4em); line-height:1.12; margin:.1em 0 .3em; color:var(--ink); }

/* nav pills: one row you can swipe sideways */
.st-key-onboard_wrap { max-width:640px; margin:0 auto; width:100%; }
.st-key-onboard_wrap .stButton button { min-height:60px; font-size:1.05em; }
div.st-key-nav_bar { flex-wrap:nowrap !important; overflow-x:auto; scrollbar-width:none; padding-bottom:4px; }
div.st-key-nav_bar::-webkit-scrollbar { display:none; }
div.st-key-nav_bar > div { flex:none !important; width:auto !important; }
[data-testid="stPageLink"] a { white-space:nowrap; }
[data-testid="stPageLink"] a { border-radius:999px; padding:6px 14px; background:var(--card); border:1px solid var(--line); }
[data-testid="stPageLink"] a:hover { background:var(--mint); }
[data-testid="stPageLink"] a[aria-current="page"], [data-testid="stPageLink-NavLink"][aria-current="page"] { background:var(--g); border-color:var(--g); }
[data-testid="stPageLink"] a[aria-current="page"] p { color:#fff !important; }
[data-testid="stPageLink"] p { font-weight:700; font-size:.92em !important; }

/* text bits */
.ll-eyebrow { font-size:.72em; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); margin-bottom:4px; }
.ll-section { font-size:.78em; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); margin:22px 0 2px 4px; }
.ll-big { font-family:Fraunces,Georgia,serif; font-size:1.5em; font-weight:600; line-height:1.2; color:var(--ink); }
.ll-muted { color:var(--muted); }
.ll-chips { display:flex; flex-wrap:wrap; gap:6px; margin:6px 0 2px; }
.ll-chip { display:inline-flex; align-items:center; gap:4px; padding:3px 11px; border-radius:999px; font-weight:700; font-size:.82em; background:#F1EADC; color:#3E3A32; border:1px solid var(--line); }
.ll-chip.ok { background:var(--mint); border-color:#BFDDCB; color:#1E5A45; }
.ll-chip.info { background:var(--ll-sky); border-color:#C2D5EC; color:#244B78; }
.ll-chip.warn { background:var(--butter); border-color:#EBD98F; color:#6B5200; }
.ll-chip.due { background:var(--rose); border-color:#EFC0B7; color:#9A3B26; }
.ll-chip.soon { background:var(--peach); border-color:#F0CDB2; color:#8A4A17; }
.ll-chip.muted { background:#EFEBE3; color:#6B6A60; }
.ll-chip.high { background:var(--rose); border-color:#EFC0B7; color:#9A3B26; }
.ll-chip.medium { background:var(--peach); border-color:#F0CDB2; color:#8A4A17; }
.ll-chip.low { background:#EFEBE3; color:#6B6A60; }
.ll-quote { border-left:4px solid var(--g); background:#F4F8F5; padding:10px 14px; border-radius:0 12px 12px 0; font-family:Georgia,serif; color:#2C3A33; margin:6px 0; }
.ll-quote small { display:block; font-family:'Nunito Sans',sans-serif; color:var(--muted); margin-top:4px; font-size:.8em; }
.ll-doc { background:#fff; border:1px solid var(--line); border-radius:14px; padding:18px 20px; font-family:Georgia,serif; font-size:.92em; line-height:1.6; max-height:420px; overflow:auto; box-shadow:inset 0 0 0 4px #FBF8F1; }
.ll-mark { background:#E2F1E8; border-radius:4px; padding:0 2px; }
.ll-mark.focus { background:#FFE59A; box-shadow:0 0 0 2px #F2C84B; }
.ll-ph { background:#E9E4F5; color:#4B3F7A; border-radius:6px; padding:0 4px; font-family:'Nunito Sans',sans-serif; font-size:.85em; font-weight:700; }

/* cards */
div[class*="st-key-card_"] { background:var(--card); border:1px solid var(--line) !important; border-radius:20px !important;
  box-shadow:0 4px 18px rgba(60,50,30,.06); padding:18px 20px !important; animation: ll-rise .35s ease both; }
div[class*="st-key-card_hero"] { background:linear-gradient(135deg,#FFFDF8 0%,#EFF6F0 100%); padding:26px 24px !important; }
div[class*="st-key-card_scam_low"] { background:#F1F8F3; }
div[class*="st-key-card_scam_caution"] { background:#FFF8E1; border-color:#EBD98F !important; }
div[class*="st-key-card_scam_high"] { background:#FDEDEA; border-color:#EFC0B7 !important; }
div[class*="st-key-card_step_"] { border-left:6px solid var(--g) !important; }
div[class*="st-key-card_stepdone_"] { border-left:6px solid #BFDDCB !important; opacity:.8; }
div[class*="st-key-card_needs_"] { border-left:6px solid #E0B93A !important; background:#FFFBEE; }
div[class*="st-key-card_feature"] { min-height: 170px; }

/* language pills */
div[data-testid="stRadioGroup"] { gap:6px; flex-wrap:wrap; }
label[data-testid="stRadioOption"] p { font-size:.85em !important; }
label[data-testid="stRadioOption"] { margin:0 !important; padding:4px 12px; border-radius:999px; background:var(--card); border:1px solid var(--line); cursor:pointer; }
label[data-testid="stRadioOption"] > div > div:first-child { display:none; }
label[data-testid="stRadioOption"] > div > div[data-testid="stMarkdownContainer"] { padding:0 !important; margin:0 !important; }
label[data-testid="stRadioOption"][data-selected="true"] { background:var(--g); border-color:var(--g); }
label[data-testid="stRadioOption"][data-selected="true"] p { color:#fff !important; font-weight:700; }

/* buttons */
.stButton button, .stDownloadButton button, .stLinkButton a, .stFormSubmitButton button { border-radius:999px; font-weight:700; padding:8px 20px; min-height:48px; }
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] { box-shadow:0 6px 14px rgba(30,90,69,.25); }
div[data-testid="stExpander"] details { background:var(--card); border-radius:16px; border-color:var(--line); }
div[data-testid="stProgress"] [role="progressbar"] > div { height:12px; border-radius:999px; }

/* phone mock-up */
.ll-phone { width:250px; height:500px; margin:6px auto; border-radius:38px; background:#1F2421; padding:12px; box-shadow:0 18px 40px rgba(31,36,33,.25); position:relative; }
.ll-phone:before { content:""; position:absolute; top:18px; left:50%; transform:translateX(-50%); width:70px; height:18px; background:#1F2421; border-radius:12px; z-index:2; }
.ll-screen { width:100%; height:100%; border-radius:28px; background:#F7F7F4; overflow:hidden; display:flex; flex-direction:column; font-family:'Nunito Sans',sans-serif; font-size:13px; color:#222; }
.ll-sbar { height:62px; background:#fff; border-bottom:1px solid #eee; display:flex; align-items:flex-end; padding:0 16px 8px; font-weight:800; font-size:13px; }
.ll-sbody { flex:1; padding:14px; display:flex; flex-direction:column; gap:10px; position:relative; }
.ll-row { background:#fff; border:1px solid #e6e6e0; border-radius:12px; padding:11px 12px; font-weight:700; }
.ll-field { background:#fff; border:1px solid #d9d9d2; border-radius:10px; padding:8px 10px; }
.ll-field small { display:block; color:#888; font-size:10px; font-weight:700; text-transform:uppercase; }
.ll-btn { background:#1E5A45; color:#fff; border-radius:12px; padding:11px; text-align:center; font-weight:800; }
.ll-tap { outline:3px solid #F2B705; animation: ll-pulse 1.6s infinite; position:relative; }
.ll-tap:after { content:"👆"; position:absolute; right:-6px; bottom:-14px; font-size:22px; }
.ll-apps { display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin-top:6px; }
.ll-app { display:flex; flex-direction:column; align-items:center; gap:4px; font-size:10px; color:#555; }
.ll-app i { width:46px; height:46px; border-radius:14px; background:#E8E4DA; display:block; }
.ll-app.tapped i { background:#1E5A45; }
.ll-qr { margin:20px auto; width:150px; height:150px; border:3px solid #1E5A45; border-radius:16px; position:relative;
  background:repeating-linear-gradient(90deg,#222 0 8px,#fff 8px 14px), repeating-linear-gradient(0deg,#222 0 6px,transparent 6px 12px); background-blend-mode:screen; }
.ll-qr:after { content:""; position:absolute; left:6%; right:6%; height:3px; background:#F2B705; animation: ll-scan 2.4s infinite; }
.ll-warnscreen { background:#FFF6D6; border:2px solid #E0B93A; border-radius:16px; padding:14px; font-weight:700; color:#5C4B05; text-align:center; }
.ll-caption { text-align:center; font-size:.78em; color:var(--muted); margin-top:6px; }
.ll-dial { font-size:20px; font-weight:800; text-align:center; letter-spacing:1px; margin:14px 0; }
.ll-keys { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; justify-items:center; }
.ll-keys span { width:46px; height:46px; border-radius:50%; background:#EAE6DC; display:grid; place-items:center; font-weight:800; }
.ll-call { width:56px; height:56px; border-radius:50%; background:#2E9E5B; margin:10px auto 0; display:grid; place-items:center; color:#fff; font-size:22px; }

/* calendar */
.ll-cal { display:grid; grid-template-columns:repeat(7,1fr); gap:6px; }
.ll-cal .h { font-size:.72em; font-weight:800; color:var(--muted); text-align:center; text-transform:uppercase; }
.ll-cal .d { min-height:58px; border-radius:12px; background:var(--card); border:1px solid var(--line); padding:4px 6px; font-size:.8em; }
.ll-cal .d.empty { background:transparent; border:none; }
.ll-cal .d.today { outline:2px solid var(--g); }
.ll-cal .d b { display:block; font-weight:800; }
.ll-dot { display:block; margin-top:3px; border-radius:6px; padding:1px 4px; font-size:.75em; font-weight:700; overflow:hidden; white-space:nowrap; text-overflow:ellipsis; background:var(--mint); color:#1E5A45; }
.ll-dot.due { background:var(--rose); color:#9A3B26; }
.ll-dot.soon { background:var(--peach); color:#8A4A17; }
.ll-dot.done { background:#EFEBE3; color:#8A887E; text-decoration:line-through; }
.ll-bar { height:10px; border-radius:999px; background:var(--mint); }
.ll-bar > span { display:block; height:100%; border-radius:999px; background:var(--g); }

@media (max-width: 640px) {
  .block-container { padding-left: 14px; padding-right: 14px; }
  [data-testid="stPageLink"] a { padding:4px 11px; }
  [data-testid="stPageLink"] p { font-size:.8em !important; }
  h1 { font-size: 1.7em !important; }
  .ll-brand { font-size:1.15rem; } .ll-logo { width:32px; height:32px; font-size:17px; }
  .ll-cal .d { min-height:44px; padding:3px; }
  .ll-dot { font-size:0; height:8px; padding:0; }
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS.replace("__FS__", str(SIZES.get(settings()["size"], 20))), unsafe_allow_html=True)


# ---------------------------------------------------------------- layout pieces

def card(name: str, eyebrow: str = ""):
    box = st.container(border=True, key=f"card_{name}")
    if eyebrow:
        box.markdown(f'<div class="ll-eyebrow">{e(eyebrow)}</div>', unsafe_allow_html=True)
    return box


def section(label: str) -> None:
    st.markdown(f'<div class="ll-section">{e(label)}</div>', unsafe_allow_html=True)


def chips(*items) -> None:
    """items: (text, css class). Text is escaped."""
    inner = "".join(f'<span class="ll-chip {cls}">{e(text)}</span>' for text, cls in items if text)
    if inner:
        st.markdown(f'<div class="ll-chips">{inner}</div>', unsafe_allow_html=True)


def label_chip(label: str) -> tuple[str, str]:
    cls, key = LABEL_STYLE[label]
    return t(key), cls


def placeholders_html(text: str) -> str:
    """Escape text and show placeholders like [NAME-1] as soft badges."""
    import re
    return re.sub(r"\[([A-Z]+-\d+)\]", r'<span class="ll-ph">\1</span>', e(text))


def demo_banner(result: dict | None = None) -> None:
    if result and result.get("source") == "sample":
        st.markdown(f'<div class="ll-demo">{e(t("demo_sample_note"))}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- evidence pop-up

def evidence_button(result: dict, item: dict, key: str) -> None:
    """'Show in letter' button that opens the exact sentence, highlighted."""
    ev = item["evidence"]
    if not evidence.is_backed(ev):
        return
    if st.button(t("show_proof"), key=f"proof_{key}", type="tertiary"):
        st.dialog(t("proof_title"), width="large")(_evidence_dialog)(result, ev)


def _evidence_dialog(result: dict, ev: dict) -> None:
    page = next(p for p in result["pages"] if p["page"] == ev["page"])
    st.markdown(
        f'<div class="ll-quote">“{placeholders_html(ev["quote"])}”<small>{e(t("proof_page", n=ev["page"]))}'
        f'{" · " + e(t("proof_close_match")) if ev["status"] == evidence.CLOSE else ""}</small></div>',
        unsafe_allow_html=True,
    )
    span = evidence.find_span(page["text"], ev["quote"])
    text = page["text"]
    if span:
        lo, hi = max(0, span[0] - 90), min(len(text), span[1] + 220)
        lo = text.rfind("\n", 0, lo) + 1 if lo else 0  # start at a line break
        excerpt = ("…" if lo else "") + text[lo:hi] + ("…" if hi < len(text) else "")
        body = evidence.highlight(excerpt, [ev["quote"]], focus=ev["quote"])
        st.markdown(f'<div class="ll-doc">{_ph(body)}</div>', unsafe_allow_html=True)
    with st.expander(t("a_whole_page", n=ev["page"])):
        st.markdown(f'<div class="ll-doc">{_ph(evidence.highlight(text, [ev["quote"]], focus=ev["quote"]))}</div>',
                    unsafe_allow_html=True)


def _ph(escaped_html: str) -> str:
    import re
    return re.sub(r"\[([A-Z]+-\d+)\]", r'<span class="ll-ph">\1</span>', escaped_html)


def doc_html(result: dict, page: dict) -> str:
    from .analysis import evidence_quotes
    return f'<div class="ll-doc">{_ph(evidence.highlight(page["text"], evidence_quotes(result)))}</div>'


# ---------------------------------------------------------------- read aloud

SPEECH_VOICES = {"en": ["en-sg", "en-gb", "en-us", "en"], "zh": ["zh-cn", "zh-sg", "zh"],
                 "ms": ["ms-my", "ms", "id-id", "id"], "ta": ["ta-in", "ta-sg", "ta-lk", "ta"]}

SPEECH_HTML = """<div class="ra"><button class="play"></button><button class="pause s"></button>
<button class="stop s"></button><p class="m"></p></div>"""

SPEECH_CSS = """
.ra{font-family:system-ui,-apple-system,'Segoe UI',sans-serif}
.ra button{font:700 17px system-ui,-apple-system,'Segoe UI',sans-serif;padding:10px 18px;border-radius:22px;border:0;
  cursor:pointer;margin:0 6px 6px 0;min-height:48px}
.ra .play{background:#1E6E6A;color:#fff;box-shadow:none}
.ra .s{background:#E3F1EF;color:#1E6E6A;display:none}
.ra .m{font-size:15px;color:#752a17;margin:4px 0 0}
.ra .m:empty{display:none}
"""

# Device voices first (nothing leaves the phone). If the device has no voice for the language,
# ask the app for Google's online voice: the app makes the MP3 on the server and sends it back.
SPEECH_JS = r"""
export default function({ parentElement, data, setTriggerValue }) {
  const root = parentElement, $ = c => root.querySelector('.' + c);
  const play = $('play'), pause = $('pause'), stop = $('stop'), msg = $('m');
  const { text, langs, words, rate, audio, online, failed } = data;
  const synth = window.speechSynthesis;
  const st = root.__ra || (root.__ra = { player: null, waiting: false });
  const label = () => { play.textContent = '🔊 ' + words.listen; };
  const idle = () => { pause.style.display = stop.style.display = 'none'; label(); };
  label(); pause.textContent = '⏸ ' + words.pause; stop.textContent = '⏹ ' + words.stop;

  // iPhones only speak if speak() runs straight inside the tap, with no waiting first.
  // So load the voice list now, when the button appears, and keep it ready for the tap.
  st.voices = st.voices || [];
  const loadVoices = () => { if (synth) { const v = synth.getVoices(); if (v.length) st.voices = v; } return st.voices; };
  if (synth) { loadVoices(); synth.addEventListener && synth.addEventListener('voiceschanged', loadVoices); }
  function voices() { return new Promise(done => { if (!synth) return done([]); const now = loadVoices();
    if (now.length) return done(now); synth.onvoiceschanged = () => done(loadVoices());
    setTimeout(() => done(loadVoices()), 1500); }); }
  // Pick the most natural-sounding voice for the language, not just the first one the phone lists.
  // Natural / neural / premium / enhanced voices first; joke voices (Zarvox, Bells...) and eSpeak never.
  const SILLY = /albert|bad news|bahh|bells|boing|bubbles|cellos|good news|jester|organ|superstar|trinoids|whisper|wobble|zarvox|fred|junior|kathy|ralph|grandma|grandpa|rocko|shelley|sandy|flo\b|eddy|reed|espeak/i;
  const GOOD = /samantha|daniel|karen|moira|tessa|serena|kate|oliver|aaron|nicky|arthur|martha|catherine|gordon|siri|aria|jenny|sonia|ryan|libby|luna|wayne|tingting|meijia|yating|lekha|amira/i;
  function score(v, rank) { const n = v.name;
    if (SILLY.test(n)) return -1;
    let s = 50 - rank * 4;                                   // the app's language order (en-SG, en-GB, en-US...)
    if (/natural|neural/i.test(n)) s += 120;
    if (/premium/i.test(n)) s += 110;
    if (/enhanced|online/i.test(n)) s += 90;
    if (/google/i.test(n)) s += 60;
    if (GOOD.test(n)) s += 40;
    if (/compact/i.test(n)) s -= 40;
    return s; }
  function pick(list) { const norm = v => v.lang.toLowerCase().replace('_', '-');
    let best = null, top = -1;
    for (const v of list) { const l = norm(v);
      let rank = langs.indexOf(l);
      if (rank < 0) { const base = langs.findIndex(w => w.split('-')[0] === l.split('-')[0]); if (base < 0) continue; rank = langs.length; }
      const s = score(v, rank); if (s > top) { top = s; best = v; } }
    return best; }
  function pieces(s) { const out = [];
    for (const line of s.split(/\n+/)) {
      const marked = line.replace(/([.!?])\s+/g, '$1\u0001').replace(/([。！？।])/g, '$1\u0001');
      for (let part of marked.split('\u0001')) { part = part.trim();
        while (part.length > 160) { let cut = Math.max(part.lastIndexOf(',', 160), part.lastIndexOf('，', 160), part.lastIndexOf(' ', 160));
          if (cut < 40) cut = 160; out.push(part.slice(0, cut + 1)); part = part.slice(cut + 1).trim(); }
        if (part) out.push(part); } } return out; }

  function playOnline() {
    if (!st.player || st.player.dataset.src !== audio) {
      if (st.player) st.player.pause();
      st.player = new Audio(audio); st.player.dataset.src = audio; st.player.onended = idle; }
    st.player.playbackRate = rate / 0.9;
    msg.textContent = '';   // just play; no notice about which voice
    st.player.play().then(() => { pause.style.display = stop.style.display = 'inline-block'; })
      .catch(() => { msg.textContent = words.tap_again; });   // phone blocked autoplay: one more tap
  }

  // The app just sent the online audio we asked for: play it straight away.
  if (audio && st.waiting) { st.waiting = false; playOnline(); }
  if (failed && st.waiting) { st.waiting = false; msg.textContent = words.novoice; }

  function speak(voice) {
    msg.textContent = ''; const parts = pieces(text);
    parts.forEach((p, i) => { const u = new SpeechSynthesisUtterance(p); u.voice = voice; u.lang = voice.lang; u.rate = rate;
      if (i === parts.length - 1) u.onend = idle; synth.speak(u); });
    pause.style.display = stop.style.display = 'inline-block';
  }

  play.onclick = async () => {
    if (st.player && st.player.paused && st.player.currentTime > 0 && !st.player.ended) { st.player.play(); label(); return; }
    if (synth && synth.paused) { synth.resume(); label(); return; }
    if (synth && (synth.speaking || synth.pending)) synth.cancel();
    const ready = loadVoices().length ? pick(st.voices) : null;
    if (ready) return speak(ready);          // no waiting: works on iPhone
    const voice = pick(await voices());
    if (!voice) {
      if (audio) return playOnline();
      if (online) { st.waiting = true; msg.textContent = words.fetching; setTriggerValue('need_audio', Date.now()); return; }
      msg.textContent = words.novoice; return;
    }
    speak(voice);
  };
  pause.onclick = () => { if (st.player && !st.player.paused) st.player.pause(); else if (synth) synth.pause();
    play.textContent = '▶ ' + words.resume; };
  stop.onclick = () => { if (st.player) { st.player.pause(); st.player.currentTime = 0; } if (synth) synth.cancel(); idle(); };
}
"""

_speech = st.components.v2.component("letter_lens_read_aloud", html=SPEECH_HTML, css=SPEECH_CSS, js=SPEECH_JS)

GTTS_LANG = {"en": "en", "zh": "zh-CN", "ms": "ms", "ta": "ta"}


@st.cache_data(max_entries=300, show_spinner=False)
def online_voice(text: str, voice_lang: str) -> str:
    """Google's online voice as an MP3 data URI, or "" if it is unavailable.
    Only used when the device has no voice; the text is explanation text (personal details already hidden)."""
    import base64
    import io
    try:
        from gtts import gTTS
        buf = io.BytesIO()
        gTTS(text[:3000], lang=GTTS_LANG[voice_lang]).write_to_fp(buf)
        return "data:audio/mpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:   # no network, service change, unsupported text: fall back to the message
        return ""


def js(value) -> str:
    """Safe to put inside <script>: the text can come from a letter, so treat it as untrusted."""
    return json.dumps(value).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


SPEEDS = {"slow": 0.6, "normal": 0.9, "fast": 1.25}   # far enough apart to hear; some voices round small changes


def speed() -> str:
    s = settings()
    if s.get("speed") in SPEEDS:
        return s["speed"]
    old = s.get("rate")   # settings saved before v2.1 stored a number
    return "slow" if old and old < 0.8 else "fast" if old and old >= 1.0 else "normal"


def speech_rate() -> float:
    return SPEEDS[speed()]


def setting_pills(label: str, options: list, current, field: str, key: str, fmt) -> None:
    """Pill choice synced from the saved setting every run; a tap saves via callback (one rerun).
    The widget holds the shown labels (not codes), so it also works in Streamlit's test tool."""
    labels = [fmt(o) for o in options]
    if st.session_state.get(key) != fmt(current):
        st.session_state[key] = fmt(current)

    def changed():
        picked = st.session_state.get(key)
        if picked in labels:
            save_settings(**{field: options[labels.index(picked)]})
    st.radio(label, labels, horizontal=True, key=key, label_visibility="collapsed", on_change=changed)


def read_aloud(text: str, voice_lang: str | None = None) -> None:
    voice_lang = voice_lang or lang()
    words = {k: t(k) for k in ("listen", "pause", "resume", "stop", "novoice", "fetching", "tap_again")}
    key = "ra_" + hashlib.sha1(f"{voice_lang}|{text}".encode()).hexdigest()[:16]
    want = st.session_state.get(key + "_want", False)
    audio = online_voice(text, voice_lang) if want else ""

    def asked():
        st.session_state[key + "_want"] = True
    _speech(key=key, data={"text": text, "langs": SPEECH_VOICES[voice_lang], "words": words, "rate": speech_rate(),
                           "audio": audio, "online": True, "failed": bool(want and not audio)},
            on_need_audio_change=asked, height="content")


# ---------------------------------------------------------------- speak a question

# The phone's own speech recognition turns speech into words in the browser. Only the words
# come back to the app (no recording is sent to our server). Not every browser has it:
# then the button explains, and the person can type instead.
MIC_HTML = """<div class="mic"><button class="go"><span class="dot"></span><span class="t"></span></button><p class="m"></p></div>"""
MIC_CSS = """
.mic{font-family:system-ui,-apple-system,'Segoe UI',sans-serif}
.mic .go{display:flex;align-items:center;justify-content:center;gap:12px;width:100%;min-height:72px;border:0;border-radius:22px;
  background:#1E6E6A;color:#fff;font:700 20px system-ui,-apple-system,'Segoe UI',sans-serif;cursor:pointer;padding:12px 18px}
.mic .dot{width:30px;height:30px;flex:none;background:center/contain no-repeat url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23fff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='9' y='2' width='6' height='12' rx='3'/%3E%3Cpath d='M5 11a7 7 0 0 0 14 0M12 18v4'/%3E%3C/svg%3E")}
.mic .go.on{background:#C8372D;animation:pulse 1.2s ease-in-out infinite}
.mic .go:disabled{background:#E4D3C1;color:#5c534b;cursor:default}
.mic .m{font-size:16px;color:#66636F;margin:8px 2px 0;line-height:1.4}.mic .m:empty{display:none}
@keyframes pulse{50%{box-shadow:0 0 0 10px #c8372d22}}
@media(prefers-reduced-motion:reduce){.mic .go.on{animation:none}}
"""
MIC_JS = r"""
export default function({ parentElement, data, setTriggerValue }) {
  const go = parentElement.querySelector('.go'), t = parentElement.querySelector('.t'), msg = parentElement.querySelector('.m');
  const { lang, words } = data;
  const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
  t.textContent = words.mic;
  if (!Rec) { go.disabled = true; msg.textContent = words.nomic; return; }
  let rec = null, said = '';
  const reset = () => { go.classList.remove('on'); t.textContent = words.mic; rec = null; };
  go.onclick = () => {
    if (rec) { rec.stop(); return; }                 // second tap: stop and send
    said = ''; msg.textContent = '';
    rec = new Rec(); rec.lang = lang; rec.interimResults = true; rec.continuous = false; rec.maxAlternatives = 1;
    rec.onresult = e => { said = Array.from(e.results).map(r => r[0].transcript).join(' ').trim(); msg.textContent = '“' + said + '”'; };
    rec.onerror = e => { msg.textContent = (e.error === 'not-allowed' || e.error === 'service-not-allowed') ? words.denied : (e.error === 'no-speech' ? '' : words.nomic); };
    rec.onend = () => { reset(); if (said) setTriggerValue('heard', said); };
    try { rec.start(); go.classList.add('on'); t.textContent = words.listening; } catch (err) { reset(); msg.textContent = words.nomic; }
  };
}
"""
_mic = st.components.v2.component("letter_lens_mic", html=MIC_HTML, css=MIC_CSS, js=MIC_JS)
MIC_LANG = {"en": "en-SG", "zh": "zh-CN", "ms": "ms-MY", "ta": "ta-IN"}


def listen(key: str) -> str | None:
    """A big 'Tap and speak' button. Returns the words heard, once, on the run after speaking."""
    words = {"mic": t("ask_mic"), "listening": t("ask_listening"), "nomic": t("ask_nomic"), "denied": t("ask_denied")}
    # Streamlit refuses component keys containing "__"; letter ids are random and sometimes do.
    key = "mic_" + hashlib.sha1(key.encode()).hexdigest()[:16]
    res = _mic(key=key, data={"lang": MIC_LANG[lang()], "words": words}, on_heard_change=lambda: None, height="content")
    return getattr(res, "heard", None)


# ---------------------------------------------------------------- phone mock-up

def phone_screen(spec: dict, values: dict) -> str:
    """An illustrative phone screen. values: things from the letter (escaped here)."""
    kind = spec["kind"]
    bar = t("ph_" + kind)
    if kind == "home":
        apps = "".join(
            f'<div class="ll-app{" tapped" if i == 4 else ""}"><i{" class=ll-tap" if i == 4 else ""}></i>'
            f'{e(spec.get("tap", "App")) if i == 4 else "&nbsp;"}</div>' for i in range(9))
        body = f'<div class="ll-apps">{apps}</div>'
    elif kind == "list":
        body = "".join(f'<div class="ll-row{" ll-tap" if i == spec.get("tap") else ""}">{e(r)}</div>'
                       for i, r in enumerate(spec["rows"]))
    elif kind == "form":
        fields = []
        for f in spec["fields"]:
            label = {"reference": t("g_field_ref"), "amount": t("g_field_amount")}[f]
            fields.append(f'<div class="ll-field"><small>{e(label)}</small>{placeholders_html(values.get(f) or "…")}</div>')
        body = "".join(fields) + f'<div class="ll-btn ll-tap">{e(t("ph_next"))}</div>'
    elif kind == "qr":
        body = '<div class="ll-qr"></div>'
    elif kind == "call":
        keys = "".join(f"<span>{k}</span>" for k in "123456789*0#")
        body = f'<div class="ll-dial">{e(values.get("phone") or "")}</div><div class="ll-keys">{keys}</div><div class="ll-call ll-tap">📞</div>'
    elif kind == "browser":
        body = f'<div class="ll-field ll-tap"><small>{e(t("ph_address"))}</small>{e(values.get("website") or "….gov.sg")}</div>' + \
               '<div class="ll-row">&nbsp;</div><div class="ll-row">&nbsp;</div>'
    elif kind == "singpass":
        body = ('<div class="ll-row" style="text-align:center">Singpass</div>'
                f'<div class="ll-warnscreen">⚠️ {e(t("g_singpass_warn"))}</div><div class="ll-btn ll-tap">' + e(t("ph_approve")) + '</div>')
    elif kind == "warning":
        body = (f'<div class="ll-warnscreen">⚠️ {e(t("g_warning"))}<br><br>'
                f'{placeholders_html(values.get("amount") or "")}</div>')
    elif kind == "letter":
        body = ('<div class="ll-row" style="height:200px;background:#fff;font-family:Georgia,serif;font-weight:400;font-size:11px;'
                f'color:#555">▬▬▬▬▬<br>▬▬▬▬▬▬▬▬<br><br><mark style="background:#FFE59A">{e(values.get("quote", "")[:120])}</mark>'
                '<br><br>▬▬▬▬▬▬▬</div>')
    else:  # done
        body = '<div style="font-size:54px;text-align:center;margin-top:40px">✅</div><div class="ll-btn">Save receipt</div>'
    return (f'<div class="ll-phone"><div class="ll-screen"><div class="ll-sbar">{e(bar)}</div>'
            f'<div class="ll-sbody">{body}</div></div></div><div class="ll-caption">{e(t("g_illustration"))}</div>')


# ---------------------------------------------------------------- letters helpers

def letter_deadlines(letters: list[dict]) -> list[dict]:
    """All confirmed deadlines across letters: {letter, index, title, date, done}."""
    out = []
    for L in letters:
        for i, s in enumerate(L["result"]["steps"]):
            if s["deadline"]["status"] == "confirmed":
                out.append({"letter": L, "index": i, "title": s["title"], "date": s["deadline"]["date"],
                            "done": i in L["done"]})
    return sorted(out, key=lambda d: d["date"])


def progress(L: dict) -> tuple[int, int]:
    total = len(L["result"]["steps"])
    return len([i for i in L["done"] if i < total]), total


def category(cat: str) -> str:
    return t(f"cat_{cat}")


def lang_switch(key: str = "lang_pick") -> None:
    """Language pills. The saved setting is the single source of truth: the pill is
    re-synced from it every run, and a tap saves through a callback (one rerun, no flip-back)."""
    setting_pills(t("lang_label"), list(LANG_LABELS), lang(), "lang", key, LANG_LABELS.get)


def ai_ready() -> bool:
    return config.ai_enabled()


def md(text) -> str:
    """Escape untrusted text (from a letter, the AI or a family note) for st.markdown."""
    import re
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|<>~])", r"\\\1", str(text))
