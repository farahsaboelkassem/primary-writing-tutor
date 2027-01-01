"""Keeps every piece of writing a child submits, so progress and common weak spots can be tracked.

Saved to the student_writing table (see student_writing_setup.sql):
  * Marking Arena: each marked piece, with its marks, feedback and mistake types.
  * Writing Dojo: each part the child asks Otis to check (not marked, so no scores).

Call these only AFTER the safeguarding checks have passed: a worrying piece must never be stored.
Nothing here ever raises, so a database problem cannot interrupt a child's lesson.

The table is closed to the public key. The app needs SUPABASE_SERVICE_KEY in its secrets to save here.
"""
import hashlib

TABLE = "student_writing"
MAX_TEXT = 20000
DEV_STUDENT = "dev-test-student"

# The marker picks one of these for each mistake, so the same mistake is counted together across children.
MISTAKE_TYPES = (
    "spelling", "capital letters", "sentence endings", "commas", "speech punctuation", "apostrophes",
    "verb tense", "subject-verb agreement", "run-on or unfinished sentence", "missing or extra word",
    "word choice", "other",
)
SCORE_COLUMNS = {
    "Wc": "content_score", "Wv": "vocabulary_score", "Wg": "grammar_score", "Ws": "structure_score", "Ww": "spelling_score",
}


def _text(value, limit):
    return " ".join(str(value or "").replace("\x00", "").split())[:limit]


def clean_mistakes(fixes, text):
    """The marker's 'fixes' list, tidied. Only words the child really wrote count; an unknown type becomes 'other'."""
    out, written = [], _text(text, 10 ** 6).lower()
    for fix in fixes if isinstance(fixes, list) else []:
        if not isinstance(fix, dict):
            continue
        wrote = _text(fix.get("wrote"), 300)
        if not wrote or wrote.lower() not in written:
            continue
        kind = _text(fix.get("type"), 60).lower()
        out.append({
            "type": kind if kind in MISTAKE_TYPES else "other",
            "wrote": wrote, "better": _text(fix.get("better"), 300), "why": _text(fix.get("why"), 200),
        })
    return out[:5]


def _save(db, student_id, source, text, row):
    try:
        text = str(text or "").replace("\x00", "").strip()
        if db is None or not student_id or student_id == DEV_STUDENT or not text:
            return False
        db.table(TABLE).upsert({
            "student_id": student_id, "source": source, "part": "", **row,
            "body": text[:MAX_TEXT], "word_count": len(text.split()),
            "content_hash": hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest(),
        }, on_conflict="student_id,source,part,content_hash").execute()
        return True
    except Exception as exc:
        # The type and code only: a database error can quote the row, and the row holds a child's writing.
        print(f"[otis] student writing was not saved (is SUPABASE_SERVICE_KEY set?): {type(exc).__name__} {getattr(exc, 'code', '') or ''}")
        return False


def save_marked(db, student_id, *, title="", genre="", subgenre="", age_band="", text="", result=None):
    """A piece marked in the Marking Arena. Returns True when it was saved."""
    result = result if isinstance(result, dict) else {}
    if result.get("total") is None:
        return False
    scores = result.get("scores") or {}
    return _save(db, student_id, "marking_arena", text, {
        "title": _text(title, 120), "genre": _text(genre, 30), "subgenre": _text(subgenre, 80), "age_band": _text(age_band, 60),
        "total_score": int(result["total"]), **{col: int(scores.get(k, 0)) for k, col in SCORE_COLUMNS.items()},
        "band": _text(result.get("band"), 20),
        "feedback": {k: _text(result.get(k), 1500) for k in ("strengths", "improvements", "wish")},
        "mistakes": clean_mistakes(result.get("fixes"), text),
    })


def save_part(db, student_id, *, title="", part="", genre="", subgenre="", age_band="", text="", feedback=""):
    """One part checked in the Writing Dojo. Returns True when it was saved."""
    if "WELLBEING_CONCERN" in str(feedback):
        return False
    return _save(db, student_id, "writing_dojo", text, {
        "title": _text(title, 120), "part": _text(part, 80), "genre": _text(genre, 30), "subgenre": _text(subgenre, 80),
        "age_band": _text(age_band, 60), "feedback": {"summary": _text(feedback, 3000)},
    })
