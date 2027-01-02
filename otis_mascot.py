"""Otis the Owl, the app's mascot and writing coach.

  * render_otis_mascot(...)  Otis in the lower right corner of the screen, on every page. Tap him for a tip
                             and shortcuts to other sections.
  * otis_face(size)          Otis's face as a small round picture, for speech bubbles and banners.
  * otis_uri()               the picture itself as a data address (used by the Home map).

The artwork is otis_mascot.png, in the same folder as this file. If it is missing, an owl emoji is used
instead, so nothing breaks. Call render_otis_mascot from the main page, never inside `with st.sidebar`:
the sidebar slides, and it would carry Otis along with it.
"""
import base64
import html
import inspect
import re
from io import BytesIO
from pathlib import Path

import streamlit as st

from landing_page import (
    NAV_ARENA, NAV_DOJO, NAV_GAMES, NAV_GRAMMAR, NAV_GYM, NAV_HOME, NAV_LANGUAGE, NAV_PROGRESS, NAV_READING,
    NAV_SPELLING, NAV_VAULT,
)

IMAGE = Path(__file__).resolve().parent / "otis_mascot.png"

# What Otis says in each section, and where his buttons go: (mood, headline, tip, [(button, section), ...])
GUIDE = {
    NAV_HOME: ("wave", "Ready for today's adventure?",
               "Start in the Writing Dojo to build a story step by step, or go to the Marking Arena with something you already wrote!",
               [("🥋 Start in the Writing Dojo", NAV_DOJO), ("🏟️ Get my writing marked", NAV_ARENA), ("🎮 Play a game", NAV_GAMES)]),
    NAV_DOJO: ("bounce", "One part at a time!",
               "Just write one part at a time. If you get stuck, tap Cheat code or Word ideas under the box, and let me check each part before you move on.",
               [("🏟️ Get my writing marked", NAV_ARENA), ("📚 Find better words", NAV_VAULT), ("✏️ Check a grammar rule", NAV_GRAMMAR)]),
    NAV_ARENA: ("bounce", "Aim for a longer piece!",
                "Reach the word goal shown in the writing box so I can see all of your skills. Read your work out loud once before you send it.",
                [("🥋 Build a piece in the Dojo", NAV_DOJO), ("🏆 Open my Writing Book", NAV_PROGRESS), ("✏️ Practise grammar", NAV_GRAMMAR)]),
    NAV_READING: ("wave", "Read like a writer!",
                  "Look for strong verbs and exciting openings while you read. You can borrow those tricks for your next story.",
                  [("🥋 Write my own story", NAV_DOJO), ("📚 Save new words", NAV_VAULT)]),
    NAV_VAULT: ("wave", "Collect power words!",
                "Pick 2 or 3 words you love and use them in your next paragraph.",
                [("🥋 Use my words in the Dojo", NAV_DOJO), ("🎭 Explore Language Arts", NAV_LANGUAGE)]),
    NAV_GRAMMAR: ("nod", "Sharpen your sentences!",
                  "Every new lesson you finish earns XP. Watch those capital letters and full stops!",
                  [("🏋️ Train in the Sentence Gym", NAV_GYM), ("🏟️ Test my skills in the Arena", NAV_ARENA)]),
    NAV_LANGUAGE: ("nod", "Level up your style!",
                   "Similes, metaphors and strong openings make your writing jump off the page.",
                   [("🥋 Try it in the Dojo", NAV_DOJO), ("📚 Collect more words", NAV_VAULT)]),
    NAV_GYM: ("bounce", "Warm up those sentences!",
              "Join short, choppy sentences with a linking word, then read the new one out loud. Does it flow?",
              [("🥋 Use it in the Dojo", NAV_DOJO), ("✏️ Check a grammar rule", NAV_GRAMMAR)]),
    NAV_SPELLING: ("nod", "Listen for the sounds!",
                   "Read the rule first, then say each word slowly and listen for every sound before you spell it.",
                   [("🎮 Play a spelling game", NAV_GAMES), ("📚 Collect new words", NAV_VAULT)]),
    NAV_GAMES: ("bounce", "Game time!",
                "Every game practises a real writing skill. Try one you haven't played before!",
                [("🥋 Write something new", NAV_DOJO), ("🏆 See my badges", NAV_PROGRESS)]),
    NAV_PROGRESS: ("celebrate", "Look how far you've come!",
                   "Open your Writing Book and improve an older piece. Beat your best score to earn bonus XP!",
                   [("🥋 Start a new piece", NAV_DOJO), ("🏟️ Beat my best score", NAV_ARENA)]),
}


