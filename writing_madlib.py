"""Writing Dojo - Madlib mode.

The student fills in the blanks of a short genre text, then sees the finished
piece with their words highlighted. Templates live in the Supabase table
`writing_madlibs` (see writing_madlibs.sql). If the table is missing or empty,
the module falls back to writing_madlibs_seed.csv sitting next to this file, so
the mode keeps working while you set things up.

The student never chooses: each time they open Madlib mode in a genre they get a
madlib they haven't completed yet (tracked per student in `student_madlib_progress`).
New rows added to the CSV/table show up automatically for everyone.

Blank syntax inside a template:  {{key|hint shown to the child|word type}}
Only the first use of a key needs the hint and type; later uses are {{key}}.
"""

import csv
import html
import random
import re
from pathlib import Path

import streamlit as st

try:  # same safety checks the guided Dojo uses
    from safeguarding import blocked_for, render_block, take_force
except Exception as _exc:  # keep Madlib usable if the module is unavailable
    print(f"[inky] madlib: safeguarding not available: {_exc}")
    blocked_for = render_block = take_force = None

TABLE = "writing_madlibs"
PROGRESS_TABLE = "student_madlib_progress"
SEED_CSV = Path(__file__).with_name("writing_madlibs_seed.csv")
MAX_WORD_LEN = 40
XP_MADLIB = 10
BADGE_MADLIB = "🎲 Madlib Maker"

BLANK_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*(?:\|([^|}]*))?(?:\|([^}]*))?\}\}")

TYPE_ICONS = (
    ("plural noun", "📦"), ("noun", "📦"), ("name", "🙂"), ("place", "📍"),
    ("verb", "🏃"), ("adjective", "🎨"), ("adverb", "🐢"), ("number", "🔢"),
    ("feeling", "💭"), ("animal", "🐾"), ("food", "🍎"), ("color", "🌈"),
    ("sound", "🔊"), ("exclamation", "❗"), ("question", "❓"), ("amount", "💰"),
    ("phrase", "💬"),
)

WORD_HELP = (
    ("name", "a special word for a person, pet or place", "Maya, Biscuit, London"),
    ("noun", "a person, place or thing", "teacher, forest, lantern"),
    ("plural noun", "more than one thing", "dragons, cookies"),
    ("verb", "a doing word", "jump, build, whisper"),
    ("verb (past tense)", "it already happened", "jumped, built, whispered"),
    ("verb ending -ing", "it is happening now", "jumping, building"),
    ("adjective", "describes a noun", "spooky, enormous, shiny"),
    ("adverb", "describes how something is done", "quietly, bravely, quickly"),
    ("feeling", "how someone feels", "nervous, thrilled, proud"),
    ("exclamation", "a shout of surprise or joy", "Wow, Hooray, Oh no"),
    ("sound", "a noise", "crash, buzz, whimper"),
    ("phrase", "a few words that go together", "a seagull stole my sandwich"),
)

MADLIB_CSS = """
<style>
.madlib-word { background: var(--accent-soft, #eeecff); color: var(--accent-dark, #4a43b0);
  font-weight: 700; padding: 0 .3em; border-radius: 6px; }
.madlib-story h3 { margin: .1rem 0 .6rem 0; }
.madlib-story h4 { margin: .8rem 0 .2rem 0; }
.madlib-story p, .madlib-story li { font-size: 1.05rem; line-height: 1.6; }
</style>
"""


# ------------------------------------------------------------------
# Helpers (no Streamlit calls, easy to test)
# ------------------------------------------------------------------
def band_short(age_band):
    return "Lower Primary" if str(age_band).startswith("Lower") else "Upper Primary"


def madlib_genre(subgenre):
    """The Dojo subgenre ('Persuasive Writing::Leaflet') -> the genre column value."""
    return str(subgenre).split("::")[0]


def _slug(text):
    return re.sub(r"[^a-zA-Z0-9]+", "_", str(text)).strip("_").lower()


def row_id(row):
    """Stable key for a madlib: genre + title (DB ids change if the CSV is re-imported)."""
    return f"{row.get('genre')}|{row.get('title')}"


def type_icon(word_type):
    wt = (word_type or "").lower()
    for needle, icon in TYPE_ICONS:
        if needle in wt:
            return icon
    return "✏️"


def parse_blanks(template):
    """Blanks in order of first appearance: [{key, hint, type}, ...]."""
    blanks, seen = [], set()
    for m in BLANK_RE.finditer(template or ""):
        key = m.group(1)
        if key in seen:
            continue
        seen.add(key)
        hint = (m.group(2) or "").strip() or key.replace("_", " ")
        blanks.append({"key": key, "hint": hint, "type": (m.group(3) or "").strip() or "word"})
    return blanks


