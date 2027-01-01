"""Writing Dojo - Fill the Gaps mode (model-text practice).

The student reads a complete model text for the genre (a WAGOLL: "What A Good One
Looks Like") with numbered gaps in it, then fills each gap with the word or phrase
a good writer would use: transitions, connectives, strong verbs, adjectives, topic
vocabulary, greetings and sign-offs, and so on.

Nothing here needs AI. Every gap is one of two kinds, and both are checked instantly:

  * CHOICE gap (closed words such as transitions, connectives, headings, greetings,
    sign-offs, tenses): the student picks from a few options. One is right.
  * FREE gap (open words such as adjectives, verbs, adverbs, feelings): the student
    types their own word. If it matches one of the accepted words it is marked as
    matching the model; otherwise it is accepted as "your own word" and, once the
    text is finished, the student sees what the model used. No free word is ever
    marked wrong, so there is no unfair marking and no cost per answer.

Templates live in the Supabase table `writing_madlibs` (see writing_madlibs.sql).
If the table is missing or empty the module falls back to writing_madlibs_seed.csv
sitting next to this file.

Each time a student opens the mode in a genre they get a text they have not
finished yet (tracked per student in `student_madlib_progress`). New rows added to
the CSV/table show up automatically for everyone.

Gap syntax inside a template:

    {{Type|accepted answers|wrong options|hint}}

  Type              label shown to the child, e.g. Transition, Adjective, Strong verb
  accepted answers  separated by "/". The FIRST one is shown in the choice list and
                    revealed as the model word. The rest are also accepted.
  wrong options     separated by "/". Leave empty for a FREE (typed) gap. If there
                    is at least one option the gap becomes a CHOICE gap.
  hint              optional short help shown beside the box

Examples:
    {{Transition|First|Finally/Yesterday}}                  choice gap
    {{Adjective|misty/snowy/towering||a word for the hills}}  free gap
Layout inside a template: blank line = new paragraph, "# " = heading,
"## " = sub-heading, "- " = bullet, "1. " = numbered step.
"""

import csv
import html
import random
import re
from pathlib import Path

import streamlit as st

from stages import content_level

try:  # same safety checks the guided Dojo uses
    from safeguarding import blocked_for, render_block, take_force
except Exception as _exc:  # keep this mode usable if the module is unavailable
    print(f"[otis] gaps: safeguarding not available: {_exc}")
    blocked_for = render_block = take_force = None

TABLE = "writing_madlibs"
PROGRESS_TABLE = "student_madlib_progress"
SEED_CSV = Path(__file__).with_name("writing_madlibs_seed.csv")
MAX_WORD_LEN = 40
XP_MADLIB = 10
BADGE_MADLIB = "🧩 Gap Filler"

BLANK_RE = re.compile(r"\{\{(.+?)\}\}")
TOKEN_RE = re.compile("\u27e6(\\d+)\u27e7")

TYPE_ICONS = (
    ("transition", "🔗"), ("connective", "🔗"), ("sequence", "🔢"), ("opener", "🚀"),
    ("time", "⏰"), ("strong verb", "💪"), ("command", "📣"), ("verb", "🏃"),
    ("past tense", "⏪"), ("adjective", "🎨"), ("adverb", "🐢"), ("feeling", "💭"),
    ("colour", "🌈"), ("technical", "🔬"), ("noun", "📦"), ("heading", "🏷️"),
    ("greeting", "👋"), ("sign-off", "✉️"), ("closing", "✉️"), ("formal", "🎩"),
    ("moral", "⭐"), ("reporter", "📰"), ("persuasive", "📢"), ("opinion", "💬"),
    ("number", "🔢"),
)

