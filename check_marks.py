"""A private page where the app's owner checks Otis's marks, so Otis can learn from them later.

Open it by adding ?page=check-marks to the app's address. It is not in any menu, and it stays shut unless
CHECK_MARKS_PASSCODE (12 characters or more) is in the Streamlit secrets.

  Permission   one switch per child, off until the owner turns it on. Without it, nothing that child wrote is shown here.
  Check marks  agree with each mark or correct it.
  Progress     how many pieces are ready, and how often Otis's marks were right.

Nothing is trained here. training_examples() hands over the checked pieces, with names taken out. They must never be put
in the GitHub repository, which is public. The tables are in training_setup.sql.
"""
import hmac
import re
import threading
import time
from datetime import datetime, timezone

import streamlit as st

import emailer
from writing_store import MISTAKE_TYPES, SCORE_COLUMNS
from writing_tutor import CATEGORY_LABELS, RUBRICS

PAGE = "check-marks"
MAX_MARKS = RUBRICS["Fiction (Story)"]["max"]          # the same for fiction and non-fiction
MIN_PASSCODE = 12
MAX_TRIES, LOCK_SECONDS = 5, 15 * 60                   # shared by everyone, so opening a new tab doesn't reset it
STAY_OPEN_SECONDS = 30 * 60
TARGETS = ((50, "enough to test how often Otis is right"), (300, "enough to retrain Otis to spot mistakes better"),
           (1000, "the least before thinking about Otis marking without the AI"))

_lock = threading.Lock()
_tries = []


# ------------------------------------------------------------------
# The passcode
# ------------------------------------------------------------------
def wanted():
    """True when the address asks for this page."""
    return st.query_params.get("page") == PAGE


def try_passcode(typed, now=None):
    """Returns "ok", "wrong", "locked" or "off"."""
    now = now or time.time()
    real = emailer.get_setting("CHECK_MARKS_PASSCODE").strip()
    if len(real) < MIN_PASSCODE:
        return "off"
    with _lock:
        _tries[:] = [t for t in _tries if now - t < LOCK_SECONDS]
        if len(_tries) >= MAX_TRIES:
            return "locked"
        if hmac.compare_digest(str(typed or "").strip().encode("utf-8"), real.encode("utf-8")):
            _tries.clear()
            return "ok"
        _tries.append(now)
    return "wrong"


def _unlocked():
    if time.time() - st.session_state.get("_check_open", 0) < STAY_OPEN_SECONDS:
        st.session_state["_check_open"] = time.time()
        return True
    st.session_state.pop("_check_open", None)
    if try_passcode("") == "off":
        st.info("This page isn't switched on.")
        return False
    with st.form("check_passcode", clear_on_submit=True):
        typed = st.text_input("Passcode", type="password", autocomplete="off")
        sent = st.form_submit_button("Open")
    if sent:
        answer = try_passcode(typed)
        if answer == "ok":
            st.session_state["_check_open"] = time.time()
            st.rerun()
        st.error("Too many tries. Please wait 15 minutes." if answer == "locked" else "That passcode isn't right.")
    return False


# ------------------------------------------------------------------
# Reading and saving
# ------------------------------------------------------------------
def _rows(make_query):
    """Every row that make_query() finds, a page at a time (Supabase returns at most 1,000 at once)."""
    out, size = [], 1000
    while True:
        page = make_query().range(len(out), len(out) + size - 1).execute().data or []
        out += page
        if len(page) < size:
            return out


def permissions(db):
    """{student_id: True or False}. A child with no row has no permission."""
    return {r["student_id"]: r["allowed"] is True for r in
            _rows(lambda: db.table("training_permission").select("student_id,allowed").order("student_id"))}


def set_permission(db, student_id, allowed):
    db.table("training_permission").upsert({
        "student_id": student_id, "allowed": bool(allowed), "updated_at": datetime.now(timezone.utc).isoformat(),
    }, on_conflict="student_id").execute()


def waiting(db):
    """Marked pieces nobody has checked yet, oldest first, only from children with permission."""
    allowed = [s for s, ok in permissions(db).items() if ok]
    if not allowed:
        return []
    done = {r["writing_id"] for r in _rows(lambda: db.table("writing_checks").select("writing_id").order("writing_id"))}
    rows = _rows(lambda: db.table("student_writing").select("*").eq("source", "marking_arena").in_("student_id", allowed).order("id"))
    return [r for r in rows if r.get("body") and r["id"] not in done]


