"""The Writing Dojo's "What shall we write?" pop-up.

One tap on a card picks the kind of writing, and the page behind it is then only the writing. The choice is kept in
session_state["dojo_pick"], which is saved with the child's work, so they come back to the same piece.

The draft names (state_prefix) are the same as before the pop-up existed, so nobody's saved writing is lost.
"""
import re

import streamlit as st

from writing_tutor import FICTION_STYLES, NON_FICTION_SUBGENRES, PERSUASIVE_LAYOUTS, SUBGENRE_ICONS

PICK = "dojo_pick"
PERSUASIVE, BIO = "Persuasive Writing", "Biography/Autobiography"
MORE_ICONS = {
    "Biography": "👤", "Autobiography": "🪞", "PEEL Paragraphs": "🧅", "DAFOREST Persuasion": "📣", "Paragraph Sandwich": "🥪",
    "5Ws and H": "❓", "Headlines and Subheadings": "🗞️", "Instruction Language": "👉", "Formal and Informal Tone": "🎩",
    "Article": "📰", "Leaflet": "📃", "Speech": "🎤", "Letter": "✉️", "Advertisement": "📺",
}
SHORT = {   # names that are too long for a card
    "Non-chronological Report": "Information Report", "Discussion (Balanced Argument)": "Balanced Argument",
    "Traditional Tales / Fairy Tales": "Fairy Tales", "Explanatory": "Explanation", "Instructional Writing": "Instructions",
    "Texts with Dilemmas": "Dilemma Stories", "Hooks and opening sentences": "Hooks and openings",
    "Building Suspense & Tension": "Suspense", "Problem & Conflict Starters": "Story problems",
    "Circular & Reflective Endings": "Endings",
}

PICKER_CSS = """
<style>
[data-testid="stDialog"] > div:has([role="dialog"]) { max-width: min(900px, calc(100% - 32px)) !important; margin-left: auto !important; margin-right: auto !important; border-radius: 26px !important; }
[data-testid="stDialog"] [role="dialog"] { background: #fffdf8 !important; border-radius: 26px !important; width: 100% !important; min-width: 0 !important; }
[data-testid="stDialog"] [role="dialog"] > div, [data-testid="stDialog"] [data-testid="stTabs"] { min-width: 0 !important; max-width: 100% !important; }
[class*="st-key-pickcard_"] button { min-height: 74px !important; border-radius: 18px !important; }
[class*="st-key-pickcard_"] button p { font-size: 1.06rem !important; line-height: 1.25 !important; text-align: center; }
@media (max-width: 700px) { [class*="st-key-pickcard_"] button { min-height: 56px !important; } }
</style>
"""


def icon_for(subgenre):
    name = str(subgenre)
    return MORE_ICONS.get(name.split("::")[-1]) or SUBGENRE_ICONS.get(name.split("::")[0], "✨")


def name_for(subgenre):
    """The short, friendly name of a kind of writing."""
    base, _, layout = str(subgenre).partition("::")
    return f"Persuasive {layout}" if layout else SHORT.get(base, base)


def state_prefix(genre, subgenre):
    return re.sub(r"[^a-zA-Z0-9_]", "_", f"{genre}_{subgenre}")


def _all_kinds():
    """Every (genre, subgenre) that can be written block by block."""
    for groups, genre in ((FICTION_STYLES, "Fiction"), (NON_FICTION_SUBGENRES, "Non-Fiction")):
        for names in groups.values():
            for name in names:
                if name == PERSUASIVE:
                    yield from ((genre, f"{PERSUASIVE}::{layout}") for layout in PERSUASIVE_LAYOUTS)
                elif name == BIO:
                    yield from ((genre, "Biography"), (genre, "Autobiography"))
                else:
                    yield genre, name


def is_skill(subgenre):
    return subgenre in FICTION_STYLES["Skills"] or subgenre in NON_FICTION_SUBGENRES["Skills"]


def started_pieces():
    """Pieces with some writing in them: [(genre, subgenre, words)], the longest first."""
    out = []
    for genre, sub in _all_kinds():
        start = f"draft_{state_prefix(genre, sub)}_step_"
        words = sum(len(str(v or "").split()) for k, v in st.session_state.items() if str(k).startswith(start))
        if words:
            out.append((genre, sub, words))
    return sorted(out, key=lambda p: -p[2])


