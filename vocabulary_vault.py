"""The Vocabulary Vault for The Writing Adventure.

Four areas, all driven by buttons:

  💎 Words         Vault word lists by genre, "All-round" words and word upgrades
  ✨ Key Phrases   Vault phrase lists by genre
  📒 My Lists      the student's own named lists (Adventure, Non-chronological report, anything they
                   like). Words and phrases from every part of the app can be added to any list.
  🎯 Quizzes       a built-in Vault quiz, a quiz on ONE of your lists or on ALL of them, and an AI quiz

Where the lists come from
-------------------------
The Supabase table vault_items (see vault_setup.sql). If that table is empty or cannot be
reached, the app uses the starter lists in vault_starter.py, so the Vault always works.

Where a student's own list is kept
----------------------------------
The student_vocabulary table: one row per word or phrase PER LIST (column list_name), linked to the
student's account. The student_word_lists table holds the list names, so an empty list is kept too.
Run vault_lists_setup.sql once to add them. Until then everything still works for the visit and
saves into the single older list.

Other parts of the app can add to a student's list with vault_add(), or show add buttons with
render_guide_extras() (Writing Dojo). render_arena_suggestions() is no longer shown: see vocab_coach.py.
"""
import hashlib
import html
import random
import re
from datetime import datetime, timezone

import streamlit as st

from stages import LEVEL_LABELS, content_level, levels_in

import lesson_hub
import xp_rules
from vault_starter import starter_items

QUIZ_SIZE = 6
CACHE_SECONDS = 300
SECTIONS = [("words", "💎 Words"), ("phrases", "✨ Key Phrases"), ("lists", "📒 My Lists"), ("quiz", "🎯 Quizzes")]
DEFAULT_LIST = "My words"   # every student has this list; it cannot be renamed or deleted
MAX_LISTS = 30
MAX_NAME = 40
AI_FOCUSES = ["Mixed Vocabulary", "Shades of Meaning", "Powerful Verbs",
              "Powerful Adjectives", "Adverbs", "Common Collective Nouns"]
MASTERY_RANK = {"Learning": 0, "Reviewed": 1, "Mastered": 2}
QUIZ_CFG = {"prefix": "vq"}  # session-key prefix used by the shared question screen

VAULT_CSS = """
<style>
.vv-hero { display:flex; align-items:center; gap:1rem; padding:1rem 1.3rem; border-radius:22px; margin:0 0 1rem;
  background:linear-gradient(135deg,#0a5d6b 0%,#22b99c 68%,#f6c453 135%); color:#fff; box-shadow:0 10px 26px rgba(4,37,47,.35); }
.vv-hero-icon { font-size:2.6rem; line-height:1; }
.vv-hero-title { font-family:'Fredoka',sans-serif; font-weight:700; font-size:1.75rem; line-height:1.1; }
.vv-hero-sub { opacity:.93; font-size:.98rem; margin-top:.15rem; }
.vv-card { background:#fffdf7; color:#2b2a4a; border:2px solid #f1dfae; border-left:8px solid #f6c453;
  border-radius:16px; padding:.65rem 1rem; margin-bottom:.4rem; box-shadow:0 3px 10px rgba(0,0,0,.08); }
.vv-card.phrase { border-color:#bfe9df; border-left-color:#22b99c; }
.vv-term { font-family:'Fredoka',sans-serif; font-size:1.2rem; font-weight:700; color:#0a5d6b; }
.vv-meaning { font-size:.98rem; }
.vv-example { font-style:italic; color:#5b5a73; font-size:.93rem; margin-top:.15rem; }
.vv-chip { display:inline-block; font-size:.7rem; font-weight:700; padding:.1rem .55rem; margin-left:.45rem;
  border-radius:999px; background:#e2f7f3; color:#086256; vertical-align:middle; }
.vv-chip.gold { background:#fff0c2; color:#8a5a00; }
.vv-group { color:#e9fff9; font-weight:800; margin:.6rem 0 .2rem; letter-spacing:.02em; }
</style>
"""

HERO_HTML = (
    '<div class="vv-hero"><div class="vv-hero-icon">🏛️</div><div>'
    '<div class="vv-hero-title">The Vocabulary Vault</div>'
    '<div class="vv-hero-sub">Collect powerful words and key phrases, sort them into your own lists, then test yourself.</div>'
    '</div></div>'
)


# ------------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------------
def _client():
    from auth_progress import get_supabase_client  # imported here so tests can replace _client
    return get_supabase_client()


def _student_id():
    return (st.session_state.get("student_profile") or {}).get("student_id")


def _level_for(age_band):
    return content_level(age_band)


def _band(c):
    getter = c.get("age_band")
    return getter() if callable(getter) else ""


def _for_level(items, level):
    return [i for i in items if i["level"] in ("both", *levels_in(level))]


def genre_label(genre):
    return "🌍 All-round" if genre == "General" else genre


def pick_buttons(key_prefix, options, state_key, columns=4, default=None):
    """Rows of buttons. The chosen one is highlighted and kept in session_state[state_key].
    options is a list of (value, label)."""
    if not options:
        return st.session_state.get(state_key, default)
    st.session_state.setdefault(state_key, default if default is not None else options[0][0])
    current = st.session_state[state_key]
    cols = st.columns(min(columns, len(options)))
    for i, (value, label) in enumerate(options):
        with cols[i % len(cols)]:
            if st.button(label, key=f"{key_prefix}_{value}", use_container_width=True,
                         type="primary" if value == current else "secondary"):
                st.session_state[state_key] = value
                st.rerun()
    return st.session_state[state_key]


# ------------------------------------------------------------------
# The Vault lists
# ------------------------------------------------------------------
@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def _fetch_vault_rows():
    res = _client().table("vault_items").select("*").eq("active", True).execute()
    return res.data or []


def _row_to_item(row):
    try:
        item_type = str(row.get("item_type") or "").strip()
        text = str(row.get("term") or "").strip()
        meaning = str(row.get("meaning") or "").strip()
        if item_type not in ("word", "phrase") or not text or not meaning:
            return None
        level = row.get("level") if row.get("level") in ("lower", "upper", "both") else "both"
        return {"code": str(row.get("item_code") or f"db:{text}").strip(), "type": item_type,
                "genre": str(row.get("genre") or "General").strip() or "General", "level": level,
                "text": text, "meaning": meaning, "example": str(row.get("example_sentence") or "").strip()}
    except Exception:
        return None


