"""My Writing Book: every piece a child gets marked is kept, so they can read it again, improve it,
write the same prompt again, and watch their marks grow.

How pieces and drafts fit together
----------------------------------
* Each time a piece is marked in the Marking Arena it is saved as one DRAFT.
* Drafts with the same title or prompt belong to one PIECE (the title is compared without capital
  letters, punctuation or extra spaces). Write "The Lost Dragon" again and it becomes draft 2.
* In the Book, "Improve this draft" opens the Marking Arena with that draft's words ready to edit,
  and "Write it again from scratch" opens it empty with the same prompt. Both keep the title, so the
  new marks land in the same piece.

What is kept and what is not
----------------------------
Only writing that has passed the safeguarding checks AND been marked is saved (see safeguarding.py),
so a worrying piece is never stored. The Book belongs to the signed-in child's account. Parent
reports never include writing.

Storage is the student_writing_book table (see writing_book_setup.sql). If the table is missing or
Supabase is down, drafts are kept for the visit and saved with the child's work in progress, so
nothing breaks.
"""
import html
import re
import uuid
from datetime import datetime, timezone

import streamlit as st

from landing_page import NAV_ARENA

TABLE = "student_writing_book"
MAX_TEXT = 12000          # longest piece kept
MAX_LOCAL = 8             # drafts kept in the session when the table is not available
MAX_DRAFTS = 30           # per piece
SHOW_PIECES = 30
SKILLS = ("Wc", "Wv", "Wg", "Ws", "Ww")
RUBRIC_NAMES = ("Fiction (Story)", "Non-Fiction")
BOOK_CSS = """
<style>
.wb-note { background:#fffdf7; border:2px solid #efe3bd; border-left:8px solid #6b63d9; border-radius:14px;
  padding:.5rem .9rem; color:#2b2a4a; margin:.4rem 0; }
.wb-trend { font-family:'Fredoka','Baloo 2',sans-serif; font-weight:700; color:#b25200; }
.wb-up { color:#1e7a46; font-weight:800; } .wb-down { color:#b3261e; font-weight:800; } .wb-same { color:#5b5a73; font-weight:800; }
</style>
"""


# ------------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------------
def _now():
    return datetime.now(timezone.utc).isoformat()


def norm_title(title):
    """Titles match when they are the same words, whatever the capitals, punctuation or spacing."""
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", str(title or "").lower()).split())[:80]


def default_title(text, subgenre=""):
    words = str(text or "").split()
    if words:
        return " ".join(words[:6]).strip(" ,.;:!?-") + ("…" if len(words) > 6 else "")
    return str(subgenre or "My piece")[:60]


def _dict(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.strip():
        try:
            import json
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}
    return {}


def _clip(value, limit):
    return " ".join(str(value or "").split())[:limit]


def _local_rows():
    return list(st.session_state.get("book_local") or [])


def _invalidate():
    st.session_state.pop("_book_rows", None)


# ------------------------------------------------------------------
# Reading and grouping
# ------------------------------------------------------------------
def load_rows(db, student_id, force=False):
    """Every saved draft for this child, oldest first (cached for the visit; saving refreshes it)."""
    cache = st.session_state.get("_book_rows")
    if cache and cache.get("sid") == student_id and not force:
        return cache["rows"]
    rows = []
    if db is not None and student_id:
        try:
            rows = (db.table(TABLE).select("*").eq("student_id", student_id).order("created_at")
                    .limit(600).execute().data or [])
            st.session_state["_book_db_ok"] = True
        except Exception as exc:
            st.session_state["_book_db_ok"] = False
            print(f"[inky] writing book: could not read the table (has writing_book_setup.sql been run?): {exc}")
    have = {(r.get("piece_id"), r.get("attempt_no")) for r in rows}
    rows = rows + [r for r in _local_rows() if (r.get("piece_id"), r.get("attempt_no")) not in have]
    st.session_state["_book_rows"] = {"sid": student_id, "rows": rows}
    return rows