def _inline(text, values, mode):
    out, pos = [], 0
    for m in BLANK_RE.finditer(text):
        before = text[pos:m.start()]
        word = values.get(m.group(1)) or "___"
        if mode == "html":
            out.append(html.escape(before))
            out.append(f'<span class="madlib-word">{html.escape(word)}</span>')
        else:
            out.append(before)
            out.append(word)
        pos = m.end()
    tail = text[pos:]
    out.append(html.escape(tail) if mode == "html" else tail)
    return "".join(out)


def _segments(block):
    segs = []

    def add(kind, text):
        if segs and segs[-1][0] == kind:
            segs[-1][1].append(text)
        else:
            segs.append((kind, [text]))

    for raw in block.split("\n"):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("## "):
            segs.append(("h4", [line[3:]]))
        elif line.startswith("# "):
            segs.append(("h3", [line[2:]]))
        elif line.startswith("- "):
            add("ul", line[2:])
        elif re.match(r"\d+\.\s", line):
            add("ol", re.sub(r"^\d+\.\s*", "", line))
        else:
            add("p", line)
    return segs


def fill_template(template, values):
    """Return (html, plain_text) for the finished madlib."""
    html_parts, plain_parts = [], []
    for block in re.split(r"\n\s*\n", (template or "").strip()):
        for kind, lines in _segments(block):
            if kind in ("h3", "h4"):
                html_parts.append(f"<{kind}>{_inline(lines[0], values, 'html')}</{kind}>")
                plain_parts.append(_inline(lines[0], values, "plain"))
            elif kind in ("ul", "ol"):
                items = "".join(f"<li>{_inline(x, values, 'html')}</li>" for x in lines)
                html_parts.append(f"<{kind}>{items}</{kind}>")
                prefix = (lambda i: "- ") if kind == "ul" else (lambda i: f"{i + 1}. ")
                plain_parts.append("\n".join(prefix(i) + _inline(x, values, "plain") for i, x in enumerate(lines)))
            else:
                html_parts.append("<p>" + "<br>".join(_inline(x, values, "html") for x in lines) + "</p>")
                plain_parts.append("\n".join(_inline(x, values, "plain") for x in lines))
    return "".join(html_parts), "\n\n".join(plain_parts)


