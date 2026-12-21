"""G. Calendar and reminders: month view, coming up, overdue, weekly workload."""

from datetime import date

import streamlit as st

from letterlens import deadlines, storage, ui
from letterlens.ui import e, t

letters = storage.list_letters(ui.space())
items = ui.letter_deadlines(letters)
today = date.today()

st.markdown(f'<h1>{e(t("c_title"))}</h1>', unsafe_allow_html=True)
st.caption(t("c_only_confirmed"))

offset = st.session_state.setdefault("cal_offset", 0)
year, month = divmod(today.year * 12 + today.month - 1 + offset, 12)
month += 1

cal, side = st.columns([3, 2])
with cal, ui.card("month"):
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", wrap=False, key="cal_nav"):
        if st.button("◀", key="cal_prev"):
            st.session_state["cal_offset"] -= 1
            st.rerun()
        st.markdown(f'<div class="ll-big" style="text-align:center;white-space:nowrap;font-size:1.25rem">{e(t("month_" + str(month)))} {year}</div>',
                    unsafe_allow_html=True)
        if st.button("▶", key="cal_next"):
            st.session_state["cal_offset"] += 1
            st.rerun()
    by_day: dict[str, list] = {}
    for d in items:
        by_day.setdefault(d["date"], []).append(d)
    cells = [f'<div class="h">{e(w)}</div>' for w in t("weekdays").split(",")]
    for week in deadlines.month_grid(year, month):
        for day in week:
            if day is None:
                cells.append('<div class="d empty"></div>')
                continue
            dots = ""
            for d in by_day.get(day.isoformat(), []):
                cls = "done" if d["done"] else ("due" if day < today else "soon" if (day - today).days <= ui.settings()["remind_days"] else "")
                dots += f'<span class="ll-dot {cls}" title="{e(d["title"])}">{e(d["title"])}</span>'
            cells.append(f'<div class="d{" today" if day == today else ""}"><b>{day.day}</b>{dots}</div>')
    st.markdown(f'<div class="ll-cal">{"".join(cells)}</div>', unsafe_allow_html=True)
    if offset and st.button(t("c_today"), key="cal_today"):
        st.session_state["cal_offset"] = 0
        st.rerun()

with side:
    open_items = [d for d in items if not d["done"]]
    overdue = [d for d in open_items if d["date"] < today.isoformat()]
    upcoming = [d for d in open_items if d["date"] >= today.isoformat()]
    start, end = deadlines.week_of(today)
    this_week = [d for d in open_items if start.isoformat() <= d["date"] <= end.isoformat()]
    with ui.card("workload", t("c_workload")):
        st.markdown(f'<div class="ll-big">{e(t("c_week_load", n=len(this_week)))}</div>', unsafe_allow_html=True)
        pct = min(100, len(this_week) * 25)
        st.markdown(f'<div class="ll-bar"><span style="width:{pct}%"></span></div>', unsafe_allow_html=True)
    if overdue:
        with ui.card("overdue", "🔴 " + t("overdue")):
            for d in overdue:
                st.markdown(f"**{ui.md(d['title'])}** — {ui.fmt_date(d['date'])}")
    with ui.card("upcoming", t("c_upcoming")):
        if not upcoming:
            st.markdown(t("d_no_deadlines"))
        for d in upcoming[:8]:
            label, cls = ui.due_label(d["date"])
            st.markdown(f"**{ui.md(d['title'])}**")
            ui.chips((f"📅 {ui.fmt_date(d['date'])}", ""), (label, cls))
            if st.button(t("d_open"), key=f"cal_open_{d['letter']['id']}_{d['index']}"):
                ui.go("plan", letter=d["letter"]["id"])
    if open_items:
        st.download_button("🗓️ " + t("c_ics_all"),
                           deadlines.make_ics([(f"{d['letter']['id']}-{d['index']}", d["title"], d["date"]) for d in open_items],
                                              ui.settings()["remind_days"]),
                           file_name="letter-lens-deadlines.ics", mime="text/calendar", width="stretch")
        st.caption(t("c_ics_note", n=ui.settings()["remind_days"]))
