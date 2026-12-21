"""Remember only display preferences in this browser, never letter data."""
import streamlit as st

FIELDS = ("display_name", "lang", "scale", "reduced")

storage = st.components.v2.component("letter_lens_preferences", js="""
export default function({data, setTriggerValue}) {
    const key = "letter-lens.preferences.v1";
    try {
        if (data.action === "load") {
            let profile = null;
            try { profile = JSON.parse(localStorage.getItem(key)); }
            catch (error) { if (!(error instanceof SyntaxError)) throw error; }
            setTriggerValue("loaded", {profile});
        } else if (data.action === "save") {
            localStorage.setItem(key, JSON.stringify(data.profile));
        } else if (data.action === "clear") {
            localStorage.removeItem(key);
        }
    } catch {
        setTriggerValue("failed", true);
    }
}
""")


def valid(profile):
    return (isinstance(profile, dict)
            and isinstance(profile.get("display_name"), str)
            and len(profile["display_name"]) <= 40
            and type(profile.get("lang")) is int and 0 <= profile["lang"] < 4
            and type(profile.get("scale")) is int and 0 <= profile["scale"] < 3
            and type(profile.get("reduced")) is bool)


def sync():
    s = st.session_state
    action = s.pop("preference_action", "idle" if s.get("profile_loaded") else "load")
    data = {"action": action}
    if action == "save":
        data["profile"] = {k: s[k] for k in FIELDS}
    response = storage(key="device_preferences", data=data, height=1,
                       on_loaded_change=lambda: None, on_failed_change=lambda: None)
    if response.failed:
        s.storage_error = True
        s.profile_loaded = True
    if not s.get("profile_loaded"):
        if not response.loaded:
            st.stop()
        saved = response.loaded.get("profile")
        if valid(saved):
            s.update({k: saved[k] for k in FIELDS})
            s.started = True
        s.profile_loaded = True


def remember():
    if st.session_state.started:
        st.session_state.preference_action = "save"


def logout():
    s = st.session_state
    for key in list(s):
        if key != "device_preferences":
            del s[key]
    st.query_params.clear()
    s.signed_out = True
    s.profile_loaded = True
    s.preference_action = "clear"