def group_pieces(rows):
    """Drafts grouped into pieces, most recently worked on first."""
    by_piece = {}
    for r in rows:
        by_piece.setdefault(r.get("piece_id"), []).append(r)
    pieces = []
    for pid, drafts in by_piece.items():
        drafts.sort(key=lambda r: int(r.get("attempt_no") or 0))
        scored = [int(r["total_score"]) for r in drafts if r.get("total_score") is not None]
        pieces.append({
            "piece_id": pid, "key": norm_title(drafts[0].get("title")),
            "title": drafts[-1].get("title") or drafts[0].get("title") or "My piece",
            "drafts": drafts, "latest": drafts[-1], "scores": scored,
            "best": max(scored) if scored else None, "when": str(drafts[-1].get("created_at") or ""),
        })
    pieces.sort(key=lambda p: p["when"], reverse=True)
    return pieces


# ------------------------------------------------------------------
# Saving a marked piece
# ------------------------------------------------------------------
def save_attempt(db, student_id, *, title, prompt_text="", genre="", subgenre="", text="", result=None):
    """Keep a marked piece as the next draft of its piece. Call only for writing that passed the safeguarding checks.

    Returns {"saved", "piece_id", "attempt_no", "title", "prev_total", "best_prev", "where"}. Never raises.
    """
    try:
        text = str(text or "").strip()
        result = result or {}
        if not text or not student_id or result.get("total") is None:
            return {"saved": False}
        pieces = group_pieces(load_rows(db, student_id))
        clean_title = _clip(title, 80) or default_title(text, subgenre)
        match = next((p for p in pieces if p["key"] == norm_title(clean_title)), None)
        if match:
            if len(match["drafts"]) >= MAX_DRAFTS:
                return {"saved": False, "reason": "full", "title": match["title"]}
            piece_id = match["piece_id"]
            attempt_no = max(int(d.get("attempt_no") or 0) for d in match["drafts"]) + 1
            prev_total = match["latest"].get("total_score")
            best_prev = match["best"]
        else:
            piece_id, attempt_no, prev_total, best_prev = uuid.uuid4().hex[:12], 1, None, None

        scores = {k: int((result.get("scores") or {}).get(k, 0)) for k in SKILLS}
        row = {
            "student_id": student_id, "piece_id": piece_id, "attempt_no": attempt_no, "title": clean_title,
            "prompt_text": _clip(prompt_text, 300), "genre": str(genre or "")[:30], "subgenre": _clip(subgenre, 80),
            "body": text[:MAX_TEXT], "word_count": int(result.get("word_count") or len(text.split())),
            "total_score": int(result["total"]), "scores": scores, "band": str(result.get("band") or "")[:20],
            "feedback": {k: _clip(result.get(k), 1500) for k in ("strengths", "improvements", "wish")},
            "created_at": _now(),
        }
        where = "book"
        try:
            if db is None:
                raise RuntimeError("no database connection")
            db.table(TABLE).insert(row).execute()
        except Exception as exc:
            print(f"[inky] writing book: kept on this device for now: {exc}")
            st.session_state["_book_db_ok"] = False
            local = _local_rows()
            local.append({**row, "body": row["body"][:6000]})
            st.session_state["book_local"] = local[-MAX_LOCAL:]
            where = "device"
        _invalidate()
        return {"saved": True, "piece_id": piece_id, "attempt_no": attempt_no, "title": clean_title,
                "prev_total": prev_total, "best_prev": best_prev, "where": where}
    except Exception as exc:
        print(f"[inky] writing book: could not save: {exc}")
        return {"saved": False}


def delete_piece(db, student_id, piece_id):
    if db is not None and student_id:
        try:
            db.table(TABLE).delete().eq("student_id", student_id).eq("piece_id", piece_id).execute()
        except Exception as exc:
            print(f"[inky] writing book: could not delete: {exc}")
    st.session_state["book_local"] = [r for r in _local_rows() if r.get("piece_id") != piece_id]
    _invalidate()


# ------------------------------------------------------------------
# Opening the Marking Arena from the Book (or from the Writing Dojo)
# ------------------------------------------------------------------
def send_to_arena(title, text, genre, subgenre=""):
    """Button callback: open the Marking Arena with this prompt and these words ready."""
    ss = st.session_state
    ss["arena_prompt"] = _clip(title, 120)
    ss["arena_text"] = str(text or "")
    ss["arena_genre"] = genre if genre in ("Fiction", "Non-Fiction") else "Fiction"
    ss["arena_subgenre"] = "" if str(subgenre) in RUBRIC_NAMES else str(subgenre or "")
    ss["nav_choice"] = NAV_ARENA
    ss.pop("last_marking", None)


