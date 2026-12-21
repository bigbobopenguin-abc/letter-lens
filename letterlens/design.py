"""Shared page layout and the Bloub envelope mascot."""
import base64
import functools
from pathlib import Path

import streamlit as st

from . import ui


# Bloub as a letter: an orange envelope with two eyes. It starts closed, the flap
# swings open and the page slides up a little. Drawn in SVG (sharp, tiny, no video),
# animated in style.css. Layers, back to front: open flap, back, page, pocket, closed flap.
# "Opening" = the closed flap folds down to nothing, then the open flap unfolds upward.
ENVELOPE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" class="_STATE_"><style><![CDATA[_CSS_]]></style>
<defs><linearGradient id="ll-env" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#FFB46B"/><stop offset=".55" stop-color="#FF8A4C"/><stop offset="1" stop-color="#E8523A"/></linearGradient></defs>
<ellipse class="env-shadow" cx="100" cy="182" rx="58" ry="7"/>
<g class="env">
<path class="env-open" d="M34 84 L100 34 L166 84 Z" fill="#E9793E"/>
<rect x="30" y="80" width="140" height="92" rx="14" fill="#E4683A"/>
<g class="env-page"><rect x="46" y="58" width="108" height="96" rx="8" fill="#FBF8F1"/>
<g stroke="#D9D2C4" stroke-width="5" stroke-linecap="round"><path d="M60 76h56M124 76h16M60 92h36M104 92h36M60 108h50"/></g></g>
<path d="M30 92 L100 136 L170 92 V158 Q170 172 156 172 H44 Q30 172 30 158 Z" fill="url(#ll-env)"/>
<path class="env-closed" d="M32 82 Q30 80 34 80 H166 Q170 80 168 82 L106 132 Q100 137 94 132 Z" fill="#FFB774"/>
<g class="env-eyes" fill="#fff"><rect class="eye-l" x="78" y="141" width="9" height="19" rx="4.5" transform="rotate(20 82 150)"/>
<rect class="eye-r" x="100" y="141" width="9" height="19" rx="4.5" transform="rotate(20 104 150)"/>
<g fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round"><path class="q-wink" d="M98 152 Q104 144 110 152"/>
<path class="q-joy" d="M76 152 Q82 144 88 152 M98 152 Q104 144 110 152"/></g></g>
<g class="env-mouth" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">
<path class="m-u" d="M88 163 Q93 168.5 98 163"/>
<g class="q-wink"><ellipse cx="95.5" cy="167" rx="3" ry="3.4" fill="#FF8FA3" stroke="none"/><path d="M87 163 Q93 169 99 163"/></g>
<path class="q-joy" d="M86 161.5 H100 Q100 170 93 170 Q86 170 86 161.5 Z" fill="#8C3415"/>
<ellipse class="q-oh" cx="93" cy="165" rx="3" ry="3.6"/></g>
</g></svg>"""


@functools.cache
def _envelope_uri(state: str) -> str:
    css = (Path(__file__).with_name("envelope.css")).read_text(encoding="utf8")
    svg = ENVELOPE.replace("_STATE_", "_" + state).replace("_CSS_", css)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def bot(state="hello"):
    """The mascot. state: hello / focus / bounce / notice / think / orbit / still."""
    if st.session_state.get("reduced", False):
        state = "still"
    return f'<span class="bloub bloub-{state}"><img alt="" src="{_envelope_uri(state)}"></span>'


def heading(title, subtitle="", state="hello"):
    detail = f'<p>{ui.e(subtitle)}</p>' if subtitle else ""
    st.html(f'<div class="page-intro"><div><h2>{ui.e(title)}</h2>{detail}</div>'
            f'{bot(state)}</div>')


def hero(title, subtitle=""):
    """Welcome screens: a big Bloub, then the title centred underneath."""
    detail = f'<p>{ui.e(subtitle)}</p>' if subtitle else ""
    st.html(f'<div class="hero">{bot("hello")}<h2>{ui.e(title)}</h2>{detail}</div>')


def theme():
    ui.inject_css()
    size = {"normal": 20, "large": 24, "xl": 28}[ui.settings()["size"]]
    css = (Path(__file__).resolve().parents[1] / "style.css").read_text(encoding="utf8")
    css += f":root{{--body:{size}px}}"
    if st.session_state.get("reduced"):
        css += """
        .stApp *, .stApp *::before, .stApp *::after, .st-key-preferences * {
          transition:none!important;animation:none!important
        }
        .demo-reading .reading,.sheet label,.reader .motion,#freeze-lens{display:none}
        """
    st.html(f"<style>{css}</style>")


def brand():
    st.html('<h1 class="brand">Letter Lens</h1>')