# ------------------------------------------------------------------
# The artwork
# ------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _picture(path, changed, height, face):
    """The picture, shrunk to the size it is shown at, as a data address."""
    from PIL import Image
    img = Image.open(path).convert("RGBA")
    if face:                                  # the top square: his head
        side = min(img.size)
        img = img.crop((0, 0, side, side))
    img.thumbnail((height * 2, height))
    buf = BytesIO()
    img.save(buf, format="WEBP", quality=86)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def otis_uri(height=280, face=False):
    """Otis's picture, or "" if the file is missing."""
    try:
        return _picture(str(IMAGE), IMAGE.stat().st_mtime, height, face)
    except Exception as exc:
        print(f"[otis] mascot picture unavailable, using the emoji: {exc}")
        return ""


def otis_face(size="3.4rem"):
    """Otis's face in a white circle (HTML), or the owl emoji if the picture is missing."""
    uri = otis_uri(140, face=True)
    if not uri:
        return f'<span style="font-size:calc({size} * .75);line-height:1;">🦉</span>'
    return (f'<img src="{uri}" alt="Otis the Owl" style="width:{size};height:{size};flex:none;display:block;'
            'object-fit:cover;background:#fff;border:3px solid #fff;border-radius:50%;box-shadow:0 3px 10px rgba(20,16,60,.22);">')


# ------------------------------------------------------------------
# Otis in the corner
# ------------------------------------------------------------------
_CSS = """
<style>
/* Fixed to the screen, so he stays in the lower right corner while the page scrolls. He sits under the open menu. */
[data-testid="stLayoutWrapper"]:has(> .st-key-otis_dock) { position: absolute; width: 0; height: 0; }
.st-key-otis_dock { position: fixed !important; right: 0; bottom: 0; z-index: 999980; width: auto !important; gap: 0 !important;
  display: flex; flex-direction: column; align-items: flex-end; pointer-events: none; }
.st-key-otis_dock > * { width: auto !important; }
.otis-nudge { background: #fffdf7; color: #2b2a4a; border: 2px solid var(--accent); border-radius: 16px 16px 4px 16px; padding: 6px 12px;
  margin: 0 14px 6px 0; max-width: 220px; font-weight: 800; font-size: .88rem; line-height: 1.3; box-shadow: 0 8px 20px rgba(20,16,60,.22);
  animation: otisNudge 7s ease forwards; }
.st-key-otis_dock [data-testid="stPopover"] { pointer-events: auto; width: auto !important; }
.st-key-otis_dock [data-testid="stPopover"] button { width: __W__px !important; height: __H__px !important; min-height: 0 !important; padding: 0 !important;
  border: 0 !important; border-radius: 24px 0 0 0 !important; box-shadow: none !important; background: transparent !important;
  position: relative; transform: none !important; }
/* The picture moves, the button under it stays still, so it is always easy to tap. */
.st-key-otis_dock [data-testid="stPopover"] button::before { content: ""; position: absolute; inset: 0; background: __ART__;
  filter: drop-shadow(0 6px 10px rgba(18,14,58,.3)); transform-origin: bottom center; transition: filter .15s ease; }
.st-key-otis_dock [data-testid="stPopover"] button > * { __LABEL__ }
.st-key-otis_dock [data-testid="stPopover"] button:hover::before { filter: drop-shadow(0 8px 14px rgba(18,14,58,.45)) brightness(1.04); }
.otis-title { font-family: 'Baloo 2', cursive; font-weight: 800; font-size: 1.15rem; line-height: 1.2; color: var(--accent-dark); }
.otis-tip { color: #2b2a4a; font-size: .98rem; line-height: 1.45; margin-top: .25rem; }
[data-testid="stPopoverBody"]:has(.otis-title) { width: min(320px, calc(100vw - 2rem)); background: #fffdf8 !important;
  border: 2px solid var(--accent) !important; border-radius: 20px !important; }
.st-key-otis_dock:has(.otis-wave) [data-testid="stPopover"] button::before { animation: otisBob 3.6s ease-in-out infinite; }
.st-key-otis_dock:has(.otis-bounce) [data-testid="stPopover"] button::before { animation: otisHop 2.8s ease-in-out infinite; }
.st-key-otis_dock:has(.otis-nod) [data-testid="stPopover"] button::before { animation: otisNod 3s ease-in-out infinite; }
.st-key-otis_dock:has(.otis-celebrate) [data-testid="stPopover"] button::before { animation: otisParty 1.7s ease-in-out infinite; }
@keyframes otisNudge { 0% { opacity: 0; transform: translateY(8px); } 6%, 88% { opacity: 1; transform: none; } 100% { opacity: 0; visibility: hidden; } }
@keyframes otisBob { 0%, 100% { transform: translateY(6px); } 50% { transform: translateY(0) rotate(-2deg); } }
@keyframes otisHop { 0%, 60%, 100% { transform: translateY(8px); } 30% { transform: translateY(-4px); } }
@keyframes otisNod { 0%, 100% { transform: translateY(6px); } 50% { transform: translateY(6px) rotate(-4deg); } }
@keyframes otisParty { 0%, 100% { transform: translateY(8px); } 25% { transform: translateY(-4px) rotate(-5deg); } 60% { transform: translateY(0) rotate(4deg); } }
@media (max-width: 700px) {
  .otis-nudge { display: none; }
  .st-key-otis_dock [data-testid="stPopover"] button { width: calc(__W__px * .68) !important; height: calc(__H__px * .68) !important; }
  /* room to scroll the last buttons clear of Otis */
  .block-container, [data-testid="stMainBlockContainer"] { padding-bottom: 7rem !important; }
}
</style>
"""