def load_items():
    """All Vault items: from Supabase if it has any, otherwise the built-in starter lists."""
    try:
        items = [i for i in (_row_to_item(r) for r in _fetch_vault_rows()) if i]
        if items:
            return items
    except Exception as exc:
        print(f"[otis] vault lists unavailable, using the starter lists: {exc}")
    return starter_items()


def genre_groups(items):
    """Genres that have items, grouped like the Writing Dojo: all-round, Fiction, Non-Fiction, more."""
    import writing_tutor as wt
    fiction = [g for cat in wt.FICTION_STYLES.values() for g in cat]
    nonfiction = [g for cat in wt.NON_FICTION_SUBGENRES.values() for g in cat]
    present = {i["genre"] for i in items}
    groups = []
    if "General" in present:
        groups.append(("🌍 Any genre", ["General"]))
    for label, names in (("📖 Fiction", fiction), ("📰 Non-Fiction", nonfiction)):
        found = [g for g in names if g in present]
        if found:
            groups.append((label, found))
    others = sorted(present - set(fiction) - set(nonfiction) - {"General"})
    if others:
        groups.append(("🗂️ More", others))
    return groups


# ------------------------------------------------------------------
# A student's own lists
# ------------------------------------------------------------------
def _clean_name(name):
    return " ".join(str(name or "").split())[:MAX_NAME].strip()


def _safe(text):
    """A short, key-safe code for any text (list names and words can contain anything)."""
    return hashlib.md5(str(text).lower().encode("utf-8")).hexdigest()[:10]


def _mine_code(list_name, text):
    return f"mine:{str(list_name).lower()}:{str(text).lower()}"


def _mine_item(row):
    list_name = _clean_name(row.get("list_name")) or DEFAULT_LIST
    text = str(row.get("word_or_phrase") or "").strip()
    return {"code": _mine_code(list_name, text), "type": row.get("item_type") or "word",
            "genre": row.get("genre_or_category") or "General", "level": "both", "list": list_name,
            "text": text, "meaning": str(row.get("meaning_or_note") or "").strip(),
            "example": str(row.get("example_sentence") or "").strip(),
            "status": row.get("mastery_status") or "Learning",
            "seen": int(row.get("times_practiced") or 0), "correct": int(row.get("times_correct") or 0), "saved": True}


def load_mine(force=False):
    """Every word and phrase the signed-in student has saved, in all their lists (kept in the session once loaded)."""
    if st.session_state.get("vv_mine_loaded") and not force:
        return st.session_state["vv_mine"]
    mine = []
    sid = _student_id()
    if sid:
        try:
            res = (_client().table("student_vocabulary").select("*").eq("student_id", sid)
                   .order("updated_at", desc=True).execute())
            mine = [m for m in (_mine_item(r) for r in (res.data or [])) if m["text"]]
        except Exception as exc:
            print(f"[otis] could not load the student's list: {exc}")
    have = {m["text"].lower() for m in mine}
    for old in st.session_state.get("local_vocab", []) or []:  # words saved before the Vault existed
        word = str(old.get("word") or "").strip()
        if word and word.lower() not in have:
            mine.append({"code": _mine_code(DEFAULT_LIST, word), "type": "word", "genre": "General", "level": "both",
                         "list": DEFAULT_LIST, "text": word, "meaning": str(old.get("meaning") or ""),
                         "example": str(old.get("example") or ""), "status": "Learning", "seen": 0, "correct": 0,
                         "saved": False})
            have.add(word.lower())
    st.session_state["vv_mine"], st.session_state["vv_mine_loaded"] = mine, True
    return mine


def _db_list_names():
    sid = _student_id()
    if not sid:
        return []
    try:
        res = (_client().table("student_word_lists").select("name,created_at").eq("student_id", sid)
               .order("created_at").execute())
        return [r["name"] for r in (res.data or []) if r.get("name")]
    except Exception as exc:
        print(f"[otis] could not read the student's list names (has vault_lists_setup.sql been run?): {exc}")
        return []


def list_names():
    """The student's list names: My words first, then the others in the order they were made."""
    if not st.session_state.get("vv_lists_loaded"):
        st.session_state["vv_list_names"] = _db_list_names()
        st.session_state["vv_lists_loaded"] = True
    out, seen = [], set()
    for n in [DEFAULT_LIST] + st.session_state["vv_list_names"] + [m["list"] for m in load_mine()]:
        if n and n.lower() not in seen:
            seen.add(n.lower())
            out.append(n)
    return out


def create_list(name):
    """Make a list. Returns (name, status): status is "created", "exists", or a message when it failed (name is None)."""
    clean = _clean_name(name)
    if not clean:
        return None, "Give your list a name first."
    names = list_names()
    existing = next((n for n in names if n.lower() == clean.lower()), None)
    if existing:
        return existing, "exists"
    if len(names) >= MAX_LISTS:
        return None, f"You can have up to {MAX_LISTS} lists. Delete one you don't need first."
    st.session_state["vv_list_names"].append(clean)
    sid = _student_id()
    if sid:
        try:
            _client().table("student_word_lists").insert({"student_id": sid, "name": clean}).execute()
        except Exception as exc:
            print(f"[otis] could not save the new list name: {exc}")
    return clean, "created"


def rename_list(old, new):
    """Returns (ok, message)."""
    new = _clean_name(new)
    if old == DEFAULT_LIST:
        return False, f"“{DEFAULT_LIST}” is your starter list, so it keeps its name."
    if not new:
        return False, "Type the new name first."
    if new.lower() != old.lower() and any(n.lower() == new.lower() for n in list_names()):
        return False, "You already have a list with that name."
    sid = _student_id()
    if sid:
        for table, col in (("student_word_lists", "name"), ("student_vocabulary", "list_name")):
            try:
                _client().table(table).update({col: new}).eq("student_id", sid).eq(col, old).execute()
            except Exception as exc:
                print(f"[otis] could not rename the list in {table}: {exc}")
    st.session_state["vv_list_names"] = [new if n.lower() == old.lower() else n for n in st.session_state.get("vv_list_names", [])]
    for m in load_mine():
        if m["list"].lower() == old.lower():
            m["list"] = new
            m["code"] = _mine_code(new, m["text"])
    return True, f"Renamed to “{new}”."