def clean_word(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()[:MAX_WORD_LEN]


# ------------------------------------------------------------------
# Loading (Supabase first, local seed CSV as a fallback)
# ------------------------------------------------------------------
def _rows_from_csv(genre):
    try:
        with open(SEED_CSV, newline="", encoding="utf-8") as fh:
            return [r for r in csv.DictReader(fh) if r.get("genre") == genre]
    except Exception as exc:
        print(f"[inky] madlib: could not read {SEED_CSV.name}: {exc}")
        return []


def load_madlibs(db, genre, age_band):
    cache = st.session_state.setdefault("madlib_cache", {})
    if genre not in cache:
        rows = []
        if db is not None:
            try:
                res = (
                    db.table(TABLE)
                    .select("id,world,genre,title,topic,age_band,intro,template,sort_order")
                    .eq("genre", genre)
                    .eq("active", True)
                    .order("sort_order")
                    .execute()
                )
                rows = res.data or []
            except Exception as exc:
                print(f"[inky] madlib: Supabase query failed ({exc}); using the seed CSV")
        if not rows:
            rows = _rows_from_csv(genre)
        if not rows:
            return []
        cache[genre] = sorted(rows, key=lambda r: int(r.get("sort_order") or 0))
    band = band_short(age_band)
    return [r for r in cache[genre] if (r.get("age_band") or "All") in ("All", band)]


# ------------------------------------------------------------------
# Which madlibs has this student already done?
# ------------------------------------------------------------------
def load_done(db, student_id):
    """Set of 'genre|title' keys the student has completed (loaded once per session)."""
    if st.session_state.get("madlib_done_for") != student_id:
        done = set()
        if db is not None and student_id:
            try:
                res = db.table(PROGRESS_TABLE).select("genre,title").eq("student_id", str(student_id)).execute()
                done = {f"{r['genre']}|{r['title']}" for r in (res.data or [])}
            except Exception as exc:
                print(f"[inky] madlib: could not load progress ({exc})")
        st.session_state["madlib_done"] = done
        st.session_state["madlib_done_for"] = student_id
    return st.session_state["madlib_done"]


def mark_done(db, student_id, row):
    """Remember the madlib in this session and (best effort) in the database."""
    st.session_state.setdefault("madlib_done", set()).add(row_id(row))
    if db is None or not student_id:
        return
    try:
        db.table(PROGRESS_TABLE).upsert(
            {"student_id": str(student_id), "genre": row["genre"], "title": row["title"]},
            on_conflict="student_id,genre,title",
        ).execute()
    except Exception as exc:
        print(f"[inky] madlib: could not save progress ({exc})")


# ------------------------------------------------------------------
# The screen
# ------------------------------------------------------------------
def render_madlib(subgenre, age_band, db=None, student_id=None, award_xp=None, on_care=None):
    genre = madlib_genre(subgenre)
    clean_name = str(subgenre).replace("::", " — ")
    rows = load_madlibs(db, genre, age_band)
    st.markdown(MADLIB_CSS, unsafe_allow_html=True)
    st.markdown("### 🎲 Madlib Maker")
    if not rows:
        st.info(f"There are no madlibs for {clean_name} yet. Try the guided steps, or check back soon!")
        return

    prefix = "ml_" + _slug(genre)
    by_id = {row_id(r): r for r in rows}
    ids = list(by_id)
    done = load_done(db, student_id)
    cur_key = f"{prefix}_current"
    unseen = [i for i in ids if i not in done]

    def _next():
        old = st.session_state.pop(cur_key, None)
        if old:  # wipe the old words and story so a replay starts fresh
            for k in [k for k in st.session_state if k.startswith(f"{prefix}_{_slug(old)}_")]:
                del st.session_state[k]

    def _replay():
        _next()
        st.session_state[cur_key] = random.choice(ids)

    rid = st.session_state.get(cur_key)
    if rid not in by_id:
        st.session_state.pop(cur_key, None)
        if not unseen:  # finished everything in this genre
            st.success(f"🏆 You've done every {clean_name} madlib! New ones are added every week.")
            st.button("🔁 Play one again", on_click=_replay, key=f"{prefix}_replay")
            return
        rid = random.choice(unseen)
        st.session_state[cur_key] = rid  # sticky: stays the same until the student moves on

    row = by_id[rid]
    blanks = parse_blanks(row["template"])
    base = f"{prefix}_{_slug(rid)}"
    done_key, own_key, safe_key = f"{base}_done", f"{base}_own", f"dojo_madlib_{_slug(rid)}"

    st.markdown(
        f'<div class="adventure-card" style="background:#FFFDF7;"><div class="step-pill">{html.escape(row["title"])}</div>'
        f'<div style="font-size:1.02rem;margin-top:.25rem;">{html.escape(row["topic"])}</div></div>',
        unsafe_allow_html=True,
    )
    if row.get("intro"):
        st.caption(row["intro"])
    with st.expander("🧠 Not sure what a word type means?"):
        st.markdown("\n".join(f"- **{n}** - {d}, like *{e}*" for n, d, e in WORD_HELP))

    # ---- the boxes -------------------------------------------------
    with st.form(key=f"{base}_form"):
        st.markdown("**Fill in every box. Don't peek at the story!**")
        cols = st.columns(2)
        for i, b in enumerate(blanks):
            with cols[i % 2]:
                st.text_input(
                    f"{type_icon(b['type'])} {b['type'].capitalize()} - {b['hint']}",
                    key=f"{base}_w_{b['key']}",
                    max_chars=MAX_WORD_LEN,
                )
        submitted = st.form_submit_button("🎉 Make my madlib!", type="primary", use_container_width=True)

    forced = bool(take_force and take_force(safe_key))
    if submitted or forced:
        values = {b["key"]: clean_word(st.session_state.get(f"{base}_w_{b['key']}", "")) for b in blanks}
        if any(not v for v in values.values()):
            st.warning("Some boxes are still empty. Fill every one so your story makes sense!")
        else:
            blocked = blocked_for(safe_key, " ".join(values.values())) if blocked_for else None
            if blocked:
                st.session_state.pop(done_key, None)
                if on_care:
                    on_care(blocked)
            else:
                st.session_state[done_key] = values
                _, plain = fill_template(row["template"], values)
                st.session_state[own_key] = plain
                first_time = rid not in done
                mark_done(db, student_id, row)
                if award_xp and first_time:
                    award_xp(XP_MADLIB, BADGE_MADLIB)
    if render_block:
        render_block(safe_key)

    # ---- the finished story ---------------------------------------
    values = st.session_state.get(done_key)
    if not values:
        return
    story_html, _ = fill_template(row["template"], values)
    st.markdown("### 📖 Your Madlib")
    st.markdown(
        f'<div class="adventure-card madlib-story" style="background:#FFFDF7;">{story_html}</div>',
        unsafe_allow_html=True,
    )
    st.caption("Your words are highlighted. Read it out loud to someone and see if it makes them laugh!")

    st.markdown("### ✍️ Make It Your Own")
    st.caption("Now change anything you like so it sounds like YOU wrote it. Then send it to the Marking Arena.")
    own_text = st.text_area("Your version", key=own_key, height=260)
    send_col, next_col = st.columns(2)
    with send_col:
        if st.button("🏟️ Send to the Marking Arena", key=f"{base}_send", use_container_width=True):
            if own_text.strip():
                st.session_state["arena_text"] = own_text.strip()
                st.success("Sent! Open the Marking Arena from the menu to get it marked.")
            else:
                st.warning("Write or keep some text first.")
    with next_col:
        more = any(i not in st.session_state["madlib_done"] for i in ids)
        st.button(
            "🎲 Next madlib" if more else "🔁 Play one again",
            on_click=_next if more else _replay,
            key=f"{base}_next",
            use_container_width=True,
        )
