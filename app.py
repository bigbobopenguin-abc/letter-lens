"""Letter Lens — understand official letters, with proof from the letter for every point.

Run with:  streamlit run app.py
"""

import streamlit as st

from letterlens import onboarding, storage, ui  # import everything up front, before any rerun can interrupt

st.set_page_config(page_title="Letter Lens", page_icon="🔍", layout="wide", initial_sidebar_state="collapsed")

PAGES = {
    "welcome": st.Page("views/welcome.py", title="Letter Lens", url_path="welcome", default=True),
    "dashboard": st.Page("views/dashboard.py", title="Home", url_path="home"),
    "upload": st.Page("views/upload.py", title="New letter", url_path="new"),
    "analysis": st.Page("views/analysis.py", title="Explanation", url_path="letter"),
    "plan": st.Page("views/plan.py", title="To-do", url_path="todo"),
    "guide": st.Page("views/guide.py", title="Show me how", url_path="how"),
    "calendar": st.Page("views/calendar.py", title="Calendar", url_path="calendar"),
    "family": st.Page("views/family.py", title="Family", url_path="family"),
    "settings": st.Page("views/settings.py", title="Settings", url_path="settings"),
    "shared": st.Page("views/shared.py", title="Shared letter", url_path="shared"),
}
st.session_state["pages"] = PAGES
page = st.navigation(list(PAGES.values()), position="hidden")

if page is PAGES["shared"]:
    # A family helper's link: no private space, no navigation, only what was shared.
    st.session_state.setdefault("settings", dict(storage.DEFAULT_SETTINGS))
    st.session_state.setdefault("space", "")
    ui.inject_css()
    page.run()
    st.stop()

# Each household gets a private space id, kept in the link so it survives a refresh.
space = storage.ensure_space(st.query_params.get("space") or st.session_state.get("space"))
if st.session_state.get("space") != space:
    st.session_state["space"] = space
    st.session_state["settings"] = storage.get_settings(space)
    st.session_state["unmask"] = {}  # placeholder -> original, this browser session only
if st.query_params.get("space") != space:
    st.query_params["space"] = space

ui.inject_css()

# ---- top bar: brand, language, navigation
# During first-time setup only the logo shows, so there is one thing to do on screen.
setup = page == PAGES["welcome"] and onboarding.needed()
top_l, top_r = st.columns([1, 2], vertical_alignment="center")
with top_l:
    st.markdown('<div class="ll-brand"><div class="ll-logo">🔍</div>Letter Lens</div>', unsafe_allow_html=True)
if setup:
    page.run()
    st.stop()
with top_r:
    ui.lang_switch("lang_top")

NAV = [("dashboard", "🏠", "nav_home"), ("upload", "➕", "nav_new"), ("analysis", "📄", "nav_letter"),
       ("plan", "✅", "nav_plan"), ("calendar", "📅", "nav_calendar"), ("family", "👨‍👩‍👧", "nav_family"),
       ("settings", "⚙️", "nav_settings")]
with st.container(key="nav_bar", horizontal=True, wrap=False, gap="small"):
    letter_param = {"letter": st.session_state["letter"]} if st.session_state.get("letter") else {}
    for name, icon, key in NAV:
        needs_letter = name in ("analysis", "plan")
        st.page_link(PAGES[name], label=f"{icon} {ui.t(key)}",
                     query_params=ui.nav_params(**(letter_param if needs_letter else {})),
                     disabled=needs_letter and not letter_param)

if not ui.ai_ready() and page in (PAGES["welcome"], PAGES["dashboard"], PAGES["upload"], PAGES["settings"]):
    st.markdown(f'<div class="ll-demo">🧪 {ui.e(ui.t("demo_banner"))}</div>', unsafe_allow_html=True)

page.run()
