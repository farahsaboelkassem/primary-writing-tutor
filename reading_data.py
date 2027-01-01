"""Loads the Reading section's texts and questions.

Source, in order:
  1. Supabase tables reading_texts and reading_questions (see reading_setup.sql)
  2. reading_texts.csv and reading_questions.csv next to this file (used if the tables are empty or unreachable)

load_reading() returns a dictionary:
  practice   {(skill_id, band): [text set, ...]}      one set per practice text
  exams      {band: [text set, ...]}                  texts with use = "exam"
  problems   [str, ...]                               rows that were skipped, and why

A "text set" is {id, title, genre, subgenre, text, band, skill, qs: [question, ...]}.
A question is {id, skill, kind, q, ans, marks, level, opts, acc}:
  mcq    opts = choices            ans = the right choice (text)
  multi  opts = choices            ans = list of right choices
  short  opts = []                 ans = model answer (text)   acc = keywords that make it "look right"
  order  opts = items              ans = list of positions (1, 2, 3 ...), one per item
  match  opts = [left, right]      ans = list of right-hand choices, one per left-hand item
"""
import csv
import json
import re
from pathlib import Path

import streamlit as st

from reading_content import SKILL_BY_ID

HERE = Path(__file__).parent
TEXTS_TABLE, QUESTIONS_TABLE = "reading_texts", "reading_questions"
KINDS = ("mcq", "multi", "short", "order", "match")
GENRES = ("fiction", "non-fiction", "playscript")
BANDS = ("lower", "upper")
GENRE_LABEL = {"fiction": "Fiction", "non-fiction": "Non-fiction", "playscript": "Playscript"}


def _json(value, default):
    """Columns may hold real JSON (jsonb) or JSON written as text (CSV import into a text column)."""
    if isinstance(value, (list, dict)):
        return value
    if value is None:
        return default
    text = str(value).strip()
    if not text:
        return default
    try:
        return json.loads(text)
    except Exception:
        return default


def _answer_text(raw, opts=None):
    """A text answer from either column type. A jsonb column hands back plain text (B), a text column holds
    JSON text ("B"). Both must work, so the options are used to pick the right reading."""
    if raw is None or isinstance(raw, (list, dict)):
        return None
    candidates = [str(raw).strip()]
    try:
        decoded = json.loads(str(raw)) if isinstance(raw, str) else raw
    except Exception:
        decoded = None
    if decoded is not None and not isinstance(decoded, (list, dict)):
        candidates.insert(0 if isinstance(decoded, str) else 1, str(decoded).strip())
        if isinstance(decoded, bool):
            candidates.append(json.dumps(decoded))
    if opts is None:
        return candidates[0] or None
    return next((c for c in candidates if c in opts), None)


def _fetch_all(client, table):
    rows, start = [], 0
    while True:
        batch = client.table(table).select("*").eq("active", True).range(start, start + 999).execute().data or []
        rows += batch
        if len(batch) < 1000:
            return rows
        start += 1000


def _from_database():
    from auth_progress import get_supabase_client  # imported here so the module also loads outside the app

    client = get_supabase_client()
    return _fetch_all(client, TEXTS_TABLE), _fetch_all(client, QUESTIONS_TABLE)


def _from_csv():
    out = []
    for name in ("reading_texts.csv", "reading_questions.csv"):
        with open(HERE / name, newline="", encoding="utf-8-sig") as f:
            out.append(list(csv.DictReader(f)))
    return out[0], out[1]


def _int(value, default):
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return default


