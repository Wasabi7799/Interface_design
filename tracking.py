"""Session-scoped interaction tracking for the CL Taipei Streamlit frontend.

Streamlit reruns the whole script on every interaction, so a browser-side
``tracker.js`` does not fit. Instead this module keeps a tiny event buffer in
``st.session_state`` and uploads it in batches to the Django API.

Design notes
------------
* ``session_id`` is a random hex string created once per Streamlit session.
* ``seq`` is monotonic per session and mirrors the order of user operations.
* ``event_id`` is a UUID created per event and used as the idempotency key.
* ``page_duration`` is the time between two page entries inside this Streamlit
  session (server-side estimate). ``data.source`` marks it so the report can
  tell it apart from a browser ``visibilitychange`` measurement later.
"""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

import streamlit as st

UI_VERSION = "hw2-v1"
TEST_PHASE = "peer_visit"
MAX_BUFFER = 200
MAX_BATCH = 100


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_tracker() -> None:
    """Create the tracking keys once per Streamlit session."""
    st.session_state.setdefault("track_session_id", uuid.uuid4().hex)
    st.session_state.setdefault("track_seq", 0)
    st.session_state.setdefault("track_buffer", [])
    st.session_state.setdefault("track_marker", None)
    st.session_state.setdefault("track_page", "")
    st.session_state.setdefault("track_target", "")
    st.session_state.setdefault("track_page_started", time.monotonic())


def session_id() -> str:
    init_tracker()
    return st.session_state["track_session_id"]


def track(event_type: str, page_id: str, target_id: str = "", data: dict | None = None) -> dict:
    """Append one event to the in-memory buffer and return it."""
    init_tracker()
    st.session_state["track_seq"] = int(st.session_state.get("track_seq", 0)) + 1
    event = {
        "event_id": str(uuid.uuid4()),
        "session_id": st.session_state["track_session_id"],
        "seq": st.session_state["track_seq"],
        "event_type": event_type,
        "page_id": page_id or "unknown",
        "target_id": (target_id or "")[:64],
        "occurred_at": _now_iso(),
        "ui_version": UI_VERSION,
        "test_phase": TEST_PHASE,
        "data": data or {},
    }
    buffer = st.session_state.setdefault("track_buffer", [])
    buffer.append(event)
    if len(buffer) > MAX_BUFFER:
        del buffer[: len(buffer) - MAX_BUFFER]
    return event


def page_enter(page_id: str, target_id: str = "") -> None:
    """Record ``page_duration`` for the previous page and ``page_view`` for this one.

    Called on every rerun; it only emits when the ``(page_id, target_id)`` pair
    actually changed, so widget interactions do not create duplicate events.
    """
    init_tracker()
    marker = (page_id, target_id or "")
    if st.session_state.get("track_marker") == marker:
        return

    previous = st.session_state.get("track_page") or ""
    if previous:
        elapsed = time.monotonic() - float(st.session_state.get("track_page_started") or time.monotonic())
        visible_ms = int(max(0.0, elapsed) * 1000)
        track(
            "page_duration",
            previous,
            target_id=st.session_state.get("track_target") or "",
            data={"visible_ms": visible_ms, "reason": "route_change", "source": "server"},
        )

    st.session_state["track_marker"] = marker
    st.session_state["track_page"] = page_id
    st.session_state["track_target"] = target_id or ""
    st.session_state["track_page_started"] = time.monotonic()
    track(
        "page_view",
        page_id,
        target_id=target_id or "page",
        data={"target": target_id or ""},
    )


def flush(api_request) -> int:
    """Upload buffered events through the app's ``api_request`` helper.

    Returns the number of events accepted. If the request fails the buffer is
    kept so the next rerun can retry; tracking must never break the UI.
    """
    buffer = st.session_state.get("track_buffer") or []
    if not buffer:
        return 0
    batch = buffer[:MAX_BATCH]
    result = api_request("POST", "events/", payload={"events": batch})
    if result is None:
        return 0
    st.session_state["track_buffer"] = buffer[len(batch):]
    return len(batch)