def clean_rows(rows, text):
    """The corrected mistakes, tidied. Returns (rows, words that are not in the writing)."""
    written, out, missing = " ".join(str(text).split()).lower(), [], []
    for r in rows:
        wrote, better = (" ".join(str(r.get(k) or "").split())[:300] for k in ("wrote", "better"))
        if not wrote:
            continue
        if wrote.lower() not in written:
            missing.append(wrote)
            continue
        out.append({"type": r.get("type") if r.get("type") in MISTAKE_TYPES else "other", "wrote": wrote, "better": better})
    return out, missing


def save_check(db, piece, marks, mistakes, hide_words="", use=True):
    ai = {k: int(piece.get(col) or 0) for k, col in SCORE_COLUMNS.items()}
    was, _ = clean_rows(piece.get("mistakes") or [], piece["body"])
    verdict = "not used" if not use else "agreed" if marks == ai and mistakes == was else "corrected"
    db.table("writing_checks").upsert({
        "writing_id": piece["id"], "verdict": verdict, **{col: int(marks[k]) for k, col in SCORE_COLUMNS.items()},
        "mistakes": mistakes, "hide_words": " ".join(str(hide_words or "").split())[:500], "ai_marks": ai,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }, on_conflict="writing_id").execute()
    return verdict


# ------------------------------------------------------------------
# Handing pieces over for training
# ------------------------------------------------------------------
def hide_names(text, names):
    """Swap each name for [name], longest first, so "Sara Ali" goes before "Sara"."""
    parts = set()
    for n in names:
        n = " ".join(str(n or "").split())
        parts |= {n, *n.split()} if n else set()
    for n in sorted((p for p in parts if len(p) > 1), key=len, reverse=True):
        text = re.sub(r"(?<!\w)" + re.escape(n) + r"(?!\w)", "[name]", text, flags=re.I)
    return text


def training_examples(db):
    """Checked pieces from children with permission right now, with no names and nothing that says who wrote them."""
    out = []
    for r in _rows(lambda: db.table("training_pieces").select("*").order("id")):
        names = [r.get("display_name"), *str(r.get("hide_words") or "").split(",")]
        out.append({
            "genre": r["genre"], "subgenre": r["subgenre"], "age_band": r["age_band"], "text": hide_names(r["body"], names),
            "marks": {k: r[col] for k, col in SCORE_COLUMNS.items()}, "ai_marks": r["ai_marks"],
            "mistakes": [{**m, "wrote": hide_names(m["wrote"], names), "better": hide_names(m["better"], names)} for m in r["mistakes"]],
        })
    return out


def agreement(examples):
    """{skill: how often Otis gave exactly the checked mark, as a percentage}."""
    return {k: round(100 * sum(e["ai_marks"].get(k) == e["marks"][k] for e in examples) / len(examples)) for k in SCORE_COLUMNS} if examples else {}


# ------------------------------------------------------------------
# The page
# ------------------------------------------------------------------
def _permission_changed(db, student_id, key):
    try:
        set_permission(db, student_id, st.session_state[key])
    except Exception as exc:
        st.session_state[key] = not st.session_state[key]
        st.session_state["_check_msg"] = ("error", "That wasn't saved. Please try again.")
        print(f"[otis] check marks: permission not saved: {type(exc).__name__}")


def _permission_tab(db):
    st.write("Turn a child on only after their parent has agreed that their writing can be used to train Otis. "
             "If you turn a child off, their pieces stop being used from then on.")
    now = permissions(db)
    kids = _rows(lambda: db.table("student_profiles").select("student_id,display_name,grade_level").order("student_id"))
    try:
        agreed = {r["student_id"] for r in _rows(lambda: db.table("teaser_children").select("student_id").eq("training_consent", True).order("student_id"))}
    except Exception:                       # teaser_setup.sql hasn't been run, so there are no such children yet
        agreed = set()
    for kid in kids:
        sid, key = kid["student_id"], f"perm_{kid['student_id']}"
        st.session_state.setdefault(key, now.get(sid, False))
        st.toggle(f"{kid.get('display_name') or sid} ({sid})", key=key, on_change=_permission_changed, args=(db, sid, key),
                  # On the Try Otis page the parent chose for themselves, so a no can't be turned into a yes here.
                  disabled=sid.startswith("try-") and sid not in agreed)