def delete_list(name):
    """Delete a list and the words saved in it. The starter list cannot be deleted."""
    if name == DEFAULT_LIST:
        return False
    sid = _student_id()
    if sid:
        for table, col in (("student_vocabulary", "list_name"), ("student_word_lists", "name")):
            try:
                _client().table(table).delete().eq("student_id", sid).eq(col, name).execute()
            except Exception as exc:
                print(f"[otis] could not delete the list from {table}: {exc}")
    st.session_state["vv_list_names"] = [n for n in st.session_state.get("vv_list_names", []) if n.lower() != name.lower()]
    st.session_state["vv_mine"] = [m for m in load_mine() if m["list"].lower() != name.lower()]
    return True


def _save_rows(rows):
    """Save rows to student_vocabulary. If the list column has not been added yet (see
    vault_lists_setup.sql), or the older columns are all there is, save what the database has so nothing is lost."""
    try:
        _client().table("student_vocabulary").upsert(rows, on_conflict="student_id,list_name,word_or_phrase").execute()
        st.session_state["vv_lists_saved_ok"] = True
        return True
    except Exception as exc:
        st.session_state["vv_lists_saved_ok"] = False
        print(f"[otis] saving with lists failed ({exc}); trying without lists")
    one_per_word = list({r["word_or_phrase"].lower(): r for r in rows}.values())  # old table: one row per word
    try:
        _client().table("student_vocabulary").upsert(
            [{k: v for k, v in r.items() if k != "list_name"} for r in one_per_word],
            on_conflict="student_id,word_or_phrase").execute()
        return True
    except Exception as exc:
        print(f"[otis] saving with the new columns failed ({exc}); trying the older columns")
    try:
        old_cols = ("student_id", "word_or_phrase", "genre_or_category", "meaning_or_note",
                    "mastery_status", "times_practiced", "updated_at")
        _client().table("student_vocabulary").upsert([{k: r[k] for k in old_cols if k in r} for r in one_per_word],
                                                     on_conflict="student_id,word_or_phrase").execute()
        return True
    except Exception as exc:
        print(f"[otis] could not save to the student's list: {exc}")
        return False


def _row_for(sid, item):
    return {"student_id": sid, "list_name": item.get("list") or DEFAULT_LIST, "word_or_phrase": item["text"],
            "item_type": item["type"], "genre_or_category": item["genre"], "meaning_or_note": item["meaning"],
            "example_sentence": item.get("example", ""), "mastery_status": item.get("status", "Learning"),
            "times_practiced": max(1, int(item.get("seen") or 0)), "times_correct": int(item.get("correct") or 0),
            "updated_at": datetime.now(timezone.utc).isoformat()}


def vault_add(item_type, text, meaning="", genre="General", example="", list_name=None):
    """Add a word or phrase to one of the student's lists (My words if none is named; the list is made if it is new).
    Returns "added", "exists" (already in that list), "empty" or "full" (too many lists)."""
    term = str(text or "").strip()
    if not term:
        return "empty"
    target, _status = create_list(list_name or DEFAULT_LIST)
    if target is None:
        return "full"
    mine = load_mine()
    if any(m["text"].lower() == term.lower() and m["list"].lower() == target.lower() for m in mine):
        return "exists"
    item = {"code": _mine_code(target, term), "type": item_type, "genre": genre or "General", "level": "both",
            "list": target, "text": term, "meaning": str(meaning or "").strip(), "example": str(example or "").strip(),
            "status": "Learning", "seen": 1, "correct": 0, "saved": False}
    sid = _student_id()
    if sid:
        item["saved"] = _save_rows([_row_for(sid, item)])
    mine.insert(0, item)
    return "added"


def vault_remove(text, list_name=None):
    """Take a word out of one list (or out of every list when no list is named)."""
    low = str(text).lower()
    mine = load_mine()
    st.session_state["vv_mine"] = [m for m in mine if not (
        m["text"].lower() == low and (list_name is None or m["list"].lower() == str(list_name).lower()))]
    sid = _student_id()
    if sid:
        try:
            query = _client().table("student_vocabulary").delete().eq("student_id", sid).eq("word_or_phrase", text)
            if list_name:
                query = query.eq("list_name", list_name)
            query.execute()
        except Exception as exc:
            print(f"[otis] could not remove from the student's list: {exc}")
            if list_name and st.session_state.get("vv_lists_saved_ok") is False:  # the old one-list table
                try:
                    _client().table("student_vocabulary").delete().eq("student_id", sid).eq("word_or_phrase", text).execute()
                except Exception as exc2:
                    print(f"[otis] could not remove (older table): {exc2}")


def _add_to_lists(award_xp, item_type, text, meaning, genre, example, picked, new_name=""):
    """Add one word to several lists, making a new one if a name is typed. Returns (ok, message)."""
    targets = list(picked or [])
    if _clean_name(new_name):
        made, status = create_list(new_name)
        if made is None:
            return False, status
        targets.append(made)
    targets = list(dict.fromkeys(targets))
    if not targets:
        return False, "Pick a list, or type a name to start a new one."
    is_new_word = not any(m["text"].lower() == str(text).strip().lower() for m in load_mine())
    added = [t for t in targets if vault_add(item_type, text, meaning, genre, example, list_name=t) == "added"]
    if not added:
        return False, "It is already in that list."
    st.session_state["vv_last_list"] = added[-1]
    # XP once per new word per day, so copying it between lists or removing and re-adding it can't farm XP
    if is_new_word and award_xp and xp_rules.once_today(f"vault_add:{str(text).strip().lower()}"):
        award_xp(5)
    saved = all(m.get("saved") for m in load_mine()[:len(added)])
    where = ", ".join(f"“{a}”" for a in added)
    return True, f"Added to {where}!" if saved else f"Added to {where} for now. It will save once you are connected."


