"""Shared word sources and helpers for Word Cracker (Wordle-style) and Hangman Heroes.

Word sources (all expandable):
  * game_words         - NEW Supabase table, filled from game_words.csv (point-scoring words)
  * student_vocabulary - EXISTING table: each student's saved Vocabulary Vault words and lists
  * EXTRA_SOURCES      - any other Supabase table you want to play from (see below)
If Supabase can't be reached, the local game_words.csv keeps the games running.
XP always goes through game_common.claim_xp, so the arena's daily cap and activity log apply.
"""
import csv
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from stages import levels_in

import game_common as gc

GAME_WORDS_TABLE = "game_words"
SAVED_TABLE = "student_vocabulary"
LOCAL_CSV = Path(__file__).with_name("game_words.csv")
SAVED_SOURCE = "My saved words"
BANK_SOURCE = "Game words"
ADDED_LIST = "Game Arena words"   # list_name used when a student saves a word from a game

# Add more existing tables here and they appear in the "Word list" picker automatically
# (sources that come back empty are hidden). Example:
# EXTRA_SOURCES = {"Story Dice words": {"table": "story_dice_words", "word_col": "word",
#                                       "category_col": "genre", "hint_col": None}}
EXTRA_SOURCES = {}

LEVEL_POINTS = {1: 10, 2: 20, 3: 30}
XP_BY_LEVEL = {1: 5, 2: 8, 3: 12}   # modest, because the arena has a daily XP cap


# ---------------------------------------------------------------- building entries
def _entry(word, hint="", category="General", level=1, points=None, band="both", **extra):
    word = " ".join(str(word or "").strip().split())
    if not word:
        return None
    try:
        level = min(max(int(level), 1), 3)
    except (TypeError, ValueError):
        level = 1
    try:
        points = int(points)
    except (TypeError, ValueError):
        points = LEVEL_POINTS[level]
    band = str(band or "both").strip().lower()
    return {"word": word.upper(), "hint": str(hint or "").strip(),
            "category": str(category or "General").strip() or "General",
            "level": level, "points": points,
            "band": band if band in ("lower", "upper") else "both", **extra}


def _from_bank_row(r):
    return _entry(r.get("word"), r.get("hint"), r.get("category"), r.get("level"),
                  r.get("points"), r.get("band"))


def _local_csv():
    if not LOCAL_CSV.exists():
        return []
    with LOCAL_CSV.open(newline="", encoding="utf-8") as f:
        rows = [_from_bank_row(r) for r in csv.DictReader(f)]
    return [r for r in rows if r]


# ---------------------------------------------------------------- loading
def _load_bank():
    try:
        rows = [_from_bank_row(r) for r in gc.fetch_rows(GAME_WORDS_TABLE)]
        rows = [r for r in rows if r]
        if rows:
            return rows
    except Exception:
        pass
    return _local_csv()


def _load_extra(name):
    spec = EXTRA_SOURCES[name]
    try:
        rows = gc.fetch_rows(spec["table"])
    except Exception:
        return []
    out = []
    for r in rows:
        e = _entry(r.get(spec["word_col"]),
                   r.get(spec["hint_col"]) if spec.get("hint_col") else "",
                   r.get(spec["category_col"]) if spec.get("category_col") else name, 2)
        if e:
            out.append(e)
    return out


def _load_saved(student_id):
    """The student's own saved words (cached for 30 seconds so reruns stay quick)."""
    cache = st.session_state.setdefault("wg_saved_cache", {})
    hit = cache.get(student_id)
    if hit and time.time() - hit[0] < 30:
        return hit[1]
    client = gc.supabase_client()
    rows = []
    if client is not None and student_id:
        try:
            rows = (client.table(SAVED_TABLE).select("*").eq("student_id", student_id)
                    .limit(1000).execute().data or [])
        except Exception:
            rows = []
    out = []
    for r in rows:
        e = _entry(r.get("word_or_phrase"), r.get("meaning_or_note"),
                   r.get("genre_or_category") or "My saved words", 2,
                   list_name=str(r.get("list_name") or "").strip() or "My words",
                   row_id=r.get("id"), times=int(r.get("times_practiced") or 1))
        if e:
            out.append(e)
    cache[student_id] = (time.time(), out)
    return out


