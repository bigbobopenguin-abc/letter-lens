"""Shared page layout and Bloub states, derived from bloub-default-cycle.mp4."""
from pathlib import Path

import streamlit as st

from . import ui


def bot(state="hello"):
    # Static files are cached by the browser instead of resending footage on widget reruns.
    if st.session_state.get("reduced", False):
        state = "still"
    return (f'<picture class="bloub bloub-{state}">'
            '<source media="(prefers-reduced-motion: reduce)" srcset="./app/static/still.webp">'
            f'<img alt="" width="232" height="232" src="./app/static/{state}.webp"></picture>')


def heading(title, subtitle="", state="hello"):
    detail = f'<p>{ui.e(subtitle)}</p>' if subtitle else ""
    st.html(f'<div class="page-intro"><div><h2>{ui.e(title)}</h2>{detail}</div>'
            f'{bot(state)}</div>')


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