def add_button(award_xp, item_type, text, meaning, genre, example="", key="", label=None):
    """A '➕ Add to list' button. It opens a small box: tick one or more of your lists, or name a new one."""
    term = str(text).strip()
    lists_in = [m["list"] for m in load_mine() if m["text"].lower() == term.lower()]
    free = [n for n in list_names() if n not in lists_in]
    last = st.session_state.get("vv_last_list")
    default = [last] if last in free else free[:1]
    if label is None:
        label = "➕ Add to list" if not lists_in else f"✅ In {len(lists_in)} list" + ("s" if len(lists_in) > 1 else "")
    hint = genre_label(genre) if genre and genre not in ("General", "My own") else "e.g. Adventure"
    safe = _safe(f"{key}|{term}")
    with st.popover(label, use_container_width=True):
        if lists_in:
            st.caption("Already in: " + ", ".join(lists_in))
        with st.form(f"vvaddf_{safe}", clear_on_submit=True):
            picked = st.multiselect("Choose your list(s)", free, default=default, key=f"vvsel_{safe}_{_safe(last)}")
            new_name = st.text_input("Or start a new list", max_chars=MAX_NAME, placeholder=hint, key=f"vvnew_{safe}")
            go = st.form_submit_button("➕ Add", use_container_width=True)
        if go:
            ok, message = _add_to_lists(award_xp, item_type, text, meaning, genre, example, picked, new_name)
            st.toast(message, icon="✅" if ok else "⚠️")
            if ok:
                st.rerun()


SUGGEST_CSS = """
<style>
[class*="st-key-vvhead_"] { padding:.15rem .8rem; margin-bottom:.2rem; background:rgba(255,255,255,.14); border-radius:12px; }
[class*="st-key-vvrow_"] { background:#fffdf7; border:2px solid #f1dfae; border-left:8px solid #f6c453; border-radius:14px;
  padding:.35rem .8rem; margin-bottom:.35rem; box-shadow:0 3px 10px rgba(0,0,0,.08); }
.vv-th { font-family:'Fredoka',sans-serif; font-weight:700; font-size:.82rem; letter-spacing:.06em; text-transform:uppercase; color:#fff; }
.vv-td { color:#2b2a4a; font-size:.98rem; line-height:1.35; padding:.2rem 0; }
.vv-td.term { font-family:'Fredoka',sans-serif; font-size:1.12rem; font-weight:700; color:#0a5d6b; }
.vv-td.eg { font-style:italic; color:#5b5a73; }
.vv-kind { display:inline-block; font-size:.68rem; font-weight:700; padding:.05rem .5rem; margin-left:.4rem; border-radius:999px;
  background:#e2f7f3; color:#086256; vertical-align:middle; }
.vv-kind.word { background:#fff0c2; color:#8a5a00; }
</style>
"""


def render_suggestion_table(rows, key_prefix, award_xp=None, title=None):
    """Words and phrases in a clear table: Word or phrase | What it means | Example | Add button.

    rows: list of dicts with type ('word' or 'phrase'), text, meaning, example, genre.
    """
    rows = [r for r in rows if str(r.get("text", "")).strip()]
    if not rows:
        return
    st.markdown(SUGGEST_CSS, unsafe_allow_html=True)
    if title:
        st.markdown(title)
    widths = [1.7, 2.6, 2.3, 1.7]
    safe = re.sub(r"[^A-Za-z0-9_]", "_", str(key_prefix))
    with st.container(key=f"vvhead_{safe}"):
        cols = st.columns(widths)
        for col, label in zip(cols, ("Word or phrase", "What it means", "Example", "")):
            col.markdown(f'<div class="vv-th">{label}</div>', unsafe_allow_html=True)
    for i, r in enumerate(rows):
        kind = "phrase" if r.get("type") == "phrase" else "word"
        with st.container(key=f"vvrow_{safe}_{i}"):
            c1, c2, c3, c4 = st.columns(widths, vertical_alignment="center")
            c1.markdown(
                f'<div class="vv-td term">{html.escape(str(r["text"]))}<span class="vv-kind {kind}">{kind}</span></div>',
                unsafe_allow_html=True)
            c2.markdown(f'<div class="vv-td">{html.escape(str(r.get("meaning") or ""))}</div>', unsafe_allow_html=True)
            example = str(r.get("example") or "").strip()
            c3.markdown(
                f'<div class="vv-td eg">{html.escape(example) if example else "&mdash;"}</div>', unsafe_allow_html=True)
            with c4:
                add_button(award_xp, kind, r["text"], r.get("meaning", ""), r.get("genre", "General"),
                           example, key=f"vv_{safe}_{i}_{kind}")


# ------------------------------------------------------------------
# Cards and list screens
# ------------------------------------------------------------------
def _card_html(item, status=False):
    kind = "phrase" if item["type"] == "phrase" else "word"
    chips = ""
    if item["level"] == "lower":
        chips += '<span class="vv-chip">Grades 1-4</span>'
    elif item["level"] == "upper":
        chips += '<span class="vv-chip">Grades 3-6</span>'
    if status and item.get("status"):
        chips += f'<span class="vv-chip gold">{html.escape(item["status"])}</span>'
    example = f'<div class="vv-example">“{html.escape(item["example"])}”</div>' if item.get("example") else ""
    return (f'<div class="vv-card {kind}"><span class="vv-term">{html.escape(item["text"])}</span>{chips}'
            f'<div class="vv-meaning">{html.escape(item["meaning"])}</div>{example}</div>')


def _word_upgrades():
    from writing_tutor import LANGUAGE_EXAMPLES
    st.markdown("#### ✨ Power Up Everyday Words")
    for title, basic, vivid, tip in LANGUAGE_EXAMPLES:
        st.markdown(
            f'<div class="vv-card"><span class="vv-term">{html.escape(title)}</span>'
            f'<div class="vv-meaning"><b>Instead of:</b> {html.escape(basic)} &nbsp;➡️&nbsp; <b>Try:</b> {html.escape(vivid)}</div>'
            f'<div class="vv-example">{html.escape(tip)}</div></div>', unsafe_allow_html=True)


def _go_test(list_name):
    """Button callback: jump to the quiz screen with this list chosen."""
    st.session_state.update({"vv_section_choice": "quiz", "vv_quiz_mode": "mine", "vv_mine_list": list_name,
                             "vv_run": None})


