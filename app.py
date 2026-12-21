"""Letter Lens: snap a letter, understand it in your own language.

Run with:  streamlit run app.py
"""

import html
import json
from pathlib import Path
from urllib.parse import quote

import streamlit as st

import lens

HERE = Path(__file__).parent

# Words on the screen, in each language.
# Have a native speaker check the Chinese, Malay and Tamil before testing with users.
UI = {
    "English": {
        "tagline": "Take a photo of your letter. We explain it simply.",
        "photo": "Take a photo of the letter",
        "upload": "Or choose photos (one per page)",
        "go": "Explain this letter",
        "working": "Reading your letter...",
        "from": "From",
        "meaning": "What this letter means",
        "todo": "What you need to do",
        "nothing": "You don't need to do anything. Keep this letter for your records.",
        "by": "By",
        "remind": "Add reminder to calendar",
        "facts": "Important details",
        "contacts": "Contact (printed on the letter)",
        "phone": "How to do it on your phone",
        "scam": "Is this letter real?",
        "risk": {"low": "Looks normal", "medium": "Be careful", "high": "Warning: may be a scam"},
        "odd_links": "These links are not government (gov.sg) websites:",
        "unclear": "Could not read clearly",
        "listen": "Read aloud",
        "stop": "Stop",
        "next": "Do next",
        "novoice": "This phone has no English voice installed, so it cannot read aloud. Please read the text above.",
        "share": "Send to my family on WhatsApp",
        "proof": "Show where this came from in the letter",
        "removed": "removed: not found in the letter",
        "privacy": "Your photo is not saved. Please do not use this for passwords or OTPs.",
        "disclaimer": "Letter Lens explains letters. It does not give legal or financial advice. If unsure, call the number printed on the letter or visit a ServiceSG centre.",
        "big": "Bigger text",
        "sample": "Try a sample letter",
        "lang": "Language",
    },
    "中文": {
        "tagline": "拍下信件，我们用简单的话为您解释。",
        "photo": "拍下信件",
        "upload": "或选择照片（每页一张）",
        "go": "解释这封信",
        "working": "正在阅读您的信件……",
        "from": "寄件人",
        "meaning": "这封信的意思",
        "todo": "您需要做的事",
        "nothing": "您不需要做任何事。请保留这封信。",
        "by": "截止日期",
        "remind": "加入日历提醒",
        "facts": "重要资料",
        "contacts": "联络方式（信上印的）",
        "phone": "如何用手机办理",
        "scam": "这封信是真的吗？",
        "risk": {"low": "看起来正常", "medium": "请小心", "high": "警告：可能是诈骗"},
        "odd_links": "以下链接不是政府（gov.sg）网站：",
        "unclear": "看不清楚的部分",
        "listen": "朗读",
        "stop": "停止",
        "next": "下一步",
        "novoice": "这部手机没有安装中文语音，所以无法朗读。请阅读上面的文字。",
        "share": "用 WhatsApp 发给家人",
        "proof": "显示信上的原文",
        "removed": "已删除：信上找不到",
        "privacy": "您的照片不会被保存。请不要用来处理密码或 OTP。",
        "disclaimer": "Letter Lens 只解释信件，不提供法律或财务建议。如有疑问，请拨打信上的电话或前往 ServiceSG 中心。",
        "big": "放大字体",
        "sample": "试用样本信件",
        "lang": "语言",
    },
    "Bahasa Melayu": {
        "tagline": "Ambil gambar surat anda. Kami terangkan dengan mudah.",
        "photo": "Ambil gambar surat",
        "upload": "Atau pilih gambar (satu bagi setiap muka surat)",
        "go": "Terangkan surat ini",
        "working": "Sedang membaca surat anda...",
        "from": "Daripada",
        "meaning": "Maksud surat ini",
        "todo": "Apa yang perlu anda buat",
        "nothing": "Anda tidak perlu buat apa-apa. Simpan surat ini.",
        "by": "Sebelum",
        "remind": "Tambah peringatan ke kalendar",
        "facts": "Butiran penting",
        "contacts": "Hubungi (tertera pada surat)",
        "phone": "Cara buat di telefon anda",
        "scam": "Adakah surat ini benar?",
        "risk": {"low": "Nampak biasa", "medium": "Berhati-hati", "high": "Amaran: mungkin penipuan"},
        "odd_links": "Pautan ini bukan laman web kerajaan (gov.sg):",
        "unclear": "Tidak dapat dibaca dengan jelas",
        "listen": "Bacakan",
        "stop": "Berhenti",
        "next": "Langkah seterusnya",
        "novoice": "Telefon ini tiada suara Bahasa Melayu, jadi ia tidak boleh membaca dengan kuat. Sila baca teks di atas.",
        "share": "Hantar kepada keluarga melalui WhatsApp",
        "proof": "Tunjukkan ayat asal dalam surat",
        "removed": "dibuang: tiada dalam surat",
        "privacy": "Gambar anda tidak disimpan. Jangan gunakan untuk kata laluan atau OTP.",
        "disclaimer": "Letter Lens menerangkan surat sahaja, bukan nasihat undang-undang atau kewangan. Jika ragu, hubungi nombor pada surat atau pergi ke pusat ServiceSG.",
        "big": "Tulisan lebih besar",
        "sample": "Cuba surat contoh",
        "lang": "Bahasa",
    },
    "தமிழ்": {
        "tagline": "உங்கள் கடிதத்தைப் படம் எடுங்கள். எளிமையாக விளக்குகிறோம்.",
        "photo": "கடிதத்தைப் படம் எடுங்கள்",
        "upload": "அல்லது படங்களைத் தேர்ந்தெடுங்கள் (ஒரு பக்கத்திற்கு ஒன்று)",
        "go": "இந்தக் கடிதத்தை விளக்குங்கள்",
        "working": "உங்கள் கடிதத்தைப் படிக்கிறது...",
        "from": "அனுப்பியவர்",
        "meaning": "இந்தக் கடிதத்தின் பொருள்",
        "todo": "நீங்கள் செய்ய வேண்டியவை",
        "nothing": "நீங்கள் எதுவும் செய்ய வேண்டாம். இந்தக் கடிதத்தை வைத்திருங்கள்.",
        "by": "கடைசி நாள்",
        "remind": "நாட்காட்டியில் நினைவூட்டல் சேர்க்கவும்",
        "facts": "முக்கிய விவரங்கள்",
        "contacts": "தொடர்பு (கடிதத்தில் உள்ளது)",
        "phone": "உங்கள் கைப்பேசியில் செய்வது எப்படி",
        "scam": "இந்தக் கடிதம் உண்மையானதா?",
        "risk": {"low": "சாதாரணமாகத் தெரிகிறது", "medium": "கவனமாக இருங்கள்", "high": "எச்சரிக்கை: மோசடியாக இருக்கலாம்"},
        "odd_links": "இந்த இணைப்புகள் அரசாங்க (gov.sg) இணையதளங்கள் அல்ல:",
        "unclear": "தெளிவாகப் படிக்க முடியவில்லை",
        "listen": "சத்தமாகப் படி",
        "stop": "நிறுத்து",
        "next": "அடுத்து செய்ய",
        "novoice": "இந்த கைபேசியில் தமிழ் குரல் இல்லை, அதனால் சத்தமாகப் படிக்க முடியாது. மேலே உள்ள உரையைப் படிக்கவும்.",
        "share": "WhatsApp மூலம் குடும்பத்தினருக்கு அனுப்பவும்",
        "proof": "கடிதத்தில் உள்ள மூல வரிகளைக் காட்டு",
        "removed": "நீக்கப்பட்டது: கடிதத்தில் இல்லை",
        "privacy": "உங்கள் படம் சேமிக்கப்படாது. கடவுச்சொல் அல்லது OTP-க்குப் பயன்படுத்த வேண்டாம்.",
        "disclaimer": "Letter Lens கடிதங்களை மட்டுமே விளக்குகிறது; சட்ட அல்லது நிதி ஆலோசனை அல்ல. சந்தேகம் இருந்தால், கடிதத்தில் உள்ள எண்ணை அழைக்கவும் அல்லது ServiceSG நிலையத்திற்குச் செல்லவும்.",
        "big": "பெரிய எழுத்து",
        "sample": "மாதிரிக் கடிதத்தை முயற்சிக்கவும்",
        "lang": "மொழி",
    },
}
RISK_ICON = {"low": "✅", "medium": "⚠️", "high": "🚨"}

