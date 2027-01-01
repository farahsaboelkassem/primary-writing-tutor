"""Keep children signed in and keep their writing safe when the page refreshes.

Streamlit forgets everything when a browser tab refreshes, sleeps, or loses its connection.
This module fixes three things:

1. STAY SIGNED IN. After sign-in, a random token is put in the page address (?s=...) and a second random
   value in a cookie in this browser. Supabase (student_sessions) only holds a hash of the two together. If
   the page reloads, both are there and the child is signed back in. A copied link does not work in another
   browser, because the cookie is missing. Signing out deletes the token.
   Tokens expire after SESSION_HOURS (default 8) and are renewed while the child is working.

2. AUTOSAVE. After every run, the child's work in progress (Writing Dojo parts, Marking Arena
   text, selections, the last marking result) is saved to Supabase (student_drafts, one row per
   student) whenever it has changed, and is put back on the next sign-in or refresh.

3. SWITCHING SECTIONS. Streamlit throws away a text box's contents when its section is not on
   screen. A copy is kept in memory and put back when the child returns.

If Supabase cannot be reached the app carries on, tells the child their work is not saved yet, and keeps
trying. See session_setup.sql for the tables.
"""
import hashlib
import json
import secrets
import time
from datetime import datetime, timedelta, timezone

import streamlit as st

TOKEN_PARAM = "s"
BROWSER_COOKIE = "otis_browser"
DEV_STUDENT = "dev-test-student"

# What counts as "work in progress".
KEEP_EXACT = (
    "age_band", "stage_confirmed", "nav_choice", "arena_text", "last_marking", "sp_band", "sp_lesson_pick", "todo_items", "book_local",
    "la_best", "gr_best", "language_done", "grammar_lessons_done",   # lesson progress
    "reading_best", "reading_solved",
    "xp_once", "marked_text_hashes",   # so once-a-day XP and 'already marked' checks survive a refresh
)
KEEP_PREFIXES = (
    "dojo_",         # Writing Dojo selections
    "draft_",        # Writing Dojo part text
    "topic_",        # Writing Dojo topic box
    "whole_prompt_", # generated writing prompt
    "fb_",           # feedback on a part
    "guide_",        # extra help for a part
    "arena_",        # Marking Arena selections and text
)
KEEP_TRUE_FALSE = ("stage_confirmed", "arena_use_dice")   # the only yes/no values worth keeping
MAX_BYTES = 400_000


# ------------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------------
def _client():
    from auth_progress import get_supabase_client  # imported here to avoid a circular import
    return get_supabase_client()


def _now():
    return datetime.now(timezone.utc)


def _hash(text):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def _cookie():
    try:
        return str(st.context.cookies.get(BROWSER_COOKIE) or "")
    except Exception:
        return ""


def _browser_id():
    """This browser's own random value. Made here the first time, then kept in a cookie (remember_browser)."""
    if not st.session_state.get("_browser_id"):
        st.session_state["_browser_id"] = _cookie() or secrets.token_urlsafe(24)
    return st.session_state["_browser_id"]


def remember_browser():
    """Put the browser value in a cookie. Draws nothing the child can see. Call once per run when signed in."""
    value = st.session_state.get("_browser_id")
    if not value or _cookie() == value:
        return
    from game_common import embed_html
    embed_html(
        "<script>document.cookie = " + json.dumps(f"{BROWSER_COOKIE}={value}; path=/; SameSite=Lax; max-age=31536000")
        + " + (location.protocol === 'http:' || parent.location.protocol === 'http:' ? '' : '; Secure');</script>", 1)


def _session_hash(token):
    return _hash(f"{token}|{_browser_id()}")


def _session_hours():
    try:
        return max(1, int(str(st.secrets.get("SESSION_HOURS", 8))))
    except Exception:
        return 8


def _disabled(flag):
    return st.session_state.get(f"_store_off_{flag}", False)


def _fail(flag, exc):
    """Log once, then stop trying so a missing table never slows the app down."""
    if not st.session_state.get(f"_store_off_{flag}"):
        print(f"[otis] {flag} switched off for this visit: {exc}")
    st.session_state[f"_store_off_{flag}"] = True


# Saving is different from the rest: it is never switched off. After a failure it waits a little, then tries again.
RETRY_SECONDS = (10, 20, 40, 60)


def _drafts_waiting():
    return time.time() < st.session_state.get("_drafts_retry_at", 0)


def _drafts_failed(exc):
    n = st.session_state.get("_drafts_fails", 0)
    st.session_state["_drafts_fails"] = n + 1
    st.session_state["_drafts_retry_at"] = time.time() + RETRY_SECONDS[min(n, len(RETRY_SECONDS) - 1)]
    print(f"[otis] drafts: could not reach the saved work (time {n + 1}), will try again: {exc}")


def _drafts_ok():
    st.session_state.pop("_drafts_fails", None)
    st.session_state.pop("_drafts_retry_at", None)