def render_lists_section(c):
    """📒 My Lists: make, rename and delete lists, add your own words, copy words between lists, test a list."""
    names = list_names()
    mine = load_mine()
    counts = {n: sum(1 for m in mine if m["list"] == n) for n in names}
    st.markdown("#### 📒 My Lists")
    st.caption("Sort your words and phrases into lists, like Adventure or Non-chronological report. "
               "Tap ➕ Add to list on any word in the Vault, the Writing Dojo or after marking.")
    if st.session_state.get("vv_lists_saved_ok") is False:
        st.caption("Teacher note: lists are only kept for this visit until vault_lists_setup.sql has been run in Supabase.")

    with st.form("vv_new_list_form", clear_on_submit=True):
        a, b = st.columns([3, 1], vertical_alignment="bottom")
        new_name = a.text_input("Make a new list", max_chars=MAX_NAME, placeholder="e.g. Adventure, Non-chronological report")
        made = b.form_submit_button("➕ Create list", use_container_width=True)
    if made:
        name, status = create_list(new_name)
        if name is None:
            st.warning(status)
        else:
            st.session_state["vv_list_view"] = name
            st.session_state["vv_last_list"] = name
            st.toast(f"“{name}” is ready!" if status == "created" else f"You already have “{name}”.")
            st.rerun()

    if st.session_state.get("vv_list_view") not in names:
        st.session_state["vv_list_view"] = DEFAULT_LIST
    pick_buttons("vv_lists_pick", [(n, f"{n} ({counts[n]})") for n in names], "vv_list_view", columns=3,
                 default=DEFAULT_LIST)
    current = st.session_state["vv_list_view"]
    items = [m for m in mine if m["list"] == current]

    st.markdown("---")
    st.markdown(f"#### 📒 {html.escape(current)}")
    top1, top2 = st.columns([2, 3])
    top1.button(f"🎯 Test me on this list", key="vv_test_this", type="primary", use_container_width=True,
                disabled=not items, on_click=_go_test, args=(current,))
    top2.caption(f"{len(items)} saved. Words you know least come up first in the test." if items
                 else "This list is empty. Add your own below, or tap ➕ Add to list on a word anywhere in the app.")

    with st.form(f"vv_own_{_safe(current)}", clear_on_submit=True):
        kind = st.radio("This is a", ["word", "phrase"], horizontal=True)
        f1, f2, f3 = st.columns([1.3, 2, 2])
        term = f1.text_input("Word or phrase")
        meaning = f2.text_input("What it means")
        example = f3.text_input("Example sentence (optional)")
        if st.form_submit_button(f"➕ Add my own to “{current}”"):
            if not (term.strip() and meaning.strip()):
                st.warning("Type the word or phrase and what it means.")
            else:
                is_new = not any(m["text"].lower() == term.strip().lower() for m in load_mine())
                result = vault_add(kind, term, meaning, "My own", example, list_name=current)
                if result == "added":
                    if is_new and c.get("award_xp") and xp_rules.once_today(f"vault_add:{term.strip().lower()}"):
                        c["award_xp"](5)
                    st.session_state["vv_last_list"] = current
                    st.toast(f"Added “{term.strip()}”!")
                    st.rerun()
                else:
                    st.info("That one is already in this list.")

    if current != DEFAULT_LIST:
        with st.expander("✏️ Rename or delete this list"):
            with st.form(f"vv_rename_{_safe(current)}"):
                renamed = st.text_input("New name", value=current, max_chars=MAX_NAME)
                if st.form_submit_button("Rename"):
                    ok, message = rename_list(current, renamed)
                    if ok:
                        st.session_state["vv_list_view"] = _clean_name(renamed)
                        if st.session_state.get("vv_mine_list") == current:
                            st.session_state["vv_mine_list"] = _clean_name(renamed)
                        st.toast(message)
                        st.rerun()
                    else:
                        st.warning(message)
            sure = st.checkbox(f"Yes, delete “{current}” and the {len(items)} saved in it", key=f"vv_sure_{_safe(current)}")
            if st.button("🗑️ Delete this list", key=f"vv_del_{_safe(current)}", disabled=not sure):
                delete_list(current)
                st.session_state["vv_list_view"] = DEFAULT_LIST
                st.toast("List deleted.")
                st.rerun()

    for kind, title in (("word", "💎 Words"), ("phrase", "✨ Phrases")):
        group = [m for m in items if m["type"] == kind]
        if not group:
            continue
        st.markdown(f'<div class="vv-group">{title}</div>', unsafe_allow_html=True)
        for m in group:
            left, mid, right = st.columns([4, 1.5, 1.2])
            left.markdown(_card_html(m, status=True), unsafe_allow_html=True)
            with mid:
                add_button(c.get("award_xp"), m["type"], m["text"], m["meaning"], m["genre"], m["example"],
                           key=f"vv_copy_{_safe(m['code'])}", label="📂 Copy to list")
            with right:
                if st.button("🗑️ Remove", key=f"vv_rm_{_safe(m['code'])}", use_container_width=True):
                    vault_remove(m["text"], current)
                    st.rerun()


def render_list_section(c, item_type):
    """💎 Words and ✨ Key Phrases: the Vault's own lists by genre. Every entry has an add-to-list button."""
    plural = "words" if item_type == "word" else "phrases"
    level = _level_for(_band(c))
    items = [i for i in load_items() if i["type"] == item_type]
    shown_items = _for_level(items, level)
    groups = genre_groups(shown_items)
    state_key = f"vv_view_{item_type}"

    special = [("__upgrades__", "🎨 Word upgrades")] if item_type == "word" else []
    default = groups[0][1][0] if groups else ("__upgrades__" if item_type == "word" else "")
    pick_buttons(f"vv_{item_type}_special", special, state_key, columns=3, default=default)
    for gi, (group_label, genres) in enumerate(groups):
        st.markdown(f'<div class="vv-group">{html.escape(group_label)}</div>', unsafe_allow_html=True)
        pick_buttons(f"vv_{item_type}_g{gi}", [(g, genre_label(g)) for g in genres], state_key, columns=4, default=default)
    view = st.session_state.get(state_key, default)

    st.markdown("---")
    if view == "__upgrades__":
        _word_upgrades()
        return
    entries = [i for i in shown_items if i["genre"] == view]
    st.markdown(f"#### {genre_label(view)} {plural}")
    st.caption(f"Showing {plural} for {LEVEL_LABELS[level]}. Change your school stage in the sidebar to see the others.")
    if not entries:
        st.info("Nothing here yet. Try another genre.")
    for item in entries:
        left, right = st.columns([4, 1.5])
        left.markdown(_card_html(item), unsafe_allow_html=True)
        with right:
            add_button(c.get("award_xp"), item_type, item["text"], item["meaning"], item["genre"], item["example"],
                       key=f"vv_add_{item_type}_{item['code']}")


