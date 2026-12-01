# -*- coding: utf-8 -*-
"""UI for anecdotes: the moment itself, the stamp board, and the admin archive.

Design: `docs/ANECDOTE-DESIGN.md`. Stamps are the visitor-facing surface; the archive is
the operator's background view. The moment is *offered*, never automatic — the visitor
asks what the Heir is doing.
"""
from __future__ import annotations

import streamlit as st

from src.world import anecdotes as an


def _name_of(manager, heir_id: str) -> str:
    try:
        return manager.get_character_info(heir_id)["name"]
    except Exception:
        return heir_id


def render_moment(manager, heir_id: str, place: str, clock, *, key_prefix: str = "an") -> None:
    """One anecdote, if the deck still has one: ask, read, keep the stamp.

    The row is kept in session state, so the scene stays on screen after the button is
    pressed instead of vanishing on the next rerun.
    """
    entry = an.pick(heir_id)
    if entry is None:
        row_now = st.session_state.get(f"{key_prefix}_{heir_id}_row")
        if row_now:
            _show_row(row_now)
        return
    heir_name = _name_of(manager, heir_id)
    uid = f"{key_prefix}_{heir_id}"

    row = st.session_state.get(uid + "_row")
    if row:
        _show_row(row)
        return

    st.caption(f"**{heir_name}** is {entry['task']} — something is slightly off.")
    if st.button("Ask what is going on", key=uid + "_go"):
        def chat_fn(prompt: str) -> str:
            try:
                return manager.chat(heir_id, prompt, extra_system=an.STYLE_RULES)
            except Exception:
                return ""

        with st.spinner(f"{heir_name} answers…"):
            lines = an.compose(entry, heir_name, place, clock.period_name,
                               chat_fn=chat_fn if _llm_ready() else None)
            made = an.record(heir_id, entry, lines, clock, place)
            an.remember(manager, made, heir_name)
        st.session_state[uid + "_row"] = made
        _show_row(made)


def _show_row(row: dict) -> None:
    for line in row.get("lines") or []:
        st.markdown(f"> {line}")
    st.caption(f"Stamp kept — *{row['title']}* · {row.get('place','')} · "
               f"{row.get('day_label','')}")
    if row.get("trace"):
        life = an.trace_lifetime_days(row.get("weight", 5))
        lasts = "it will stay" if life is None else f"it will fade in about {life} days"
        st.caption(f"The place remembers: {row['trace']} ({lasts}).")


def _llm_ready() -> bool:
    """Is a local model answering right now?

    A one-second probe, because the alternative is a click that appears to hang while the
    client retries an unreachable Ollama. When it is down the deterministic fallback text
    is used, so the feature still works offline.
    """
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 11434), timeout=1.0):
            return True
    except Exception:
        return False


def render_stamp_board(manager=None) -> None:
    """Collected stamps per Heir — the visitor-facing progress view."""
    board = an.stamp_board()
    if not board:
        return
    total_met = sum(v["met"] for v in board.values())
    total_all = sum(v["total"] for v in board.values())
    st.markdown(f"### Anecdote stamps · **{total_met}/{total_all}**")
    st.caption("Small moments caught with an Heir. Each is met once, then kept.")
    rows = []
    for heir, counts in board.items():
        if counts["met"] == 0 and counts["total"] == 0:
            continue
        rows.append({
            "Heir": _name_of(manager, heir) if manager else heir,
            "stamps": counts["met"],
            "of": counts["total"],
            "marks": "\u2022" * counts["met"] or "\u2014",
        })
    rows.sort(key=lambda r: (-r["stamps"], r["Heir"]))
    st.table(rows)


def render_archive() -> None:
    """Administrator view: every anecdote ever met, with its text and trace."""
    rows = an.all_anecdotes()
    if not rows:
        st.caption("No anecdotes met yet.")
        return
    heirs = sorted({r.get("heir", "") for r in rows})
    pick = st.selectbox("Filter by Heir", ["(all)"] + heirs, key="an_arch_who")
    show = [r for r in rows if pick == "(all)" or r.get("heir") == pick]
    st.caption(f"{len(show)} anecdote(s) · archive is operator-only")
    for r in reversed(show):
        with st.expander(f"{r.get('title')} — {r.get('heir')} · {r.get('day')}"):
            st.caption(f"{r.get('place')} · weight {r.get('weight')} · "
                       f"{r.get('day_label','')}")
            for line in r.get("lines") or []:
                st.markdown(f"> {line}")
            if r.get("trace"):
                life = an.trace_lifetime_days(r.get("weight", 5))
                state = "permanent" if life is None else f"{life} days"
                st.caption(f"Trace: {r['trace']} · {state}")
    traces = an.live_traces(_now_clock())
    if traces:
        st.markdown("#### Traces still standing")
        st.table([{"what": t["what"], "where": t.get("place", ""),
                   "weight": t.get("weight"),
                   "age (days)": t.get("age"),
                   "state": "permanent" if t.get("permanent") else "fading"}
                  for t in traces])


def _now_clock():
    try:
        from src.world.world_state import WorldState
        return WorldState().clock
    except Exception:
        return None