# Shown only for the gap types that appear in the text on screen.
TYPE_HELP = {
    "time opener": ("words at the start that tell us when", "One stormy afternoon, Last Saturday"),
    "opener": ("a short phrase that starts a sentence", "Without waiting, With one big pull"),
    "transition": ("a linking word or phrase that moves the reader on", "At last, Later, From that day on"),
    "sequence word": ("a word that shows the order of steps", "First, Next, Then, Finally"),
    "connective": ("a word that joins ideas (reason, contrast, adding more)", "because, but, however, furthermore"),
    "adjective": ("a describing word for a noun", "crumpled, enormous, delicious"),
    "strong verb": ("a powerful action word (better than 'went' or 'said')", "dashed, trembled, whispered"),
    "verb": ("a doing word", "practise, discover, remain"),
    "command verb": ("a bossy word that tells you what to do", "fold, place, press"),
    "adverb": ("describes how something is done", "quietly, bravely, gently"),
    "feeling": ("a word for how someone feels", "nervous, thrilled, proud"),
    "colour": ("a colour word", "emerald, crimson, golden"),
    "noun": ("a person, place or thing", "teacher, forest, lantern"),
    "technical word": ("a special word for this topic", "condensation, herd, matriarch"),
    "heading": ("the title of a section", "What you will need, Introduction"),
    "greeting": ("how a letter or diary begins", "Dear Grandma, Dear Diary"),
    "closing": ("the last friendly line before the sign-off", "Write back soon!"),
    "sign-off": ("the words before your name at the end of a letter", "Best wishes, Yours sincerely"),
    "formal word": ("polite, serious words for formal writing", "I am writing to request..."),
    "moral": ("the lesson a fable teaches", "do not boast"),
    "reporter phrase": ("shows who said it or where the news came from", "According to police"),
    "persuasive word": ("a strong word that makes the reader agree", "Surely, We must, urge"),
    "opinion phrase": ("tells the reader this is what you think", "In my opinion, I strongly believe"),
    "past tense": ("the verb form for something that already happened", "was born, died"),
    "time phrase": ("tells us when something happens", "next year, yesterday"),
    "number": ("a number or amount", "twenty-four"),
}

STATUS_LEGEND = (
    '<span class="cz cz-ok">green</span> matches the model &nbsp; '
    '<span class="cz cz-own">purple</span> your own word &nbsp; '
    '<span class="cz cz-wrong">red</span> try again &nbsp; '
    '<span class="cz cz-reveal">orange</span> model word'
)

GAPS_CSS = """
<style>
.cz { font-weight: 700; padding: 0 .35em; border-radius: 6px; white-space: nowrap; }
.cz sup { font-size: .62em; margin-right: .25em; opacity: .75; }
.cz-gap { display: inline-block; min-width: 2.6em; text-align: center; background: #ffffff;
  border: 2px dashed #8d84e8; color: #4a43b0; }
.cz-ok { background: #dff6e3; color: #1c6b32; }
.cz-own { background: var(--accent-soft, #eeecff); color: var(--accent-dark, #4a43b0); }
.cz-wrong { background: #ffe1e1; color: #a12626; }
.cz-reveal { background: #ffedd2; color: #8a4b00; }
.cz-story h3 { margin: .1rem 0 .6rem 0; }
.cz-story h4 { margin: .8rem 0 .2rem 0; }
.cz-story p, .cz-story li { font-size: 1.05rem; line-height: 1.75; }
</style>
"""


# ------------------------------------------------------------------
# Helpers (no Streamlit calls, easy to test)
# ------------------------------------------------------------------
def bands_for(age_band):
    """Which age_band markings in the writing_madlibs table suit this stage. Grades 3-4 see both."""
    return {"lower": ("All", "Lower Primary"), "upper": ("All", "Upper Primary")}.get(
        content_level(age_band), ("All", "Lower Primary", "Upper Primary"))


def madlib_genre(subgenre):
    """The Dojo subgenre ('Persuasive Writing::Leaflet') -> the genre column value."""
    return str(subgenre).split("::")[0]


def _slug(text):
    return re.sub(r"[^a-zA-Z0-9]+", "_", str(text)).strip("_").lower()


def row_id(row):
    """Stable key for a text: genre + title (DB ids change if the CSV is re-imported)."""
    return f"{row.get('genre')}|{row.get('title')}"