def _token():
    try:
        value = st.query_params.get(TOKEN_PARAM)
        return str(value) if value else ""
    except Exception:
        return ""


def _set_token(value):
    try:
        if value:
            st.query_params[TOKEN_PARAM] = value
        else:
            st.query_params.pop(TOKEN_PARAM, None)
    except Exception:
        pass


# ------------------------------------------------------------------
# 1. Stay signed in
# ------------------------------------------------------------------
def resume_session():
    """If the page address holds a valid token, sign that student back in. Returns the profile or None."""
    token = _token()
    if not token or _disabled("sessions"):
        return None
    if not _cookie():                     # a copied link opened somewhere else
        _set_token("")
        return None
    try:
        db = _client()
        res = (
            db.table("student_sessions").select("student_id")
            .eq("token_hash", _session_hash(token)).gt("expires_at", _now().isoformat()).execute()
        )
        if not res.data:
            _set_token("")
            return None
        student_id = res.data[0]["student_id"]
        prof = db.table("student_profiles").select("*").eq("student_id", student_id).execute()
        if not prof.data:
            _set_token("")
            return None
        from auth_progress import public_profile  # imported here to avoid a circular import
        profile = public_profile(prof.data[0])   # never keep PIN data in the session
        st.session_state["student_profile"] = profile
        st.session_state["_sess_for"] = student_id
        st.session_state["_sess_token"] = token
        st.session_state["_resumed"] = True   # a refresh: keep their place
        _extend(token)
        return profile
    except Exception as exc:
        _fail("sessions", exc)
        return None


def ensure_session(student_id):
    """Make sure this signed-in student has a token in the page address."""
    if student_id == DEV_STUDENT or _disabled("sessions"):
        return
    try:
        if st.session_state.get("_sess_for") == student_id:
            if time.time() - st.session_state.get("_sess_touch", 0) > 1800:
                _extend(st.session_state.get("_sess_token") or _token())
            return
        db = _client()
        token = _token()
        if token:
            res = (
                db.table("student_sessions").select("student_id")
                .eq("token_hash", _session_hash(token)).gt("expires_at", _now().isoformat()).execute()
            )
            if res.data and res.data[0]["student_id"] == student_id:
                st.session_state["_sess_for"] = student_id
                st.session_state["_sess_token"] = token
                return
        token = secrets.token_urlsafe(32)
        db.table("student_sessions").delete().lt("expires_at", _now().isoformat()).execute()  # tidy up
        db.table("student_sessions").insert({
            "token_hash": _session_hash(token),
            "student_id": student_id,
            "expires_at": (_now() + timedelta(hours=_session_hours())).isoformat(),
        }).execute()
        _set_token(token)
        st.session_state["_sess_for"] = student_id
        st.session_state["_sess_token"] = token
        st.session_state["_sess_touch"] = time.time()
    except Exception as exc:
        _fail("sessions", exc)


def _extend(token):
    if not token:
        return
    try:
        _client().table("student_sessions").update(
            {"expires_at": (_now() + timedelta(hours=_session_hours())).isoformat()}
        ).eq("token_hash", _session_hash(token)).execute()
        st.session_state["_sess_touch"] = time.time()
    except Exception as exc:
        _fail("sessions", exc)


def end_session():
    """Sign out: delete the token so the old address no longer works."""
    token = st.session_state.get("_sess_token") or _token()
    if token and not _disabled("sessions"):
        try:
            _client().table("student_sessions").delete().eq("token_hash", _session_hash(token)).execute()
        except Exception as exc:
            _fail("sessions", exc)
    _set_token("")


# ------------------------------------------------------------------
# 2 and 3. Work in progress
# ------------------------------------------------------------------
def _wanted(key):
    return isinstance(key, str) and (key in KEEP_EXACT or key.startswith(KEEP_PREFIXES))


def _keepable(key, value):
    """Buttons share the prefixes above and hold True or False. Putting one back crashes the page, so leave them out."""
    return _wanted(key) and (not isinstance(value, bool) or key in KEEP_TRUE_FALSE)


def _snapshot():
    out = {}
    for key, value in list(st.session_state.items()):
        if _keepable(key, value):
            try:
                json.dumps(value)
            except (TypeError, ValueError):
                continue
            out[key] = value
    return out


def _digest(data):
    return _hash(json.dumps(data, sort_keys=True, default=str))


def _is_text(key):
    return key == "arena_text" or key.startswith("draft_")


def _put_back(saved, late):
    """Put saved work into the session. late: the first try failed, so the child may already have typed something."""
    state = st.session_state
    for key, value in saved.items():
        if not _keepable(key, value):
            continue
        if key == "nav_choice" and (late or not state.get("_resumed")):
            continue                      # a fresh sign-in starts on Home; never move a child who is already working
        if key not in state or (late and not state[key]):
            state[key] = value
        elif late and key == "age_band" and not state.get("stage_confirmed"):
            state[key] = value            # only the default so far
        elif late and _is_text(key) and value and str(value).strip() not in str(state[key]):
            state[key] = f"{value}\n\n{state[key]}"   # keep both, so nothing is lost


