"""H. Family companion: helpers, consent-based sharing, activity, shared deadlines."""

from datetime import datetime
from urllib.parse import quote, urlsplit

import streamlit as st

from letterlens import family, storage, ui
from letterlens.ui import e, md, t

space = ui.space()
members = storage.list_members(space)
letters = storage.list_letters(space)
shares = storage.list_shares(space)


def share_url(token: str) -> str:
    try:
        u = urlsplit(st.context.url)
        return f"{u.scheme}://{u.netloc}/shared?share={token}"
    except Exception:
        return f"/shared?share={token}"


st.markdown(f'<h1 style="margin-bottom:0">{e(t("f_title"))}</h1><p class="ll-muted">{e(t("f_sub"))}</p>',
            unsafe_allow_html=True)
st.markdown(f'<div class="ll-chips"><span class="ll-chip ok">🔒 {e(t("f_never"))}</span></div>', unsafe_allow_html=True)

left, right = st.columns([1, 1])
with left:
    with ui.card("members", t("f_members")):
        if not members:
            st.markdown(t("f_no_members"))
        for m in members:
            a, b = st.columns([4, 1], vertical_alignment="center")
            a.markdown(f"👤 **{md(m['name'])}**" + (f" · {md(m['relation'])}" if m["relation"] else ""))
            if b.button(t("f_remove"), key=f"rm_{m['id']}", type="tertiary"):
                storage.remove_member(space, m["id"])
                st.rerun()
        with st.form("add_member", clear_on_submit=True, border=False):
            st.markdown(f"**{t('f_add')}**")
            name = st.text_input(t("f_name"), max_chars=60)
            relation = st.text_input(t("f_relation"), max_chars=40)
            phone = st.text_input(t("f_phone"), max_chars=20)
            if st.form_submit_button(t("f_add_btn"), type="primary") and name.strip():
                storage.add_member(space, name, relation, phone)
                st.rerun()

with right:
    with ui.card("share", t("f_share_t")):
        if not letters or not members:
            st.markdown(t("f_no_letters") if not letters else t("f_no_members"))
        else:
            ids = [L["id"] for L in letters]
            default = ids.index(st.query_params["letter"]) if st.query_params.get("letter") in ids else 0
            letter_id = st.selectbox(t("f_pick_letter"), ids, index=default,
                                     format_func=lambda i: next(L["result"]["title"] for L in letters if L["id"] == i))
            member_id = st.selectbox(t("f_pick_member"), [m["id"] for m in members],
                                     format_func=lambda i: next(m["name"] for m in members if m["id"] == i))
            member = next(m for m in members if m["id"] == member_id)
            st.markdown(f"**{t('f_what')}**")
            fields = [f for f in family.FIELDS if st.checkbox(t("fld_" + f), value=f in family.DEFAULT_FIELDS, key=f"fld_{f}")]
            consent = st.checkbox(t("f_consent", name=member["name"]), key="consent")
            if st.button(t("f_create"), type="primary", disabled=not (consent and fields)):
                token = storage.create_share(space, letter_id, member_id, fields)
                st.session_state["new_share"] = token
                st.rerun()
        if token := st.session_state.get("new_share"):
            shared = storage.open_share(token)
            if shared:
                link = share_url(token)
                st.success(t("f_link_ready"))
                st.code(link, language=None)
                view = family.shared_view(shared["letter"], shared["share"]["fields"])
                phone = "".join(ch for ch in shared["member"]["phone"] if ch.isdigit())
                st.link_button("💬 " + t("f_send_wa"), f"https://wa.me/{phone}?text=" + quote(family.whatsapp_text(view, link)))

ui.section(t("f_active"))
if not shares:
    with ui.card("no_shares"):
        st.markdown(t("f_none_shared"))
for s in shares:
    L = next((x for x in letters if x["id"] == s["letter"]), None)
    m = next((x for x in members if x["id"] == s["member"]), None)
    if not L or not m:
        continue
    with ui.card(f"share_{s['token'][:8]}"):
        st.markdown(f"**{md(L['result']['title'])}** → 👤 {md(m['name'])}")
        ui.chips(*[(t("fld_" + f), "ok") for f in s["fields"]],
                 (t("f_expires", date=ui.fmt_date(s["expires"][:10])), "muted"))
        if st.button(t("f_revoke"), key=f"revoke_{s['token'][:8]}"):
            storage.revoke_share(space, s["token"])
            st.session_state.pop("new_share", None)
            st.toast(t("f_revoked"))
            st.rerun()

l2, r2 = st.columns(2)
with l2, ui.card("fam_deadlines", t("f_deadlines")):
    shared_ids = {s["letter"] for s in shares if "deadlines" in s["fields"]}
    dls = [d for d in ui.letter_deadlines(letters) if d["letter"]["id"] in shared_ids and not d["done"]]
    if not dls:
        st.markdown(t("d_no_deadlines"))
    for d in dls:
        label, cls = ui.due_label(d["date"])
        st.markdown(f"**{md(d['title'])}**")
        ui.chips((f"📅 {ui.fmt_date(d['date'])}", ""), (label, cls))
with r2, ui.card("fam_activity", t("f_activity")):
    acts = storage.list_activity(space)
    if not acts:
        st.markdown(t("d_no_family"))
    for a in acts:
        key = "f_reviewed" if a["kind"] == "reviewed" else "f_note"
        when = datetime.fromisoformat(a["created"]).strftime("%d %b, %H:%M")
        st.markdown(f"👨‍👩‍👧 {t(key, name=md(a['member_name'] or '?'))}" + (f": “{md(a['text'])}”" if a["text"] else "")
                    + f"  \n<span class='ll-muted' style='font-size:.8em'>{when}</span>", unsafe_allow_html=True)
st.caption("ℹ️ " + t("f_notify_note"))