st.set_page_config(page_title="Letter Lens", page_icon="🔍", layout="centered")

CSS = """
<style>
.block-container {padding-top: 1.6rem; max-width: 720px;}
header[data-testid="stHeader"] {background: transparent;}

/* header */
.ll-hero {display:flex; gap:16px; align-items:center; padding:22px; margin-bottom:6px;
  background:linear-gradient(135deg,#FFFDF8 0%,#F6EEDF 100%); border:1px solid #E6DCCB;
  border-radius:22px; box-shadow:0 6px 20px rgba(84,64,30,.07);}
.ll-mark {flex:none; width:56px; height:56px; border-radius:16px; display:grid; place-items:center;
  font-size:28px; background:#6D5BD0; box-shadow:0 6px 14px rgba(109,91,208,.35);}
.ll-title {font-family:Fraunces, Georgia, serif; font-weight:600; font-size:2.1rem; line-height:1.1;
  margin:0 !important; padding:0; color:#2E2923; letter-spacing:-.01em;}
.ll-tag {margin:4px 0 0 !important; color:#6F6556; font-size:1.05rem;}

/* small labels like "DO NEXT · 1" */
.ll-eyebrow {font-size:.74rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase;
  color:#8A7E6C; margin-bottom:2px;}
.ll-section {font-size:.8rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase;
  color:#8A7E6C; margin:18px 0 -4px 4px;}
.ll-name {font-family:Fraunces, Georgia, serif; font-size:1.45rem; font-weight:600; line-height:1.25;}
.ll-chips {display:flex; flex-wrap:wrap; gap:8px; margin:8px 0 2px;}
.ll-chip {display:inline-block; padding:4px 12px; border-radius:999px; font-weight:700; font-size:.95em;
  background:#F3EBDD; color:#4A4136; border:1px solid #E6DCCB;}
.ll-chip.due {background:#FCE9E4; color:#9A3B26; border-color:#F2CBBF;}

/* cards */
div[class*="st-key-card_"] {background:#FFFDF8; border:1px solid #E6DCCB !important;
  border-radius:20px !important; box-shadow:0 4px 16px rgba(84,64,30,.06); padding:18px 20px !important;}
div.st-key-card_act_1 {border-left:6px solid #6D5BD0 !important;}
div.st-key-card_scam_low {background:#EEF5EA; border-color:#CFE3C5 !important;}
div.st-key-card_scam_medium {background:#FFF4DE; border-color:#F0DBA8 !important;}
div.st-key-card_scam_high {background:#FDE8E4; border-color:#F2C2B7 !important;}

/* language pills */
div[data-testid="stRadioGroup"] {gap:8px; flex-wrap:wrap;}
label[data-testid="stRadioOption"] {margin:0 !important; padding:7px 18px; border-radius:999px;
  background:#FFFDF8; border:1px solid #E6DCCB; cursor:pointer;}
label[data-testid="stRadioOption"] > div > div:first-child {display:none;}
label[data-testid="stRadioOption"] > div > div[data-testid="stMarkdownContainer"] {padding:0 !important; margin:0 !important;}
label[data-testid="stRadioOption"][data-selected="true"] {background:#6D5BD0; border-color:#6D5BD0;
  box-shadow:0 4px 10px rgba(109,91,208,.25);}
label[data-testid="stRadioOption"][data-selected="true"] p {color:#fff; font-weight:700;}
div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"] p {font-size:.8rem; font-weight:800;
  letter-spacing:.1em; text-transform:uppercase; color:#8A7E6C;}

/* photo box */
div[data-testid="stExpander"] details {background:#FFFDF8; border-radius:20px; border-color:#E6DCCB;
  box-shadow:0 4px 16px rgba(84,64,30,.06);}
div[data-testid="stExpander"] summary p {font-weight:700;}

/* buttons */
.stButton button, .stDownloadButton button, .stLinkButton a {border-radius:999px; font-weight:700; padding:8px 20px;}
.stButton button[kind="primary"] {box-shadow:0 6px 14px rgba(109,91,208,.3);}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

hero = st.container()  # filled in below, once we know the language

# ---------------------------------------------------------------- settings
language = st.radio(
    "Language / 语言 / Bahasa / மொழி", list(UI), horizontal=True, key="language"
)
t = UI[language]
big = st.toggle(t["big"], value=True)
if big:
    st.markdown(
        "<style>html, body, [class*='st-'] {font-size: 1.2rem;} .ll-title {font-size:2.4rem;} "
        ".ll-name {font-size:1.6rem;} button p {font-size: 1.2rem !important;}</style>",
        unsafe_allow_html=True,
    )

hero.markdown(
    f'<div class="ll-hero"><div class="ll-mark">🔍</div><div>'
    f'<p class="ll-title">Letter Lens</p><p class="ll-tag">{html.escape(t["tagline"])}</p></div></div>',
    unsafe_allow_html=True,
)


def section(label: str) -> None:
    """A small uppercase heading between cards. Only our own screen text goes here."""
    st.markdown(f'<div class="ll-section">{html.escape(label)}</div>', unsafe_allow_html=True)


def card(name: str, eyebrow: str = ""):
    """A rounded cream card. The key gives it a CSS class we can style."""
    box = st.container(border=True, key=f"card_{name}")
    if eyebrow:
        box.markdown(f'<div class="ll-eyebrow">{html.escape(eyebrow)}</div>', unsafe_allow_html=True)
    return box


def chips(*items: tuple[str, str]) -> str:
    """Little rounded labels. The text comes from the letter, so it is escaped."""
    inner = "".join(f'<span class="ll-chip {cls}">{html.escape(text)}</span>' for text, cls in items if text)
    return f'<div class="ll-chips">{inner}</div>' if inner else ""


def _js_string(value) -> str:
    """Safe to put inside <script>: the text comes from a photo, so treat it as untrusted."""
    return json.dumps(value).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


SPEECH_JS = r"""
<button id="b" style="font:700 19px system-ui,-apple-system,'Segoe UI',sans-serif;padding:11px 22px;
border-radius:999px;border:0;background:#6D5BD0;color:#fff;cursor:pointer;
box-shadow:0 6px 14px rgba(109,91,208,.3)">🔊 <span id="l"></span></button>
<p id="m" style="font-family:system-ui,sans-serif;font-size:16px;color:#9A3B26;margin:8px 0 0"></p>
<style>body{margin:0;padding:4px 2px;background:transparent}</style>
<script>
const text = __TEXT__, langs = __LANGS__, words = __WORDS__;
const btn = document.getElementById('b'), lbl = document.getElementById('l'), msg = document.getElementById('m');
lbl.textContent = words.listen;
const synth = window.speechSynthesis;