# ------------------------------------------------------------------
# Quiz questions built from the lists (no AI needed)
# ------------------------------------------------------------------
def _gapped(item):
    core = item["text"].rstrip(",.:;! ").strip()
    example = item.get("example") or ""
    match = re.search(re.escape(core), example, flags=re.IGNORECASE) if core and example else None
    return None if not match else example[:match.start()] + "___" + example[match.end():]


def _distractors(item, universe, field, k, rng):
    pool = [u for u in universe if u["type"] == item["type"] and u["text"].lower() != item["text"].lower()]
    rng.shuffle(pool)
    pool.sort(key=lambda u: 0 if u["genre"] == item["genre"] else 1)  # same genre first, stable after the shuffle
    out, seen = [], {str(item[field]).lower()}
    for u in pool:
        value = str(u[field])
        if value and value.lower() not in seen:
            out.append(value)
            seen.add(value.lower())
        if len(out) == k:
            break
    return out


def kinds_for(item, allow_typing):
    kinds = ["meaning", "which", "gap", "tf"]
    if allow_typing and item["type"] == "word" and re.fullmatch(r"[A-Za-z’'-]+", item["text"]):
        kinds.append("type")
    return kinds


def make_question(item, kind, universe, rng=random):
    """One question about one item, or None if there is not enough material for that style."""
    noun = "word" if item["type"] == "word" else "phrase"
    text, meaning = item["text"], item["meaning"]
    base = {"code": f"vv:{item['code']}:{kind}", "item_code": item["code"],
            "why": f"**{text}** means {meaning}."}
    if kind == "meaning":
        d = _distractors(item, universe, "meaning", 2, rng)
        return None if len(d) < 2 else {**base, "type": "multiple_choice", "kind": "spot",
                                        "q": f"What does the {noun} **{text}** mean?", "options": [meaning] + d, "correct": meaning}
    if kind == "which":
        d = _distractors(item, universe, "text", 2, rng)
        return None if len(d) < 2 else {**base, "type": "multiple_choice", "kind": "spot",
                                        "q": f"Which {noun} means: *{meaning}*?", "options": [text] + d, "correct": text}
    if kind == "gap":
        gapped, d = _gapped(item), _distractors(item, universe, "text", 2, rng)
        return None if (not gapped or len(d) < 2) else {**base, "type": "multiple_choice", "kind": "use",
                                                        "q": f"Choose the {noun} that best completes the sentence: {gapped}",
                                                        "options": [text] + d, "correct": text}
    if kind == "tf":
        d = _distractors(item, universe, "meaning", 1, rng)
        say_true = rng.random() < 0.5 or not d
        shown = meaning if say_true else d[0]
        return {**base, "type": "true_false", "kind": "spot", "options": ["True", "False"],
                "q": f"True or false: **{text}** means “{shown}”.", "correct": "True" if say_true else "False"}
    if kind == "type":
        return {**base, "type": "fill_blank", "kind": "use", "q": f"Type the word that means: *{meaning}*",
                "options": [], "correct": text, "accepted": [text], "case_sensitive": False}
    return None


def build_quiz(items, universe, n=QUIZ_SIZE, allow_typing=False, rng=random, weakest_first=False):
    """n questions from the items: one per item first, then a different style of question about the same
    items if the list is short. weakest_first puts words the student knows least at the front."""
    pool = list(items)
    rng.shuffle(pool)
    if weakest_first:
        pool.sort(key=lambda m: (MASTERY_RANK.get(m.get("status"), 0), int(m.get("seen") or 0)))
    questions, tried = [], {}
    for _ in range(3):  # a second and third pass only matter for short lists
        for item in pool:
            if len(questions) >= n:
                return questions
            used = tried.setdefault(item["code"], set())
            kinds = [k for k in kinds_for(item, allow_typing) if k not in used]
            rng.shuffle(kinds)
            for kind in kinds:
                used.add(kind)
                q = make_question(item, kind, universe, rng)
                if q:
                    questions.append(q)
                    break
    return questions


def ai_to_questions(raw):
    """Turn the AI quiz's answer into the same question format the other quizzes use."""
    out = []
    for i, q in enumerate(raw or []):
        options = [str(o) for o in q.get("options", []) if str(o).strip()]
        try:
            index = int(q.get("answer_index", 0))
        except (TypeError, ValueError):
            index = 0
        if len(options) >= 2 and 0 <= index < len(options) and str(q.get("question", "")).strip():
            out.append({"code": f"ai:{q.get('word', 'q')}:{i}", "type": "multiple_choice", "kind": "spot",
                        "q": str(q["question"]), "options": options, "correct": options[index],
                        "why": str(q.get("explanation", ""))})
    return out


# ------------------------------------------------------------------
# Quiz screens
# ------------------------------------------------------------------
def _mastery(correct):
    return "Mastered" if correct >= 3 else "Reviewed" if correct >= 1 else "Learning"


def record_practice(run):
    """After a quiz on the student's own lists: update how often each word was practised and got right
    (in every list that holds it)."""
    sid, touched = _student_id(), {}
    for answer in run["answers"]:
        item = run["item_by_code"].get(answer.get("code"))
        if not item or not str(item.get("code", "")).startswith("mine:"):
            continue
        for row in item.get("rows") or [item]:
            row["seen"] = int(row.get("seen") or 0) + 1
            row["correct"] = int(row.get("correct") or 0) + (1 if answer["correct"] else 0)
            row["status"] = _mastery(row["correct"])
            touched[row["code"]] = row
    if sid and touched:
        saved = _save_rows([_row_for(sid, it) for it in touched.values()])
        for it in touched.values():
            it["saved"] = saved


def start_run(questions, label, mode, items_by_code=None, again=None):
    run = lesson_hub.new_run("vault", {"id": "vault"}, questions)
    run.update({"label": label, "mode": mode, "item_by_code": items_by_code or {}, "again": again})
    st.session_state["vv_run"] = run