def render_book_note(res):
    """In the Marking Arena, right after the feedback: where the piece was kept. No marks are shown here."""
    book = (res or {}).get("book") or {}
    if not book:
        return
    st.markdown(BOOK_CSS, unsafe_allow_html=True)
    if book.get("saved"):
        draft = f"draft {book['attempt_no']}" if book.get("attempt_no", 1) > 1 else "your first draft"
        more = " Open the Writing Book in Progress & Badges any time to read it again or improve it." if book.get("where") == "book" \
            else " It is kept for this visit. It will be in your Writing Book once your teacher finishes setting it up."
        st.markdown(f'<div class="wb-note">📖 Saved to your Writing Book as <b>“{html.escape(book["title"])}”</b> ({draft}).{more}</div>',
                    unsafe_allow_html=True)
    elif book.get("reason") == "full":
        st.info(f"“{book.get('title', 'This piece')}” already has {MAX_DRAFTS} drafts in your Writing Book. Remove an old piece to make room.")


def growth_line(res, max_total=25):
    """Text for the 'Show my score' box: how this draft compares with the last one. '' if there is nothing to compare."""
    book = (res or {}).get("book") or {}
    if not book.get("saved") or book.get("prev_total") is None:
        return ""
    prev, now = int(book["prev_total"]), int(res.get("total") or 0)
    diff = now - prev
    mood = "🌟 Well done, that is a step up!" if diff > 0 else ("Same again. Try one of your next steps." if diff == 0
                                                                else "A different draft can score differently. Keep going!")
    return (f"📈 Draft {book['attempt_no'] - 1}: **{prev}/{max_total}** → draft {book['attempt_no']}: **{now}/{max_total}** "
            f"({diff:+d}). {mood}")


# ------------------------------------------------------------------
# The Book screen (inside Progress & Badges)
# ------------------------------------------------------------------
def _trend(scores):
    return " → ".join(str(s) for s in scores[-6:])


def _delta_html(diff):
    if diff is None:
        return ""
    cls = "wb-up" if diff > 0 else "wb-down" if diff < 0 else "wb-same"
    sign = f"+{diff}" if diff > 0 else str(diff)
    return f' <span class="{cls}">{sign}</span>'


def _open_piece(piece_id):
    st.session_state["wb_open"] = piece_id