def _from_old_menus():
    """A child who was in the middle of a piece before the pop-up existed goes straight back to it."""
    ss = st.session_state
    genre = ss.get("dojo_genre")
    if genre not in ("Fiction", "Non-Fiction"):
        return None
    groups, tag = (FICTION_STYLES, "fic") if genre == "Fiction" else (NON_FICTION_SUBGENRES, "nf")
    cat = ss.get(f"dojo_{tag}_cat", next(iter(groups)))
    sub = ss.get(f"dojo_{tag}_type_" + re.sub(r"[^a-zA-Z0-9]", "_", str(cat)))
    if sub == BIO:
        sub = ss.get("dojo_bio", "Autobiography")
    elif sub == PERSUASIVE:
        sub = f"{PERSUASIVE}::{ss.get('dojo_layout', PERSUASIVE_LAYOUTS[0])}"
    return next(({"genre": g, "subgenre": s, "gaps": False} for g, s, _ in started_pieces() if (g, s) == (genre, sub)), None)


def current_pick():
    """{"genre", "subgenre", "gaps"} or None when nothing is chosen yet."""
    pick = st.session_state.get(PICK)
    if isinstance(pick, dict):
        kind = (pick.get("genre"), pick.get("subgenre"))
        if kind in set(_all_kinds()) or (pick.get("gaps") and kind == ("Non-Fiction", PERSUASIVE)):
            return pick
        st.session_state.pop(PICK, None)
    pick = _from_old_menus()
    if pick:
        st.session_state[PICK] = pick
    return pick


def _choose(genre, subgenre, gaps=False):
    st.session_state[PICK] = {"genre": genre, "subgenre": subgenre, "gaps": gaps}
    st.rerun()


def _cards(items, tag):
    """items: [(genre, subgenre, gaps)]"""
    cols = st.columns(3)
    for n, (genre, sub, gaps) in enumerate(items):
        with cols[n % 3], st.container(key=f"pickcard_{tag}_{n}"):
            if st.button(f"{icon_for(sub)} {name_for(sub)}", key=f"pick_{tag}_{n}", use_container_width=True):
                if sub == PERSUASIVE and not gaps:
                    st.session_state["_dojo_layouts"] = True
                    st.rerun(scope="fragment")
                _choose(genre, sub, gaps)


def _kinds(groups, genre, gaps=False):
    out = []
    for name in groups:
        out += [(genre, n, gaps) for n in (("Biography", "Autobiography") if name == BIO else (name,))]
    return out


@st.dialog("What shall we write today?", width="large")
def show_picker():
    st.markdown(PICKER_CSS, unsafe_allow_html=True)
    if st.session_state.get("_dojo_layouts"):
        st.markdown("**📣 Persuasive writing.** What will it be?")
        _cards([("Non-Fiction", f"{PERSUASIVE}::{layout}", False) for layout in PERSUASIVE_LAYOUTS], "layout")
        if st.button("← Back", key="pick_back"):
            st.session_state["_dojo_layouts"] = False
            st.rerun(scope="fragment")
        return
    started = started_pieces()[:3]
    if started:
        st.markdown("**✏️ Carry on with a piece you started**")
        cols = st.columns(3)
        for n, (genre, sub, words) in enumerate(started):
            with cols[n], st.container(key=f"pickcard_go_{n}"):
                if st.button(f"{icon_for(sub)} {name_for(sub)} ({words} word{'s' if words != 1 else ''})", key=f"pick_go_{n}",
                             type="primary", use_container_width=True):
                    _choose(genre, sub)
    story, facts, skill, gaps = st.tabs(["📖 Stories", "📰 Facts and opinions", "💪 Practise a skill", "🧩 Fill the gaps"])
    with story:
        _cards(_kinds(FICTION_STYLES["Genres"], "Fiction"), "story")
    with facts:
        _cards(_kinds(NON_FICTION_SUBGENRES["Genres"], "Non-Fiction"), "facts")
    with skill:
        st.caption("Short practice on one thing at a time.")
        _cards(_kinds(FICTION_STYLES["Skills"], "Fiction") + _kinds(NON_FICTION_SUBGENRES["Skills"], "Non-Fiction"), "skill")
    with gaps:
        st.caption("Choose the best words to finish a model text, then write your own.")
        _cards(_kinds(FICTION_STYLES["Genres"], "Fiction", True) + _kinds(NON_FICTION_SUBGENRES["Genres"], "Non-Fiction", True), "gaps")


def open_picker():
    """Ask for the pop-up on this run (also used as a button callback)."""
    st.session_state["_dojo_open"] = True
    st.session_state["_dojo_layouts"] = False


def picker_if_asked():
    """Draw the pop-up once after open_picker(). Closing it must not bring it straight back."""
    if st.session_state.pop("_dojo_open", False):
        show_picker()