def quiz_results(c, run):
    score, total = run["score"], len(run["questions"])
    if not run["saved"]:
        run["saved"] = True
        wanted = score * 8
        gained = min(wanted, xp_rules.cap_left("Vocabulary Vault"))   # a daily limit, so quizzes can't be repeated for XP
        badge = "📚 Word Wizard" if total and score / total >= 0.83 else None
        if c.get("award_xp") and (gained or badge):
            c["award_xp"](gained, badge)
        if c.get("log"):
            c["log"]("quiz", "Vocabulary Vault", run["label"], score_or_grade=f"{score}/{total}",
                     genre_or_skill=run["mode"], xp_earned=gained)
        if run["mode"] == "mine":
            record_practice(run)
        if gained >= wanted:
            run["xp_message"] = f"+{gained} XP"
        else:
            run["xp_message"] = (f"+{gained} XP (you have reached today's Vault quiz XP limit, so come back tomorrow for more)"
                                 if gained else "No XP this time: you have reached today's Vault quiz XP limit. Come back tomorrow!")

    ratio = score / max(total, 1)
    st.progress(1.0, text="Quiz complete")
    if ratio >= 0.83:
        st.success(f"🏅 Brilliant! You scored {score} out of {total}.")
        if not run.get("celebrated"):
            run["celebrated"] = True
            st.balloons()
    elif ratio >= 0.5:
        st.success(f"👏 Well done! You scored {score} out of {total}.")
    else:
        st.info(f"💪 You scored {score} out of {total}. Have another go after a look at the lists.")
    st.caption(run.get("xp_message", ""))

    missed = [a for a in run["answers"] if not a["correct"]]
    if missed:
        st.subheader("Let’s look at these again")
        for a in missed:
            with st.container(border=True):
                st.markdown(f"**{lesson_hub.md(a['q'])}**")
                st.markdown(f"❌ Your answer: {lesson_hub.plain(a['chosen'])}")
                st.markdown(f"✅ Correct answer: **{lesson_hub.plain(a['correct_text'])}**")
                st.caption(a["why"].replace("**", ""))
                item = run["item_by_code"].get(a.get("code"))
                if item and run["mode"] != "mine":
                    add_button(c.get("award_xp"), item["type"], item["text"], item["meaning"], item["genre"],
                               item.get("example", ""), key=f"vv_missed_{run['id']}_{a['code']}")
    c1, c2 = st.columns(2)
    with c1:
        if run.get("again") and st.button("🔁 New quiz, same settings", key=f"vv_again_{run['id']}", use_container_width=True):
            run["again"]()
            st.rerun()
    with c2:
        if st.button("📋 Back to quiz menu", key=f"vv_menu_{run['id']}", use_container_width=True):
            st.session_state["vv_run"] = None
            st.rerun()


def _setup_vault_quiz(c, level, universe):
    st.caption("Questions are made from the Vault lists, so this quiz is quick and uses no AI.")
    qtype = pick_buttons("vv_qt", [("word", "💎 Words"), ("phrase", "✨ Phrases"), ("both", "🔀 Both")],
                         "vv_quiz_type", columns=3, default="word")
    types = ("word", "phrase") if qtype == "both" else (qtype,)
    pool_all = [i for i in _for_level(load_items(), level) if i["type"] in types]
    options = [("*", "🌍 All genres")] + [(g, genre_label(g)) for g in sorted({i["genre"] for i in pool_all})]
    genre = pick_buttons("vv_qg", options, "vv_quiz_genre", columns=4, default="*")
    if genre not in dict(options):
        genre = "*"
    items = pool_all if genre == "*" else [i for i in pool_all if i["genre"] == genre]
    st.markdown(f"**{len(items)}** items to be quizzed on.")

    def launch():
        qs = build_quiz(items, universe, QUIZ_SIZE, allow_typing=(level != "lower"))
        by_code = {q["code"]: next(i for i in items if i["code"] == q["item_code"]) for q in qs}
        label = f"Vault quiz: {'all genres' if genre == '*' else genre}"
        start_run(qs, label, "vault", by_code, again=launch)

    if st.button("🎲 Start the Vault quiz", type="primary", use_container_width=True, key="vv_go_vault"):
        if len(items) < 3:
            st.warning("There are not enough items here for a quiz yet. Try All genres or another type.")
        else:
            launch()
            st.rerun()


def _mine_pool(types, scope):
    """Quiz material from the student's lists: one list (scope = its name) or all of them (scope = "*").
    A word that sits in several lists is asked about once."""
    merged = {}
    for m in load_mine():
        if m["type"] in types and m["meaning"] and (scope == "*" or m["list"] == scope):
            merged.setdefault((m["type"], m["text"].lower()), []).append(m)
    pool = []
    for group in merged.values():
        first = group[0]
        pool.append({**first, "code": f"mine:{first['type']}:{first['text'].lower()}", "rows": group,
                     "seen": max(int(g.get("seen") or 0) for g in group),
                     "correct": max(int(g.get("correct") or 0) for g in group),
                     "status": max((g.get("status") or "Learning" for g in group), key=lambda s: MASTERY_RANK.get(s, 0))})
    return pool


def _setup_mine_quiz(c, level, universe):
    st.caption("Questions come from the words and phrases you saved. The ones you know least come up first.")
    both = ("word", "phrase")
    options = [("*", f"📚 All my lists ({len(_mine_pool(both, '*'))})")]
    for name in list_names():
        n = len(_mine_pool(both, name))
        if n:
            options.append((name, f"{name} ({n})"))
    if st.session_state.get("vv_mine_list") not in dict(options):
        st.session_state["vv_mine_list"] = "*"
    scope = pick_buttons("vv_ms", options, "vv_mine_list", columns=3, default="*")
    qtype = pick_buttons("vv_mt", [("word", "💎 Words"), ("phrase", "✨ Phrases"), ("both", "🔀 Both")],
                         "vv_mine_type", columns=3, default="both")
    types = both if qtype == "both" else (qtype,)
    pool = _mine_pool(types, scope)
    where = "all your lists" if scope == "*" else f"“{scope}”"
    st.markdown(f"**{len(pool)}** to be quizzed on from {html.escape(where)}.")
    if not pool:
        st.info("Nothing saved here yet. Add words in the Words and Key Phrases lists, the Writing Dojo, or after marking, "
                "then sort them in 📒 My Lists.")
        return

    def launch():
        fresh = _mine_pool(types, scope)
        qs = build_quiz(fresh, universe + fresh, QUIZ_SIZE, allow_typing=(level != "lower"), weakest_first=True)
        by_code = {q["code"]: next(i for i in fresh if i["code"] == q["item_code"]) for q in qs}
        start_run(qs, f"My lists quiz: {'all lists' if scope == '*' else scope}", "mine", by_code, again=launch)

    if st.button("🎲 Start my lists quiz", type="primary", use_container_width=True, key="vv_go_mine"):
        launch()
        st.rerun()