def render_writing_book(db, profile, labels=None, icons=None, maxes=None):
    """📖 My Writing Book. labels / icons / maxes are the app's skill names, icons and mark limits."""
    student_id = profile["student_id"]
    labels, icons = labels or {}, icons or {}
    maxes = maxes or {"Wc": 5, "Wv": 3, "Wg": 7, "Ws": 7, "Ww": 3}
    max_total = sum(maxes.values())
    st.markdown(BOOK_CSS, unsafe_allow_html=True)
    st.markdown("### 📖 My Writing Book")
    rows = load_rows(db, student_id)
    pieces = group_pieces(rows)
    if st.session_state.get("_book_db_ok") is False:
        st.caption("Teacher note: the Writing Book is only kept for this visit until writing_book_setup.sql has been run in Supabase.")
    if not pieces:
        st.info("Every piece you get marked in the Marking Arena is kept here. You can read it again, improve it, "
                "or write the same prompt again to see your marks grow.")
        return

    st.caption(f"{len(pieces)} piece{'s' if len(pieces) != 1 else ''} • {len(rows)} draft{'s' if len(rows) != 1 else ''}. "
               "Tip: use the same title in the Marking Arena and your new draft joins the same piece.")
    if st.session_state.get("wb_open") not in {p["piece_id"] for p in pieces}:
        st.session_state["wb_open"] = pieces[0]["piece_id"]

    for p in pieces[:SHOW_PIECES]:
        with st.container(border=True):
            a, b, c = st.columns([4, 2.6, 1.3], vertical_alignment="center")
            lat = p["latest"]
            a.markdown(f"**{html.escape(p['title'])}**  \n{html.escape(lat.get('genre') or '')} "
                       f"{('• ' + html.escape(lat.get('subgenre'))) if lat.get('subgenre') else ''} • "
                       f"{len(p['drafts'])} draft{'s' if len(p['drafts']) != 1 else ''} • {str(lat.get('created_at') or '')[:10]}",
                       unsafe_allow_html=True)
            if p["scores"]:
                b.markdown(f'<span class="wb-trend">{_trend(p["scores"])}</span> / {max_total}', unsafe_allow_html=True)
            c.button("📖 Open", key=f"wb_open_{p['piece_id']}", use_container_width=True, on_click=_open_piece,
                     args=(p["piece_id"],), type="primary" if p["piece_id"] == st.session_state["wb_open"] else "secondary")
    if len(pieces) > SHOW_PIECES:
        st.caption(f"Showing your {SHOW_PIECES} most recent pieces.")

    piece = next(p for p in pieces if p["piece_id"] == st.session_state["wb_open"])
    drafts, pid = piece["drafts"], piece["piece_id"]
    st.markdown("---")
    st.markdown(f"#### 📖 {html.escape(piece['title'])}")
    if len(piece["scores"]) >= 2:
        gain = piece["scores"][-1] - piece["scores"][0]
        st.markdown(f"Draft 1 to draft {len(drafts)}: **{piece['scores'][0]} → {piece['scores'][-1]}** out of {max_total} "
                    f"({gain:+d}). Best so far: **{piece['best']}**.")
        st.line_chart({"Your score": piece["scores"]}, height=170)
    n = st.radio("Which draft?", list(range(1, len(drafts) + 1)), index=len(drafts) - 1, horizontal=True,
                 format_func=lambda i: f"Draft {drafts[i - 1].get('attempt_no', i)}", key=f"wb_draft_{pid}_{len(drafts)}")
    d = drafts[n - 1]
    before = drafts[n - 2] if n > 1 else None
    st.caption(f"{str(d.get('created_at') or '')[:16].replace('T', ' ')} • {d.get('word_count') or ''} words")
    st.text_area("Your writing", value=str(d.get("body") or ""), height=240, disabled=True, key=f"wb_txt_{pid}_{n}")

    fb = _dict(d.get("feedback"))
    if any(fb.get(k) for k in ("strengths", "improvements", "wish")):
        c1, c2, c3 = st.columns(3)
        c1.success(f"**🌟 Two Stars**\n\n{fb.get('strengths', '')}")
        c2.info(f"**💡 Next Steps**\n\n{fb.get('improvements', '')}")
        c3.warning(f"**✨ Wish**\n\n{fb.get('wish', '')}")

    sc, prev = _dict(d.get("scores")), _dict(before.get("scores")) if before else {}
    if sc:
        st.markdown(f"**Marks for this draft: {d.get('total_score', '')}/{max_total}**")
        cols = st.columns(5)
        for col, k in zip(cols, SKILLS):
            diff = (int(sc.get(k, 0)) - int(prev.get(k, 0))) if prev else None
            col.markdown(f'<div class="wb-note" style="text-align:center;border-left-width:2px;">{icons.get(k, "")}<br>'
                         f'<span style="font-size:.8rem;">{html.escape(labels.get(k, k))}</span><br>'
                         f'<b>{sc.get(k, 0)}/{maxes.get(k, "")}</b>{_delta_html(diff)}</div>', unsafe_allow_html=True)

    st.markdown("&nbsp;", unsafe_allow_html=True)
    b1, b2 = st.columns(2)
    sub = d.get("subgenre") or ""
    b1.button("✍️ Improve this draft", key=f"wb_improve_{pid}_{n}", type="primary", use_container_width=True,
              on_click=send_to_arena, args=(piece["title"], d.get("body") or "", d.get("genre") or "Fiction", sub))
    b2.button("🆕 Write it again from scratch", key=f"wb_fresh_{pid}_{n}", use_container_width=True,
              on_click=send_to_arena, args=(piece["title"], "", d.get("genre") or "Fiction", sub))
    st.caption("Both open the Marking Arena with the same title, so your new marks join this piece.")

    with st.expander("🗑️ Remove this piece from my book"):
        sure = st.checkbox(f"Yes, remove “{piece['title']}” and all {len(drafts)} draft{'s' if len(drafts) != 1 else ''}",
                           key=f"wb_sure_{pid}")
        if st.button("Remove it", key=f"wb_del_{pid}", disabled=not sure):
            delete_piece(db, student_id, pid)
            st.session_state.pop("wb_open", None)
            st.rerun()
