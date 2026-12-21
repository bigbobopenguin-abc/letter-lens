"""Letter Lens — understand official letters, with proof from the letter for every point.

Run with:  streamlit run app.py
"""

from pathlib import Path

import streamlit as st
import preferences
from words import COPY
from letterlens.i18n import LANG_LABELS, tr
from reading import reading_scene

from letterlens import design, onboarding, storage, ui

st.set_page_config(page_title="Letter Lens", page_icon="🔍", layout="wide", initial_sidebar_state="collapsed")

def bookmarked_home():
    """Keep existing /home?space=... bookmarks working."""
    ui.go("dashboard")


PAGES = {
    "about": st.Page("views/welcome.py", title="How it works", url_path="about"),
    "dashboard": st.Page("views/dashboard.py", title="Letter Lens", default=True),
    "bookmark": st.Page(bookmarked_home, title="Home", url_path="home"),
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
    design.theme()
    design.brand()
    with st.container(key="workspace"):
        page.run()
    st.stop()

HERE = Path(__file__).parent
s = st.session_state
UI = list(LANG_LABELS.values())
SIZES = ["normal", "large", "xl"]
for key, value in dict(lang=0, scale=0, started=False, display_name="", reduced=False).items():
    s.setdefault(key, value)
preferences.sync()

# The private space stays in the bookmark, never in the display preferences.
requested = st.query_params.get("space")
if not s.get("space") or (requested and requested != s.space):
    try:
        space = storage.ensure_space(requested)
    except Exception as err:   # online database unreachable: say so kindly, never show the link
        reason = storage.diagnose()
        print(f"Database unavailable: {type(err).__name__}: {reason}", flush=True)
        st.error(tr("db_down", list(LANG_LABELS)[s.lang]))
        st.caption("For whoever set up the app: " + reason)
        st.stop()
    for key in ("letter", "pending", "local_only", "draft", "animation", "auto_sent"):
        s.pop(key, None)
    s.space, s.settings, s.unmask = space, storage.get_settings(space), {}
    if requested == space:
        s.lang = list(LANG_LABELS).index(s.settings["lang"])
        s.scale = SIZES.index(s.settings["size"])
    else:
        ui.save_settings(lang=list(LANG_LABELS)[s.lang], size=SIZES[s.scale])
if st.query_params.get("space") != s.space:
    st.query_params["space"] = s.space

s.lang = list(LANG_LABELS).index(ui.lang())
s.scale = SIZES.index(s.settings["size"])
t = {k: v[s.lang] for k, v in COPY.items()}
t["lang"] = ui.t("lang_label")
design.theme()


def change():
    ui.save_settings(lang=list(LANG_LABELS)[UI.index(s.language)])


def save_name():
    s.display_name = s.name_field.strip()
    preferences.remember()


def profile():
    st.text_input(t["name"], key="name_field", value=s.display_name, max_chars=40,
                  placeholder=t["nickname"], on_change=save_name)
    st.radio(t["choose"] if not s.started else t["lang"], list(UI), index=s.lang,
             key="language", on_change=change, horizontal=True)


def begin():
    save_name()
    s.started = True
    if onboarding.needed():
        s.ob_step = 1
        ui.save_settings(setup_done=False)
    preferences.remember()


def welcome():
    design.hero(t["welcome"], ui.t("ob_step", n=1))
    with st.container(key="onboarding"):
        profile()
        st.button(t["start"], icon=":material/arrow_forward:", type="primary",
                  key="begin", width="stretch", on_click=begin)


setup = s.started and (s.get("ob_step") is not None or s.settings.get("setup_done") is False)
if setup and s.get("ob_step") == 0:
    s.started = False
    setup = False

with st.container(horizontal=True, horizontal_alignment="distribute",
                  vertical_alignment="center", key="appbar"):
    with st.container(width="content"):
        design.brand()
    if s.started and not setup:
        # A full Settings page (no pop-up menu): bigger, and everything is explained there.
        with st.container(width="content", key="settings_link" + ("_on" if page is PAGES["settings"] else "")):
            st.page_link(PAGES["settings"], label=t["settings"], icon=":material/settings:",
                         query_params=ui.nav_params())

if s.get("storage_error"):
    st.warning(t["storage_error"])


if s.pop("signed_out", False) and page is not PAGES["dashboard"]:
    ui.go("dashboard")
if not s.started:
    with st.container(key="screen"):
        welcome()
    st.stop()

if setup:
    with st.container(key="workspace"):
        onboarding.show()
    st.stop()

if page is PAGES["bookmark"]:
    ui.go("dashboard")

# Bottom tab bar: the same five places on every private page. "New letter" sits in the
# middle as a round red button. The calendar opens from Home and the to-do list.
NAV = [
    ("dashboard", "home", "nav_home"),
    ("analysis", "description", "nav_letter_tab"),
    ("upload", "photo_camera", "nav_new"),
    ("plan", "checklist", "nav_plan"),
    ("family", "group", "nav_family"),
]
letter = storage.navigation_letter(s.space, st.query_params.get("letter") or s.get("letter"))
with st.container(key="nav_bar", horizontal=True, wrap=True, gap="small"):
    for name, icon, key in NAV:
        contextual = name in ("analysis", "plan")
        params = {"letter": letter} if contextual and letter else {}
        current = page is PAGES[name] or (name == "plan" and page in (PAGES["guide"], PAGES["calendar"]))
        with st.container(key=f"dest_{name}" + ("_on" if current else "")):
            st.page_link(PAGES[name], label=ui.t(key), icon=f":material/{icon}:",
                         width="stretch", disabled=contextual and not letter, query_params=ui.nav_params(**params))

route = next(name for name, dest in PAGES.items() if page is dest)
with st.container(key="workspace"), st.container(key=f"route_{route}"):
    if page is PAGES["analysis"] and (sample := s.pop("animation", None)) and not s.reduced:
        from letterlens import documents, sample_letters
        filename = sample_letters.SAMPLES[sample]["file"]
        images, _ = documents.prepare([(filename, (HERE / "samples" / filename).read_bytes())])
        scene = reading_scene(images[0], ui.t("st1"), t["pause"], t["resume"])
        with st.container(key="screen"):
            st.html(f'<div class="demo-reading">{scene}</div>')
            with st.container(key="reply"):
                page.run()
    else:
        page.run()