def type_icon(word_type):
    wt = (word_type or "").lower()
    for needle, icon in TYPE_ICONS:
        if needle in wt:
            return icon
    return "✏️"


def norm(text):
    """Lower-case, tidy spaces and apostrophes so 'Without  Waiting' == 'without waiting'."""
    t = str(text or "").lower().replace("\u2019", "'")
    t = re.sub(r"[^a-z0-9' \-]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def clean_word(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()[:MAX_WORD_LEN]


def prepare(template):
    """Swap each gap for a numbered token. Returns (template_with_tokens, gaps).

    gaps: [{idx, type, answers, options, hint, mode}] in order of appearance,
    where mode is 'choice' (has wrong options) or 'free' (student types a word).
    """
    gaps = []

    def _sub(m):
        parts = [p.strip() for p in m.group(1).split("|")]
        parts += [""] * (4 - len(parts))
        kind, ans, opts = parts[0], parts[1], parts[2]
        hint = "|".join(parts[3:]).strip()
        answers = [a.strip() for a in ans.split("/") if a.strip()]
        if not answers:  # malformed gap: drop it rather than show raw braces to a child
            return ""
        options = [o.strip() for o in opts.split("/") if o.strip()]
        idx = len(gaps)
        gaps.append({
            "idx": idx,
            "type": kind or "Word",
            "answers": answers,
            "options": options,
            "hint": hint,
            "mode": "choice" if options else "free",
        })
        return f"\u27e6{idx}\u27e7"

    return BLANK_RE.sub(_sub, template or ""), gaps


def choices_for(rid, gap):
    """The options for a choice gap, in a stable shuffled order per text."""
    right = gap["answers"][0]
    opts = [right] + [o for o in gap["options"] if norm(o) != norm(right)]
    random.Random(f"{rid}:{gap['idx']}").shuffle(opts)
    return opts


def check_answers(gaps, values):
    """{idx: 'ok' | 'own' | 'wrong'}.  Free gaps are never 'wrong'."""
    status = {}
    for g in gaps:
        accepted = {norm(a) for a in g["answers"]}
        if norm(values.get(g["idx"])) in accepted:
            status[g["idx"]] = "ok"
        elif g["mode"] == "choice":
            status[g["idx"]] = "wrong"
        else:
            status[g["idx"]] = "own"
    return status


def build_view(gaps, state):
    """{idx: (status, word)} describing how each gap should look right now."""
    view = {}
    if not state:
        return view
    for g in gaps:
        i = g["idx"]
        s = state["status"].get(i)
        if not s:
            continue
        if s == "wrong" and state.get("revealed"):
            view[i] = ("reveal", g["answers"][0])
        else:
            view[i] = (s, state["words"].get(i, ""))
    return view


def _gap_html(i, view):
    s, w = view.get(i, ("gap", ""))
    n, w = i + 1, html.escape(w)
    if s == "gap":
        return f'<span class="cz cz-gap">{n}</span>'
    if s == "wrong":
        return f'<span class="cz cz-wrong"><sup>{n}</sup>{w} ?</span>'
    return f'<span class="cz cz-{s}"><sup>{n}</sup>{w}</span>'


def _inline(text, view, mode):
    out, pos = [], 0
    for m in TOKEN_RE.finditer(text):
        before = text[pos:m.start()]
        i = int(m.group(1))
        if mode == "html":
            out.append(html.escape(before))
            out.append(_gap_html(i, view))
        else:
            s, w = view.get(i, ("gap", ""))
            out.append(before)
            out.append(w if s in ("ok", "own", "reveal") and w else "___")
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


def fill_template(tokenised, view):
    """Return (html, plain_text) for the text as it currently stands."""
    html_parts, plain_parts = [], []
    for block in re.split(r"\n\s*\n", (tokenised or "").strip()):
        for kind, lines in _segments(block):
            if kind in ("h3", "h4"):
                html_parts.append(f"<{kind}>{_inline(lines[0], view, 'html')}</{kind}>")
                plain_parts.append(_inline(lines[0], view, "plain"))
            elif kind in ("ul", "ol"):
                items = "".join(f"<li>{_inline(x, view, 'html')}</li>" for x in lines)
                html_parts.append(f"<{kind}>{items}</{kind}>")
                prefix = (lambda i: "- ") if kind == "ul" else (lambda i: f"{i + 1}. ")
                plain_parts.append("\n".join(prefix(i) + _inline(x, view, "plain") for i, x in enumerate(lines)))
            else:
                html_parts.append("<p>" + "<br>".join(_inline(x, view, "html") for x in lines) + "</p>")
                plain_parts.append("\n".join(_inline(x, view, "plain") for x in lines))
    return "".join(html_parts), "\n\n".join(plain_parts)


# ------------------------------------------------------------------
# Loading (Supabase first, local seed CSV as a fallback)
# ------------------------------------------------------------------
def _rows_from_csv(genre):
    try:
        with open(SEED_CSV, newline="", encoding="utf-8") as fh:
            return [r for r in csv.DictReader(fh) if r.get("genre") == genre]
    except Exception as exc:
        print(f"[otis] gaps: could not read {SEED_CSV.name}: {exc}")
        return []


def load_madlibs(db, genre, age_band):
    cache = st.session_state.setdefault("madlib_cache", {})
    if genre not in cache:
        rows = []
        if db is not None:
            try:
                res = (
                    db.table(TABLE)
                    .select("*")  # '*' so the optional `focus` column is picked up when it exists
                    .eq("genre", genre)
                    .eq("active", True)
                    .order("sort_order")
                    .execute()
                )
                rows = res.data or []
            except Exception as exc:
                print(f"[otis] gaps: Supabase query failed ({exc}); using the seed CSV")
        if not rows:
            rows = _rows_from_csv(genre)
        if not rows:
            return []
        cache[genre] = sorted(rows, key=lambda r: int(r.get("sort_order") or 0))
    bands = bands_for(age_band)
    return [r for r in cache[genre] if (r.get("age_band") or "All") in bands]


# ------------------------------------------------------------------
# Which texts has this student already finished?
# ------------------------------------------------------------------
def load_done(db, student_id):
    """Set of 'genre|title' keys the student has finished (loaded once per session)."""
    if st.session_state.get("madlib_done_for") != student_id:
        done = set()
        if db is not None and student_id:
            try:
                res = db.table(PROGRESS_TABLE).select("genre,title").eq("student_id", str(student_id)).execute()
                done = {f"{r['genre']}|{r['title']}" for r in (res.data or [])}
            except Exception as exc:
                print(f"[otis] gaps: could not load progress ({exc})")
        st.session_state["madlib_done"] = done
        st.session_state["madlib_done_for"] = student_id
    return st.session_state["madlib_done"]


def mark_done(db, student_id, row):
    """Remember the text in this session and (best effort) in the database."""
    st.session_state.setdefault("madlib_done", set()).add(row_id(row))
    if db is None or not student_id:
        return
    try:
        db.table(PROGRESS_TABLE).upsert(
            {"student_id": str(student_id), "genre": row["genre"], "title": row["title"]},
            on_conflict="student_id,genre,title",
        ).execute()
    except Exception as exc:
        print(f"[otis] gaps: could not save progress ({exc})")


# ------------------------------------------------------------------
# The screen
# ------------------------------------------------------------------
def render_madlib(subgenre, age_band, db=None, student_id=None, award_xp=None, on_care=None):
    genre = madlib_genre(subgenre)
    clean_name = str(subgenre).replace("::", " — ")
    rows = load_madlibs(db, genre, age_band)
    st.markdown(GAPS_CSS, unsafe_allow_html=True)
    st.markdown("### 🧩 Fill the Gaps")
    if not rows:
        st.info(f"There are no model texts for {clean_name} yet. Try the guided steps, or check back soon!")
        return

    prefix = "ml_" + _slug(genre)
    by_id = {row_id(r): r for r in rows}
    ids = list(by_id)
    done = load_done(db, student_id)
    cur_key = f"{prefix}_current"
    unseen = [i for i in ids if i not in done]

    def _next():
        old = st.session_state.pop(cur_key, None)
        if old:  # wipe the old answers so a replay starts fresh
            for k in [k for k in st.session_state if k.startswith(f"{prefix}_{_slug(old)}_")]:
                del st.session_state[k]

    def _replay():
        _next()
        st.session_state[cur_key] = random.choice(ids)

    rid = st.session_state.get(cur_key)
    if rid not in by_id:
        st.session_state.pop(cur_key, None)
        if not unseen:  # finished everything in this genre
            st.success(f"🏆 You've finished every {clean_name} model text! New ones are added every week.")
            st.button("🔁 Play one again", on_click=_replay, key=f"{prefix}_replay")
            return
        rid = random.choice(unseen)
        st.session_state[cur_key] = rid  # sticky: stays the same until the student moves on

    row = by_id[rid]
    tokenised, gaps = prepare(row["template"])
    if not gaps:
        st.info("This text has no gaps yet. Try the next one!")
        st.button("🎲 Next text", on_click=_next, key=f"{prefix}_skip")
        return

    base = f"{prefix}_{_slug(rid)}"
    state_key, own_key, safe_key = f"{base}_state", f"{base}_own", f"dojo_madlib_{_slug(rid)}"
    state = st.session_state.get(state_key)
    finished = bool(state and state.get("finished"))
    n_choice = sum(1 for g in gaps if g["mode"] == "choice")

    # ---- reward once, the first time the text is finished ----------
    if finished and not state.get("rewarded"):
        state["rewarded"] = True
        first_time = rid not in done
        mark_done(db, student_id, row)
        if award_xp and first_time and not state.get("revealed"):
            award_xp(XP_MADLIB, BADGE_MADLIB)

    # ---- header ----------------------------------------------------
    st.markdown(
        f'<div class="adventure-card" style="background:#FFFDF7;"><div class="step-pill">{html.escape(row["title"])}</div>'
        f'<div style="font-size:1.02rem;margin-top:.25rem;">{html.escape(row["topic"])}</div></div>',
        unsafe_allow_html=True,
    )
    if row.get("intro"):
        st.caption(row["intro"])
    if row.get("focus"):
        st.markdown(f"🔎 **Look out for:** {html.escape(row['focus'])}")
    seen_types, help_lines = set(), []
    for g in gaps:
        k = g["type"].lower()
        if k in TYPE_HELP and k not in seen_types:
            seen_types.add(k)
            d, e = TYPE_HELP[k]
            help_lines.append(f"- **{g['type']}** - {d}, like *{e}*")
    if help_lines:
        with st.expander("🧠 Not sure what a gap type means?"):
            st.markdown("\n".join(help_lines))

    # ---- the model text, with numbered gaps ------------------------
    view = build_view(gaps, state)
    story_html, plain = fill_template(tokenised, view)
    st.markdown(
        f'<div class="adventure-card cz-story" style="background:#FFFDF7;">{story_html}</div>',
        unsafe_allow_html=True,
    )
    if finished:
        st.caption(f"Read the finished text out loud. Can you hear the special words that make it sound like a real {genre.lower()}?")
    else:
        st.caption(f"{len(gaps)} gaps to fill. Read the whole text first, then use the boxes below.")
        if state and state.get("status"):
            st.markdown(STATUS_LEGEND, unsafe_allow_html=True)

    # ---- the answer boxes ------------------------------------------
    if not finished:
        status = (state or {}).get("status", {})
        with st.form(key=f"{base}_form"):
            st.markdown("**Choose or type the best word for each gap.**")
            cols = st.columns(2)
            for g in gaps:
                i = g["idx"]
                s = status.get(i)
                mark = "✅ " if s in ("ok", "own") else ("❌ " if s == "wrong" else "")
                label = f"{mark}{i + 1}. {type_icon(g['type'])} {g['type']}" + (f" - {g['hint']}" if g["hint"] else "")
                with cols[i % 2]:
                    if g["mode"] == "choice":
                        st.radio(label, choices_for(rid, g), index=None, key=f"{base}_w_{i}", disabled=(s == "ok"))
                    else:
                        st.text_input(label, key=f"{base}_w_{i}", max_chars=MAX_WORD_LEN)
            submitted = st.form_submit_button("✅ Check my words", type="primary", use_container_width=True)

        reveal = False
        if state and any(v == "wrong" for v in status.values()):
            st.info("The ❌ gaps need another look. Read the sentence again and think about what the writer is doing there.")
            reveal = st.button("👀 Show me the model words", key=f"{base}_reveal", use_container_width=True)

        forced = bool(take_force and take_force(safe_key))
        if submitted or forced:
            values = {g["idx"]: clean_word(st.session_state.get(f"{base}_w_{g['idx']}")) for g in gaps}
            if any(not v for v in values.values()):
                st.warning("Some gaps are still empty. Fill every one, then check!")
            else:
                typed = " ".join(values[g["idx"]] for g in gaps if g["mode"] == "free")
                blocked = blocked_for(safe_key, typed) if (blocked_for and typed) else None
                if blocked:
                    st.session_state.pop(state_key, None)
                    if on_care:
                        on_care(blocked)
                else:
                    new_status = check_answers(gaps, values)
                    st.session_state[state_key] = {
                        "words": values,
                        "status": new_status,
                        "tries": (state or {}).get("tries", 0) + 1,
                        "revealed": False,
                        "finished": all(s != "wrong" for s in new_status.values()),
                    }
                    st.rerun()
        elif reveal:
            st.session_state[state_key] = {**state, "revealed": True, "finished": True}
            st.rerun()
        if render_block:
            render_block(safe_key)
        return

    # ---- finished: feedback, own words, then writing their own -----
    if state.get("revealed"):
        st.info("You peeked at the model words, and that's a good way to learn. Read the text again, then have a go at your own piece below.")
    else:
        ok_choice = sum(1 for g in gaps if g["mode"] == "choice" and state["status"].get(g["idx"]) == "ok")
        n_free = len(gaps) - n_choice
        ok_free = sum(1 for g in gaps if g["mode"] == "free" and state["status"].get(g["idx"]) == "ok")
        tries = state.get("tries", 1)
        bits = []
        if n_choice:
            bits.append(f"all {n_choice} choices are right")
        if n_free:
            bits.append(f"{ok_free} of your {n_free} typed words matched the model")
        st.success("🎉 Well done! " + " and ".join(bits).capitalize() + (f" (it took {tries} goes)." if tries > 1 else "."))

    own_rows = [g for g in gaps if g["mode"] == "free" and state["status"].get(g["idx"]) == "own"]
    if own_rows:
        with st.expander("💡 Your own words vs the model"):
            st.markdown("Your words can be just as good! Here is what the model used, so you can pick up new ones:")
            st.markdown("\n".join(
                f"- **{g['idx'] + 1}.** you wrote *{html.escape(state['words'][g['idx']])}*; "
                f"the model used *{html.escape(' / '.join(g['answers'][:3]))}*"
                for g in own_rows
            ))

    st.markdown("### ✍️ Now Write Your Own")
    st.caption(
        "Use the model text as your guide: the same kinds of words, but your own idea. "
        "Then send it to the Marking Arena."
    )
    own_text = st.text_area("Your own piece", key=own_key, height=260, placeholder="Start writing here...")
    send_col, next_col = st.columns(2)
    with send_col:
        if st.button("🏟️ Send to the Marking Arena", key=f"{base}_send", use_container_width=True):
            if own_text.strip():
                st.session_state["arena_text"] = own_text.strip()
                st.success("Sent! Open the Marking Arena from the menu to get it marked.")
            else:
                st.warning("Write some text first.")
    with next_col:
        more = any(i not in st.session_state["madlib_done"] for i in ids)
        st.button(
            "🎲 Next text" if more else "🔁 Play one again",
            on_click=_next if more else _replay,
            key=f"{base}_next",
            use_container_width=True,
        )