// Phones load their voices late, so wait for them (up to 2 seconds).
function voices() {
  return new Promise(done => {
    const now = synth.getVoices();
    if (now.length) return done(now);
    synth.onvoiceschanged = () => done(synth.getVoices());
    setTimeout(() => done(synth.getVoices()), 2000);
  });
}
// Pick a voice that really speaks this language. Without this, the phone
// may read Tamil script with an English voice, which sounds broken or silent.
function pick(list) {
  const norm = v => v.lang.toLowerCase().replace('_', '-');
  for (const want of langs) {
    const exact = list.find(v => norm(v) === want);
    if (exact) return exact;
    const near = list.find(v => norm(v).split('-')[0] === want.split('-')[0]);
    if (near) return near;
  }
  return null;
}
// Long text gets cut off in Chrome after about 15 seconds, so speak it in short pieces.
function pieces(s) {
  const out = [];
  for (const line of s.split(/\n+/)) {
    // Split after a full stop only when a space follows, so "$186.40" stays whole.
    const marked = line.replace(/([.!?])\s+/g, '$1\u0001').replace(/([。！？।])/g, '$1\u0001');
    for (let part of marked.split('\u0001')) {
      part = part.trim();
      while (part.length > 160) {
        let cut = Math.max(part.lastIndexOf(',', 160), part.lastIndexOf('，', 160), part.lastIndexOf(' ', 160));
        if (cut < 40) cut = 160;
        out.push(part.slice(0, cut + 1)); part = part.slice(cut + 1).trim();
      }
      if (part) out.push(part);
    }
  }
  return out;
}
btn.onclick = async () => {
  if (!synth) { msg.textContent = words.novoice; return; }
  if (synth.speaking) { synth.cancel(); lbl.textContent = words.listen; return; }
  const voice = pick(await voices());
  if (!voice) { msg.textContent = words.novoice; return; }
  msg.textContent = '';
  const parts = pieces(text);
  parts.forEach((p, i) => {
    const u = new SpeechSynthesisUtterance(p);
    u.voice = voice; u.lang = voice.lang; u.rate = 0.85;
    if (i === parts.length - 1) u.onend = () => { lbl.textContent = words.listen; };
    synth.speak(u);
  });
  lbl.textContent = words.stop;
};
</script>"""

# Voices to try, best first. Many phones have no Malay voice, but Indonesian
# is close enough for an older reader to follow.
SPEECH_VOICES = {
    "English": ["en-sg", "en-gb", "en-us", "en"],
    "中文": ["zh-cn", "zh-sg", "zh"],
    "Bahasa Melayu": ["ms-my", "ms", "id-id", "id"],
    "தமிழ்": ["ta-in", "ta-sg", "ta-lk", "ta"],
}


def read_aloud(text: str, words: dict, language: str) -> None:
    """A button that speaks the text using the phone's own voice."""
    html = (
        SPEECH_JS.replace("__TEXT__", _js_string(text))
        .replace("__LANGS__", _js_string(SPEECH_VOICES[language]))
        .replace("__WORDS__", _js_string({k: words[k] for k in ("listen", "stop", "novoice")}))
    )
    st.iframe(html, height=76)


