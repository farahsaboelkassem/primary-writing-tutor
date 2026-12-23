"""The Game Arena: a hub of learning mini-games. Add a new game by adding one entry to GAMES."""
import html
import importlib

import streamlit as st

import game_common as gc
import ink_quest

GAMES = [
    {
        "id": "ink_quest", "icon": "🦉", "title": "Inky's Ink-Quest", "tag": "Platform adventure", "accent": "#6d28d9",
        "blurb": "Run, jump and power up by answering grammar, spelling and word questions. Beat the boss at the end of each world!",
    },
    {
        "id": "sentence_powerup", "module": "sentence_powerup", "func": "render_sentence_powerup_game",
        "icon": "⚡", "title": "Power-Up Sentences", "tag": "Sentence power-ups", "accent": "#dc2626",
        "blurb": "Pip is asleep because the sentences are plain! Tap the power-ups that make each sentence stronger and wake Pip up.",
    },
    {
        "id": "peel_builder", "module": "peel_builder", "func": "render_peel_builder_game",
        "icon": "🏗️", "title": "PEEL Paragraph Builder", "tag": "Paragraph building", "accent": "#2563eb",
        "blurb": "Build a strong paragraph one sentence at a time: Point, Evidence, Explanation and Link. Watch out for weak sentences!",
    },
    {
        "id": "shades", "module": "thermometer_game", "func": "render_shades_thermometer",
        "icon": "🌡️", "title": "Ink Thermometer", "tag": "Shades of meaning", "accent": "#f59e0b",
        "blurb": "Sort words from mildest to strongest, then choose the exact shade that fits the story.",
    },
    {
        "id": "clue_hunter", "module": "clue_hunter", "func": "render_clue_hunter",
        "icon": "🕵️", "title": "Detective Otis: Clue Hunter", "tag": "Inference & proof", "accent": "#0f766e",
        "blurb": "Read between the lines to crack the case, then pin the sentence that proves it!",
    },
    {
        "id": "spelling_ducks", "module": "spelling_ducks", "func": "render_spelling_ducks_game",
        "icon": "🦆", "title": "Spelling Ducks", "tag": "Spelling & sounds", "accent": "#16a34a",
        "blurb": "Read the sentence and tap the duck with the right spelling. Master tricky sounds like tion, ful and ck, plus homophones!",
    },
    {
        "id": "word_cracker", "module": "word_cracker", "func": "render_word_cracker",
        "icon": "🔤", "title": "Word Cracker", "tag": "Word guessing", "accent": "#0284c7",
        "blurb": "Crack the hidden word in six tries! Play with point-scoring words or your own saved vocabulary lists.",
    },
    {
        "id": "hangman_heroes", "module": "hangman_heroes", "func": "render_hangman_heroes",
        "icon": "🎯", "title": "Hangman Heroes", "tag": "Words & phrases", "accent": "#be185d",
        "blurb": "Guess the letters before you run out of lives. Practise key phrases, tricky words and the words you have saved!",
    },
]

_ACCENT_RULES = "\n".join(
    f'.st-key-gamecard_{g["id"]} {{ --accent:{g.get("accent", "#6d28d9")}; }}' for g in GAMES
)

ARENA_CSS = """
<style>
[class*="st-key-gamecard_"] { background:#fffdf7; border:2px solid #d9d2f5; border-top:7px solid var(--accent, #6d28d9); border-radius:18px;
  padding:.6rem .9rem .8rem; box-shadow:0 6px 18px rgba(0,0,0,.25); }
.gc-icon { font-size:2.2rem; line-height:1; }
.gc-title { font-family:'Fredoka','Baloo 2',sans-serif; font-weight:700; font-size:1.15rem; color:#2b2a4a; margin-top:.2rem; }
.gc-tag { display:inline-block; background:#efe9ff; color:#3d3499; font-size:.72rem; font-weight:800; border-radius:999px; padding:.05rem .6rem; margin:.15rem 0 .35rem; }
.gc-blurb { color:#5b5a73; font-size:.95rem; line-height:1.4; min-height:3.6rem; }
.gc-soon { opacity:.8; }
""" + _ACCENT_RULES + "\n</style>\n"