def render_otis_mascot(current_nav, go_to, student_name="", xp=0, last_marking=None):
    """Otis in the lower right corner, with a tip for this section and buttons to other sections.

    current_nav : the section on screen (one of landing_page.NAV_OPTIONS)
    go_to       : landing_page.go_to, called with a section name when a button is pressed
    last_marking: the latest marking result, so Otis can celebrate it
    """
    mood, headline, tip, actions = GUIDE.get(current_nav, GUIDE[NAV_HOME])
    name = str(student_name or "").strip()
    if last_marking and current_nav == NAV_ARENA:
        mood, headline = "celebrate", f"Awesome effort, {name}!" if name else "Awesome effort!"
        tip = "Read your two stars and your next steps, then pick a lesson or try another piece."
    elif xp and current_nav in (NAV_HOME, NAV_PROGRESS):
        tip = f"You have {xp} XP so far! {tip}"

    uri = otis_uri()
    css = _CSS.replace("__W__", "118").replace("__H__", "148")
    css = css.replace("__ART__", f'url("{uri}") right bottom / contain no-repeat' if uri else "transparent")
    # The label stays in the page for screen readers, but is not drawn over the picture.
    css = css.replace("__LABEL__", "opacity: 0 !important;" if uri else "font-size: 3.4rem !important;")
    st.markdown(css, unsafe_allow_html=True)

    slug = re.sub(r"[^A-Za-z0-9]", "", str(current_nav)) or "Home"
    keyed = {"key": f"otis_pop_{slug}"} if "key" in inspect.signature(st.popover).parameters else {}   # closes him after a move
    with st.container(key="otis_dock"):
        st.markdown(
            f'<div class="otis-nudge otis-{mood}">Need a hand{", " + html.escape(name) if name else ""}?</div>',
            unsafe_allow_html=True,
        )
        with st.popover("Ask Otis for help" if uri else "🦉", **keyed):
            st.markdown(
                f'<div class="otis-title">Otis says: {html.escape(headline)}</div><div class="otis-tip">{html.escape(tip)}</div>',
                unsafe_allow_html=True,
            )
            for n, (label, target) in enumerate(actions):
                st.button(label, key=f"otis_go_{slug}_{n}", use_container_width=True, on_click=go_to, args=(target,))