def _build_question(row):
    """One row -> a question dictionary, or (None, reason)."""
    kind = str(row.get("question_type") or "").strip().lower()
    skill = str(row.get("skill_id") or "").strip()
    text = str(row.get("question") or "").strip()
    if kind not in KINDS:
        return None, f"unknown question_type '{kind}'"
    if skill not in SKILL_BY_ID:
        return None, f"unknown skill_id '{skill}'"
    if not text:
        return None, "empty question"
    opts, ans = _json(row.get("options"), []), _json(row.get("answer"), None)
    opts = opts if isinstance(opts, list) else []
    acc = _json(row.get("accept_keywords"), [])
    acc = [str(a) for a in (acc if isinstance(acc, list) else []) if str(a).strip()]
    if kind == "mcq":
        opts = [str(o) for o in opts]
        ans = _answer_text(row.get("answer"), opts)
        if ans is None or len(opts) < 2:
            return None, "mcq needs 2+ options and an answer that is one of them"
    elif kind == "multi":
        opts = [str(o) for o in opts]
        if not isinstance(ans, list) or not ans or not set(map(str, ans)) <= set(opts):
            return None, "multi answer must be a list of the options"
        ans = [str(a) for a in ans]
    elif kind == "order":
        opts = [str(o) for o in opts]
        if not isinstance(ans, list) or len(ans) != len(opts) or sorted(map(int, ans)) != list(range(1, len(opts) + 1)):
            return None, "order answer must give each item a position 1..n"
        ans = [int(a) for a in ans]
    elif kind == "match":
        if not (isinstance(opts, list) and len(opts) == 2 and all(isinstance(x, list) for x in opts)):
            return None, "match options must be [left list, right list]"
        left, right = [list(map(str, x)) for x in opts]
        if not isinstance(ans, list) or len(ans) != len(left) or not set(map(str, ans)) <= set(right):
            return None, "match answer must pick a right-hand item for each left-hand item"
        opts, ans = [left, right], [str(a) for a in ans]
    else:  # short
        opts, ans = [], (_answer_text(row.get("answer")) or "")
        if not ans:
            return None, "short needs a model answer"
    return {
        "id": str(row.get("question_id") or "").strip(), "skill": skill, "kind": kind, "q": text, "ans": ans,
        "marks": max(1, _int(row.get("marks"), 1)), "level": min(3, max(1, _int(row.get("level"), 1))),
        "opts": opts, "acc": acc, "_pos": _int(row.get("position"), 0),
    }, ""


def _sort_key(text_id):
    m = re.search(r"(\d+)$", text_id)
    return (re.sub(r"\d+$", "", text_id), int(m.group(1)) if m else 0)


@st.cache_data(ttl=300, show_spinner=False)
def load_reading():
    source = "database"
    try:
        texts, questions = _from_database()
        if not texts or not questions:
            raise RuntimeError("the reading tables are empty")
    except Exception as exc:
        print(f"[otis] reading: using the CSV files ({exc})")
        source = "csv"
        try:
            texts, questions = _from_csv()
        except Exception as exc2:
            print(f"[otis] reading: no reading content found ({exc2})")
            return {"practice": {}, "exams": {b: [] for b in BANDS}, "problems": ["No reading content was found."],
                    "source": "none"}

    problems, sets = [], {}
    for r in texts:
        tid = str(r.get("text_id") or "").strip()
        band, genre = str(r.get("band") or "").strip().lower(), str(r.get("genre") or "").strip().lower()
        body, use = str(r.get("body") or "").strip(), str(r.get("use") or "").strip().lower()
        if not tid or band not in BANDS or genre not in GENRES or not body or use not in ("practice", "exam"):
            problems.append(f"Text {tid or '?'}: needs text_id, use, band, genre and body (genre: {', '.join(GENRES)}).")
            continue
        sets[tid] = {
            "id": tid, "title": str(r.get("title") or "Reading").strip(), "genre": genre, "band": band, "use": use,
            "subgenre": " ".join(str(r.get("subgenre") or "").split()) or GENRE_LABEL[genre],
            "text": body, "skill": str(r.get("skill_id") or "").strip(), "qs": [],
        }
    for r in questions:
        tid = str(r.get("text_id") or "").strip()
        if tid not in sets:
            problems.append(f"Question {r.get('question_id', '?')}: its text '{tid}' was not found.")
            continue
        q, why = _build_question(r)
        if q is None:
            problems.append(f"Question {r.get('question_id', '?')}: {why}.")
        else:
            sets[tid]["qs"].append(q)

    practice, exams = {}, {b: [] for b in BANDS}
    for tid in sorted(sets, key=_sort_key):
        s = sets[tid]
        s["qs"].sort(key=lambda q: q["_pos"])
        if not s["qs"]:
            problems.append(f"Text {tid}: no usable questions, so it was left out.")
            continue
        if s["use"] == "exam":
            exams[s["band"]].append(s)
        elif s["skill"] in SKILL_BY_ID:
            practice.setdefault((s["skill"], s["band"]), []).append(s)
        else:
            problems.append(f"Text {tid}: practice texts need a valid skill_id.")
    # Texts are marked lower or upper. Grades 3-4 ("middle") can use both, easier ones first.
    exams["middle"] = exams["lower"] + exams["upper"]
    for skill in {k[0] for k in practice}:
        practice[(skill, "middle")] = practice.get((skill, "lower"), []) + practice.get((skill, "upper"), [])
    return {"practice": practice, "exams": exams, "problems": problems, "source": source}