def _open(game_id):
    st.session_state["games_current"] = game_id


def _close():
    st.session_state.pop("games_current", None)


def _bridge_supabase(db):
    """The new games read st.session_state['supabase']; share the app's client if it is one."""
    if db is not None and hasattr(db, "table") and "supabase" not in st.session_state:
        st.session_state["supabase"] = db


def _game_award(game, db, student_id, award_xp, log_activity):
    """The XP function the mini-games use. Games share ONE daily limit, counted from the child's account
    (so refreshing the page cannot reset it), and every payment is written to their activity log."""
    def pay(points, badge=None):
        if not callable(award_xp):
            return 0
        left = max(0, ink_quest.DAILY_GAME_XP - ink_quest._xp_today(db, student_id))
        n = min(int(points), left)
        if n <= 0:
            return 0
        award_xp(n)
        if callable(log_activity):
            log_activity("game", "Game Arena", game["title"], genre_or_skill=game["id"], xp_earned=n)
        return n
    return pay


def _render_game(game, db, student_id, age_band, award_xp, log_activity):
    if game["id"] == "ink_quest":
        ink_quest.render_ink_quest(db, student_id, age_band, award_xp=award_xp, log_activity=log_activity)
        return
    try:
        render = getattr(importlib.import_module(game["module"]), game["func"])
    except Exception as exc:  # one broken game must not take down the whole arena
        st.error("This game can't load right now. Please try another one!")
        st.caption(f"Teacher note: {type(exc).__name__}: {exc}")
        return
    render(age_band=age_band, award_xp=_game_award(game, db, student_id, award_xp, log_activity),
           student_id=student_id, log_activity=log_activity)


def render_games_arena(db, student_id, age_band, bubble=None, award_xp=None, log_activity=None):
    _bridge_supabase(db)
    current = st.session_state.get("games_current")
    if current not in {g["id"] for g in GAMES}:
        current = None

    if current is None:
        if callable(bubble):
            bubble("Welcome to the Game Arena! Pick a game, practise your skills and win bonus XP.", "🎮")
        st.markdown(ARENA_CSS, unsafe_allow_html=True)
        st.markdown("### 🎮 Choose a game")
        cols = st.columns(3)
        for n, game in enumerate(GAMES):
            with cols[n % 3]:
                with st.container(key=f"gamecard_{game['id']}"):
                    st.markdown(
                        f'<div class="gc-icon">{game["icon"]}</div><div class="gc-title">{html.escape(game["title"])}</div>'
                        f'<div class="gc-tag">{html.escape(game["tag"])}</div><div class="gc-blurb">{html.escape(game["blurb"])}</div>',
                        unsafe_allow_html=True,
                    )
                    st.button("▶ Play", key=f"play_{game['id']}", type="primary", use_container_width=True,
                              on_click=_open, args=(game["id"],))
        with cols[len(GAMES) % 3]:
            with st.container(key="gamecard_soon"):
                st.markdown(
                    '<div class="gc-soon"><div class="gc-icon">✨</div><div class="gc-title">More games coming soon</div>'
                    '<div class="gc-blurb">New challenges are on their way. Check back often!</div></div>',
                    unsafe_allow_html=True,
                )
        st.caption(f"You can earn up to {ink_quest.DAILY_GAME_XP} bonus XP from games each day "
                   f"(so far today: {max(gc.xp_earned_today(), ink_quest._xp_today(db, student_id))}). The lessons are still the best way to build your skills!")
        return

    st.button("← Back to all games", key="games_back", on_click=_close)
    game = next(g for g in GAMES if g["id"] == current)
    st.markdown(f"### {game['icon']} {html.escape(game['title'])}")
    _render_game(game, db, student_id, age_band, award_xp, log_activity)