def _setup_ai_quiz(c):
    st.caption("The AI writes a brand-new quiz each time. It uses more of your AI allowance, so the Vault quiz is the quicker choice.")
    focus = pick_buttons("vv_af", [(f, f) for f in AI_FOCUSES], "vv_ai_focus", columns=3, default=AI_FOCUSES[0])

    def launch():
        history = st.session_state.setdefault("quiz_word_history", [])
        try:
            with st.spinner("Preparing a fresh vocabulary challenge..."):
                raw = c["ai_quiz"](focus, QUIZ_SIZE, history)
        except Exception as exc:
            print(f"[otis] quiz could not be made: {exc}")
            st.error("Otis couldn't make a quiz just now. Please try again in a moment.")
            return False
        questions = ai_to_questions(raw)
        if not questions:
            st.error("Otis couldn't make a quiz this time. Please try again.")
            return False
        history.extend(str(q.get("word")) for q in (raw or []) if q.get("word"))
        start_run(questions, f"AI quiz: {focus}", "ai", {}, again=lambda: launch())
        return True

    if st.button("🎲 New AI quiz", type="primary", use_container_width=True, key="vv_go_ai"):
        if launch():
            st.rerun()


def render_quiz_section(c):
    run = st.session_state.get("vv_run")
    if run:
        if st.button("← Back to quiz menu", key="vv_quit"):
            st.session_state["vv_run"] = None
            st.rerun()
        st.markdown(f"### 🎯 {run['label']}")
        if run["index"] >= len(run["questions"]):
            quiz_results(c, run)
        else:
            lesson_hub.question(QUIZ_CFG, run)
        return

    level = _level_for(_band(c))
    universe = _for_level(load_items(), level)
    modes = [("bank", "📚 Vault quiz"), ("mine", "⭐ My lists quiz")]
    if c.get("ai_quiz"):
        modes.append(("ai", "🤖 AI quiz"))
    mode = pick_buttons("vv_mode", modes, "vv_quiz_mode", columns=3, default="bank")
    st.markdown("---")
    if mode == "bank":
        _setup_vault_quiz(c, level, universe)
    elif mode == "mine":
        _setup_mine_quiz(c, level, universe)
    else:
        _setup_ai_quiz(c)


# ------------------------------------------------------------------
# Entry point and the helpers other screens use
# ------------------------------------------------------------------
def render_vocabulary_vault(c):
    """Draw the whole Vocabulary Vault.

    c is a dictionary with:
      award_xp   function(points, badge_or_None)
      log        function that saves an activity to the student's account (optional)
      ai_quiz    function(focus, n, previous_words) -> list of AI quiz questions (optional)
      age_band   function returning the student's school stage text
    """
    st.markdown(VAULT_CSS, unsafe_allow_html=True)
    st.markdown(HERO_HTML, unsafe_allow_html=True)
    section = pick_buttons("vv_section", SECTIONS, "vv_section_choice", columns=4, default="words")
    st.markdown("---")
    if section == "words":
        render_list_section(c, "word")
    elif section == "phrases":
        render_list_section(c, "phrase")
    elif section == "lists":
        render_lists_section(c)
    else:
        render_quiz_section(c)


def render_guide_extras(guide, genre, title, key_prefix, award_xp=None):
    """Writing Dojo: a step's key phrases and vocabulary in one table, each with an add button."""
    rows = []
    for item in (guide.get("suggested_vocabulary") or [])[:4]:
        word = str(item.get("word", "")).strip()
        if word:
            rows.append({"type": "word", "text": word, "meaning": str(item.get("meaning", "")).strip(),
                         "example": f"Used in {title}", "genre": genre})
    for p in (guide.get("point_scoring_phrases") or [])[:4]:
        phrase = str(p).strip()
        if phrase:
            rows.append({"type": "phrase", "text": phrase, "meaning": f"A useful phrase for {genre} writing",
                         "example": "", "genre": genre})
    render_suggestion_table(rows, f"guide_{key_prefix}", award_xp, "**✨ Words and phrases to help you here**")


def render_arena_suggestions(genre, age_band, key_prefix="arena", award_xp=None):
    """Marking Arena: a few words and phrases to try next time, taken from the Vault (no AI needed)."""
    level = _level_for(age_band)
    items = _for_level(load_items(), level)
    have = {m["text"].lower() for m in load_mine()}
    state_key = f"vv_arena_{key_prefix}_{genre}_{level}"
    if state_key not in st.session_state:
        rng = random.Random()
        chosen = []
        for item_type, count in (("word", 4), ("phrase", 3)):
            pool = [i for i in items if i["type"] == item_type and i["genre"] == genre and i["text"].lower() not in have]
            extra = [i for i in items if i["type"] == item_type and i["genre"] == "General" and i["text"].lower() not in have]
            rng.shuffle(pool)
            rng.shuffle(extra)
            chosen += (pool + extra)[:count]
        st.session_state[state_key] = [i["code"] for i in chosen]
    by_code = {i["code"]: i for i in items}
    picks = [by_code[c] for c in st.session_state[state_key] if c in by_code]
    if not picks:
        return
    st.markdown("### 🔑 Words and phrases to try next time")
    st.caption("Tap ➕ Add to list to keep one in a list of your choice. You can practise them in the Vocabulary Vault.")
    rows = [{"type": i["type"], "text": i["text"], "meaning": i["meaning"], "example": i.get("example", ""),
             "genre": i["genre"]} for i in picks]
    render_suggestion_table(rows, key_prefix, award_xp)