# Results go in this box near the top, so nobody has to scroll past the camera to find them.
results_box = st.container()

# ---------------------------------------------------------------- input
has_result = bool(st.session_state.get("result"))
with st.expander(f"📷 {t['photo']}", expanded=not has_result):
    photo = st.camera_input(t["photo"], label_visibility="collapsed")
    uploads = st.file_uploader(t["upload"], type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
    use_sample = st.button(t["sample"])

images = []
if uploads:
    images = [u.getvalue() for u in uploads]
elif photo:
    images = [photo.getvalue()]
elif use_sample:
    images = [(HERE / "samples" / "sample_letter.png").read_bytes()]

if images and (use_sample or st.button(t["go"], type="primary")):
    with st.spinner(t["working"]):
        try:
            st.session_state.result = lens.read_letter(images, language)
            st.session_state.result_language = language
        except lens.LensError as e:
            st.session_state.result = None
            st.error(str(e))

st.caption(t["privacy"])

# ---------------------------------------------------------------- result
r = st.session_state.get("result")
if r:
    with results_box:
        if st.session_state.get("result_language") != language:
            st.info("↻ " + t["go"])  # language changed: ask them to explain again

        # ---- who sent it
        with card("from", t["from"]):
            st.markdown(f'<div class="ll-name">{html.escape(r["from_who"])}</div>', unsafe_allow_html=True)
            st.caption(r["what_it_is"])

        # ---- scam check
        risk = r["scam_check"]["risk"]
        with card(f"scam_{risk}", t["scam"]):
            st.markdown(f"{RISK_ICON[risk]} **{t['risk'][risk]}**")
            if risk != "low":
                for sign in r["scam_check"]["warning_signs"]:
                    st.markdown(f"- {sign}")
                if r["odd_links"]:
                    st.markdown(t["odd_links"] + " " + ", ".join(f"`{h}`" for h in r["odd_links"]))
                st.markdown(f"**{r['scam_check']['advice']}**")

        # ---- what it means
        with card("meaning", t["meaning"]):
            st.write(r["simple_explanation"])

        # ---- what to do, one card each, like a to-do list
        section(t["todo"])
        if not r["actions"]:
            with card("act_none"):
                st.markdown(f"✅ {t['nothing']}")
        for i, a in enumerate(r["actions"], 1):
            with card(f"act_{i}", f"{t['next']} · {i}"):
                st.markdown(f"**{a['what_to_do']}**")
                due = f"📅 {t['by']} {a['deadline_words']}" if a["deadline_words"] else ""
                st.markdown(chips((f"💲 {a['amount']}" if a["amount"] else "", ""), (due, "due")),
                            unsafe_allow_html=True)
                if a["deadline_date"]:
                    st.download_button(
                        f"🗓️ {t['remind']}",
                        lens.make_ics(a["what_to_do"], a["deadline_date"]),
                        file_name=f"reminder-{i}.ics",
                        mime="text/calendar",
                        key=f"ics{i}",
                    )

        if r["phone_help"]:
            section(f"📱 {t['phone']}")
            with card("phone"):
                for h in r["phone_help"]:
                    with st.expander(h["task"]):
                        for n, step in enumerate(h["steps"], 1):
                            st.markdown(f"{n}. {step}")

        if r["key_facts"]:
            with card("facts", t["facts"]):
                for f in r["key_facts"]:
                    st.markdown(f"**{f['label']}:** {f['value']}")

        if r["contacts"]:
            with card("contacts", f"☎️ {t['contacts']}"):
                for c in r["contacts"]:
                    st.markdown(f"{c['value']}")

        if r["unclear_parts"]:
            st.warning(f"**{t['unclear']}:** " + "; ".join(r["unclear_parts"]))

        # ---- read aloud and share
        spoken = " ".join(
            [r["from_who"] + ".", r["simple_explanation"]]
            + [f"{a['what_to_do']}. {a['deadline_words']}" for a in r["actions"]]
        )
        with card("tools"):
            read_aloud(spoken, t, language)
            share_lines = [f"🔍 Letter Lens: {r['from_who']}", r["simple_explanation"], ""]
            share_lines += [f"- {a['what_to_do']} ({a['deadline_words']})".replace(" ()", "") for a in r["actions"]]
            st.link_button(f"💬 {t['share']}", "https://wa.me/?text=" + quote("\n".join(share_lines)))

        # ---- receipts
        with st.expander(t["proof"]):
            for a in r["actions"]:
                st.markdown(f"- {a['what_to_do']}  \n  ↳ “{a['source_quote']}”")
            for f in r["key_facts"]:
                st.markdown(f"- {f['label']}  \n  ↳ “{f['source_quote']}”")
            for item in r.get("removed_no_receipt", []):
                name = item.get("what_to_do") or item.get("label") or item.get("value")
                st.markdown(f"- ~~{name}~~ ({t['removed']})")

        st.caption(t["disclaimer"])
        st.caption(f"Read by {r.get('model_used', lens.MODEL)}")