def _check_tab(db):
    todo = waiting(db)
    if not todo:
        st.info("Nothing to check. Pieces appear here once they've been marked and the child's permission is on.")
        return
    piece = todo[0]
    pid = piece["id"]
    st.caption(f"{len(todo)} to check")
    st.markdown("**Piece**")
    st.text(f"{piece.get('title') or 'No title'} · {piece.get('subgenre') or piece.get('genre')} · {piece.get('age_band')} · "
            f"{piece.get('word_count')} words")
    with st.container(border=True):
        st.text(piece["body"])                     # st.text: a child's words are never read as formatting
    fb = piece.get("feedback") or {}
    with st.expander("What Otis told the child"):
        for k in ("strengths", "improvements", "wish"):
            if fb.get(k):
                st.text(fb[k])
    with st.form(f"check_{pid}"):
        st.markdown("**Marks.** These are Otis's. Change any that are wrong.")
        marks = {}
        for col, (k, field) in zip(st.columns(5), SCORE_COLUMNS.items()):
            marks[k] = int(col.number_input(f"{CATEGORY_LABELS[k]} (out of {MAX_MARKS[k]})", 0, MAX_MARKS[k],
                                            int(piece.get(field) or 0), key=f"mark_{pid}_{k}"))
        st.markdown("**Mistakes.** Fix or delete wrong ones, and add any Otis missed. Copy the child's words exactly.")
        start = [{"wrote": m.get("wrote", ""), "better": m.get("better", ""), "type": m.get("type", "other")}
                 for m in piece.get("mistakes") or []] or [{"wrote": "", "better": "", "type": "spelling"}]
        rows = st.data_editor(
            start, key=f"fix_{pid}", num_rows="dynamic", use_container_width=True,
            column_config={"wrote": st.column_config.TextColumn("The child wrote"), "better": st.column_config.TextColumn("It should be"),
                           "type": st.column_config.SelectboxColumn("Kind", options=list(MISTAKE_TYPES))},
        )
        hide = st.text_input("Real names to hide, with commas between them",
                             help="The child's own name is hidden already. Add friends, family, teachers and the school.", key=f"hide_{pid}")
        a, b = st.columns(2)
        save = a.form_submit_button("✅ Save this check", type="primary", use_container_width=True)
        skip = b.form_submit_button("Don't use this piece", use_container_width=True)
    if save or skip:
        mistakes, missing = clean_rows(rows, piece["body"])
        if save and missing:
            st.error("These words aren't in the writing, so please copy them exactly: " + "; ".join(missing))
            return
        try:
            verdict = save_check(db, piece, marks, mistakes, hide, use=save)
        except Exception as exc:
            print(f"[otis] check marks: not saved: {type(exc).__name__}")
            st.error("That wasn't saved. Please try again.")
            return
        st.session_state["_check_msg"] = ("ok", {"agreed": "Saved. You agreed with Otis.", "corrected": "Saved with your corrections.",
                                                 "not used": "That piece won't be used."}[verdict])
        st.rerun()


def _progress_tab(db):
    examples = training_examples(db)
    st.metric("Checked pieces ready to use", len(examples))
    goal = next((t for t in TARGETS if len(examples) < t[0]), TARGETS[-1])
    st.progress(min(1.0, len(examples) / goal[0]), text=f"Next: {goal[0]} pieces, {goal[1]} (a rough estimate)")
    if examples:
        st.markdown("**How often Otis gave the same mark as you**")
        for k, pct in agreement(examples).items():
            st.text(f"{CATEGORY_LABELS[k]}: {pct}%")
        if len(examples) < 50:
            st.caption("With fewer than 50 pieces, these can swing a lot.")


def render_check_marks(db):
    st.markdown("## 🦉 Check Otis's marks")
    if not _unlocked():
        return
    if st.button("🔒 Lock this page"):
        st.session_state.pop("_check_open", None)
        st.rerun()
    msg = st.session_state.pop("_check_msg", None)
    if msg:
        (st.success if msg[0] == "ok" else st.error)(msg[1])
    if db is None:
        st.error("The database can't be reached right now.")
        return
    try:
        part = st.radio("Show", ["Check marks", "Permission", "Progress"], horizontal=True, key="_check_part")
        {"Check marks": _check_tab, "Permission": _permission_tab, "Progress": _progress_tab}[part](db)
    except Exception as exc:
        if type(exc).__name__ in ("RerunException", "StopException"):
            raise
        print(f"[otis] check marks: {type(exc).__name__} {getattr(exc, 'code', '') or ''}")   # never the message: it can quote writing
        st.error("This page couldn't load. Has training_setup.sql been run in Supabase?")