def _sources(student_id):
    names = [BANK_SOURCE, SAVED_SOURCE]
    names += [n for n in EXTRA_SOURCES if _load_extra(n)]
    return names


# ---------------------------------------------------------------- picking a word list
def choose_pool(prefix, student_id, age_band, min_len=3, max_len=22, alpha_only=False):
    """Draw the pickers (level band, word list, topic or saved list) and return (pool, source)."""
    band = gc.pick_band(st.container(), "Choose your level", f"{prefix}_band", age_band=age_band)
    c1, c2 = st.columns(2)
    source = c1.selectbox("Word list", _sources(student_id), key=f"{prefix}_source")

    if source == SAVED_SOURCE:
        pool = _load_saved(student_id)
    elif source in EXTRA_SOURCES:
        pool = _load_extra(source)
    else:
        pool = [w for w in _load_bank() if w["band"] in (*levels_in(band), "both")]

    pool = [w for w in pool
            if min_len <= len(w["word"]) <= max_len and (not alpha_only or w["word"].isalpha())]

    if source == SAVED_SOURCE:
        lists = sorted({w["list_name"] for w in pool})
        pick = c2.selectbox("Saved list", ["All my lists"] + lists, key=f"{prefix}_list")
        if pick != "All my lists":
            pool = [w for w in pool if w["list_name"] == pick]
        seen, unique = set(), []          # a word saved in two lists counts once
        for w in pool:
            if w["word"] not in seen:
                seen.add(w["word"])
                unique.append(w)
        pool = unique
        if not pool:
            st.info("No saved words fit this game yet. Save words in the Vocabulary Vault, "
                    "or add them after a round, and they will show up here!")
    else:
        topics = ["All topics"] + sorted({w["category"] for w in pool})
        pick = c2.selectbox("Topic", topics, key=f"{prefix}_topic")
        if pick != "All topics":
            pool = [w for w in pool if w["category"] == pick]
    return pool, source


def pick_word(pool, game):
    """A random word the student hasn't had yet this session (starts over once all are played)."""
    played = st.session_state.setdefault(f"{game}_played", set())
    fresh = [w for w in pool if w["word"] not in played]
    if not fresh:
        played.clear()
        fresh = list(pool)
    if not fresh:
        return None
    choice = random.choice(fresh)
    played.add(choice["word"])
    return choice


# ---------------------------------------------------------------- XP and saving
def xp_for(entry, hint_used):
    xp = XP_BY_LEVEL.get(entry["level"], 5)
    return max(3, xp - 2) if hint_used else xp


def add_session_points(points):
    st.session_state["wg_points"] = st.session_state.get("wg_points", 0) + points


def bump_practice(entry):
    """A saved word that was solved counts as one more practice."""
    if not entry.get("row_id"):
        return
    client = gc.supabase_client()
    if client is None:
        return
    try:
        client.table(SAVED_TABLE).update({
            "times_practiced": entry.get("times", 1) + 1,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }).eq("id", entry["row_id"]).execute()
    except Exception:
        pass


def add_to_saved(student_id, entry):
    """Save a word to the student's own vocabulary (no XP here, so the daily cap is not bypassed)."""
    client = gc.supabase_client()
    if client is None or not student_id:
        return False
    term = entry["word"].lower()
    try:
        existing = (client.table(SAVED_TABLE).select("id").eq("student_id", student_id)
                    .eq("word_or_phrase", term).limit(1).execute().data)
        if existing:
            return True
        row = {"student_id": student_id, "word_or_phrase": term,
               "genre_or_category": entry["category"], "meaning_or_note": entry["hint"],
               "mastery_status": "Reviewed", "times_practiced": 1,
               "updated_at": datetime.now(timezone.utc).isoformat()}
        try:
            client.table(SAVED_TABLE).insert({**row, "list_name": ADDED_LIST}).execute()
        except Exception:
            client.table(SAVED_TABLE).insert(row).execute()   # table without a list_name column
        st.session_state.get("wg_saved_cache", {}).pop(student_id, None)
        return True
    except Exception:
        return False