def restore_state(student_id):
    """Call once per run, right after sign-in and before any widgets are drawn."""
    if student_id == DEV_STUDENT:
        return
    # Same visit: put back anything Streamlit dropped because its section was off screen.
    for key, value in st.session_state.get("_keep", {}).items():
        if key not in st.session_state:
            st.session_state[key] = value
    if st.session_state.get("_drafts_loaded") == student_id:
        return
    if _drafts_waiting() and not st.session_state.get("_save_now"):
        return
    try:
        res = _client().table("student_drafts").select("data").eq("student_id", student_id).execute()
        saved = res.data[0].get("data") if res.data else {}
    except Exception as exc:
        # Not loaded, so autosave_state must not save yet: it would write over the work we could not read.
        st.session_state["_drafts_late"] = True
        _drafts_failed(exc)
        return
    _drafts_ok()
    late = bool(st.session_state.pop("_drafts_late", False))
    st.session_state["_drafts_loaded"] = student_id
    _put_back(saved if isinstance(saved, dict) else {}, late)
    st.session_state["_draft_digest"] = None if late else _digest(_snapshot())
    st.session_state["_keep"] = _snapshot()


NOT_SAVED = ("Your latest writing is not saved yet. Keep this page open. Otis will try again as you work, "
             "or you can press Save my work.")


def _stamp_saved():
    st.session_state["_saved_ts"] = time.time()
    _show_saved_line()


def _show_saved_line():
    """Update the little 'Saved' line under the sidebar button (it is drawn earlier in the same run)."""
    slot = st.session_state.get("_save_slot")
    ts = st.session_state.get("_saved_ts")
    if slot is None:
        return
    try:
        if st.session_state.get("_drafts_fails"):
            slot.warning(NOT_SAVED)
            return
        if not ts:
            slot.caption("Your writing also saves by itself as you work.")
            return
        mins = int((time.time() - ts) // 60)
        slot.caption("✅ Saved just now" if mins < 1 else f"✅ Saved {mins} min ago")
    except Exception:
        pass


def autosave_state(student_id):
    """Call at the very end of every run. Saves when something changed, or at once when the child pressed
    'Save my work' (then it also says so, and says so honestly if it could not save)."""
    force = bool(st.session_state.pop("_save_now", False))
    if student_id == DEV_STUDENT:
        if force:
            st.toast("Saving is switched off in test mode.", icon="ℹ️")
        return
    data = _snapshot()
    st.session_state["_keep"] = data          # in-memory copy for section switching
    if st.session_state.get("_drafts_loaded") != student_id or (_drafts_waiting() and not force):
        if force:
            st.toast(NOT_SAVED, icon="⚠️")
        _show_saved_line()
        return
    digest = _digest(data)
    if digest == st.session_state.get("_draft_digest"):
        _drafts_ok()                          # back to what was last saved, so nothing is waiting
        if force:                             # nothing new since the last save, so it is already safe
            _stamp_saved()
            st.toast("Your work is saved!", icon="💾")
        else:
            _show_saved_line()
        return
    payload = data
    if len(json.dumps(payload)) > MAX_BYTES:
        payload = {k: v for k, v in payload.items() if not k.startswith(("guide_", "fb_"))}
    if len(json.dumps(payload)) > MAX_BYTES:
        payload = {k: v for k, v in payload.items() if k != "last_marking"}
    try:
        _client().table("student_drafts").upsert(
            {"student_id": student_id, "data": payload, "updated_at": _now().isoformat()},
            on_conflict="student_id",
        ).execute()
        st.session_state["_draft_digest"] = digest
        _drafts_ok()
        _stamp_saved()
        if force:
            st.toast("Your work is saved!", icon="💾")
    except Exception as exc:
        first = not st.session_state.get("_drafts_fails")
        _drafts_failed(exc)
        _show_saved_line()
        if force or first:
            st.toast(NOT_SAVED, icon="⚠️")


def drop_invalid_choice(key, options):
    """Stop a restored choice from crashing a menu whose options have changed."""
    if key in st.session_state and st.session_state[key] not in list(options):
        st.session_state.pop(key, None)


def save_button(key="side", label="💾 Save my work"):
    """A 'Save my work' button. Pressing it also commits the box the child was typing in, and the save itself
    happens at the end of the run (autosave_state), once every box has been read."""
    if st.button(label, key=f"save_work_{key}", use_container_width=True,
                 help="Saves what you are writing to your account."):
        st.session_state["_save_now"] = True


def saved_note():
    """The sidebar: a Save my work button and a line saying when it last saved."""
    if st.session_state.get("_drafts_loaded") or st.session_state.get("_drafts_late"):
        save_button("side")
        st.session_state["_save_slot"] = st.empty()
        _show_saved_line()
