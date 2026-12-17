"""Otis / Inky Interactive Corner Mascot for The Writing Adventure (Streamlit).

Drop `otis_mascot.py` and `otis_mascot.png` into the same repo folder as `app.py`,
then call `render_otis_mascot(...)` in `app.py`, outside the sidebar.
"""

import base64
import os
import random
from pathlib import Path
import streamlit as st


# Mapping of visible button labels -> exact NAV_* values used in landing_page.py / app.py
DEFAULT_NAV_TARGETS = {
    "🏠 Home Base": "🏠 Home",
    "🥋 Writing Dojo (Build a Piece)": "🥋 The Writing Dojo",
    "🏟️ Marking Arena (Get Feedback)": "🏟️ Marking Arena",
    "📖 Reading Galaxy": "📖 Reading",
    "📚 Vocabulary Vault": "📚 Vocabulary Vault",
    "✏️ Grammar & Punctuation": "✏️ Grammar & Punctuation",
    "🎭 Language Arts": "🎭 Language Arts",
    "🏆 Progress & Badges": "🏆 Progress & Badges",
}


SECTION_GUIDANCE = {
    "Home": {
        "mood": "wave",
        "headline": "Ready for today's adventure?",
        "tip": "Start in the Writing Dojo to build a story step by step, or jump into the Marking Arena to check work you already wrote!",
        "actions": [
            ("🥋 Start in Writing Dojo", "🥋 The Writing Dojo"),
            ("🏟️ Check Work in Arena", "🏟️ Marking Arena"),
            ("📚 Explore Word Vault", "📚 Vocabulary Vault"),
        ],
    },
    "Writing Dojo": {
        "mood": "bounce",
        "headline": "Building block by block!",
        "tip": "Read the Blueprint & Example WAGOLL first, tick your checklist boxes, and click 'Check' on each part before moving on.",
        "actions": [
            ("🏟️ Ready for Marking Arena", "🏟️ Marking Arena"),
            ("📚 Need Better Words?", "📚 Vocabulary Vault"),
            ("✏️ Check Grammar Rules", "✏️ Grammar & Punctuation"),
        ],
    },
    "Marking Arena": {
        "mood": "celebrate",
        "headline": "Aim for 61+ words!",
        "tip": "Writing 61 words or more unlocks all of my feedback skills. Don't forget to check your suggested next-step lessons below your stars!",
        "actions": [
            ("🥋 Practise in Writing Dojo", "🥋 The Writing Dojo"),
            ("🏆 View My Writing Book", "🏆 Progress & Badges"),
            ("✏️ Fix Grammar & Punctuation", "✏️ Grammar & Punctuation"),
        ],
    },
    "Reading": {
        "mood": "curious",
        "headline": "Read like a writer!",
        "tip": "Notice strong verbs and opening hooks while you read—you can borrow those tricks for your next story.",
        "actions": [
            ("🥋 Try Writing a Story", "🥋 The Writing Dojo"),
            ("📚 Save New Words", "📚 Vocabulary Vault"),
        ],
    },
    "Vocabulary Vault": {
        "mood": "curious",
        "headline": "Collect power words!",
        "tip": "Pick 2 or 3 vivid words from the Vault and try using them in your next Writing Dojo paragraph.",
        "actions": [
            ("🥋 Use Words in Dojo", "🥋 The Writing Dojo"),
            ("🎭 Practise Language Arts", "🎭 Language Arts"),
        ],
    },
    "Grammar & Punctuation": {
        "mood": "nod",
        "headline": "Sharpen your sentences!",
        "tip": "Every completed lesson earns XP toward your next writer rank. Watch those capital letters and full stops!",
        "actions": [
            ("🏟️ Test Skills in Arena", "🏟️ Marking Arena"),
            ("🥋 Write in the Dojo", "🥋 The Writing Dojo"),
        ],
    },
    "Language Arts": {
        "mood": "nod",
        "headline": "Level up your style!",
        "tip": "Similes, metaphors, and strong openers make your writing jump off the page.",
        "actions": [
            ("🥋 Use Style in Dojo", "🥋 The Writing Dojo"),
            ("🏆 Check My XP & Badges", "🏆 Progress & Badges"),
        ],
    },
    "Progress & Badges": {
        "mood": "celebrate",
        "headline": "Look at your progress!",
        "tip": "Open your Writing Book to see past pieces—rewriting an older piece to beat your personal best earns a bonus badge!",
        "actions": [
            ("🥋 Start a New Piece", "🥋 The Writing Dojo"),
            ("🏟️ Beat My Best Score", "🏟️ Marking Arena"),
        ],
    },
}


@st.cache_data(show_spinner=False)
def _load_mascot_data_uri(image_path: str) -> str:
    """Load and base64-encode Otis PNG once so Streamlit never re-reads disk on reruns."""
    p = Path(image_path)
    if not p.is_absolute():
        p = Path(__file__).resolve().parent / p
    if not p.exists():
        return ""
    raw = p.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _detect_section(current_nav: str) -> str:
    nav_str = str(current_nav or "")
    for key in SECTION_GUIDANCE:
        if key.lower() in nav_str.lower():
            return key
    return "Home"


def _pick_mood(section_key: str, xp: int, last_marking: dict | None) -> str:
    """Choose a dynamic movement animation based on what the student just did."""
    if last_marking and section_key == "Marking Arena":
        return "celebrate"
    if xp >= 100 and section_key == "Progress & Badges":
        return "celebrate"
    return SECTION_GUIDANCE.get(section_key, {}).get("mood", "wave")


def _go_to(target: str) -> None:
    """Button callback: runs before the rerun, so the sidebar menu can still be changed."""
    st.session_state["nav_choice"] = target


def render_otis_mascot(
    current_nav: str = "",
    student_name: str = "",
    xp: int = 0,
    last_marking: dict | None = None,
    image_path: str = "otis_mascot.png",
    nav_options: list[str] | None = None,
):
    """Otis in the bottom-right corner: minimised with "Need help?", expands when clicked.

    Call this OUTSIDE any `with st.sidebar:` block.
    """
    data_uri = _load_mascot_data_uri(image_path)
    section_key = _detect_section(current_nav)
    guide = SECTION_GUIDANCE[section_key]
    mood = _pick_mood(section_key, xp, last_marking)
    name = student_name.strip() or "Young Writer"

    headline, tip = guide["headline"], guide["tip"]
    if last_marking and section_key == "Marking Arena":
        headline = f"Awesome effort, {name}!"
        tip = "Check your Two Stars and Next Steps, then pick a lesson or try another piece!"

    speed = "1.6s" if mood == "celebrate" else "3.2s"
    picture = f'url("{data_uri}")' if data_uri else "none"
    owl = '""' if data_uri else '"🦉"'

    with st.container(key="otis_dock"):
        st.markdown(
            f"""<style>
.st-key-otis_dock {{ position: fixed !important; right: 22px; bottom: 22px; width: auto !important; z-index: 999995; }}
.st-key-otis_dock [data-testid="stPopover"] button {{
    display: flex; flex-direction: column; align-items: center; gap: 4px;
    width: 118px; min-height: 0; padding: 8px 8px 10px !important;
    background: transparent !important; color: #4a43b0 !important;
    border: none !important; box-shadow: none !important;
}}
.st-key-otis_dock [data-testid="stPopover"] button p {{ text-shadow: 0 0 4px #fff, 0 0 4px #fff, 0 0 8px #fff; }}
.st-key-otis_dock [data-testid="stPopover"] button [data-testid="stIconMaterial"],
.st-key-otis_dock [data-testid="stPopover"] button svg {{ display: none !important; }}
.st-key-otis_dock [data-testid="stPopover"] button::before {{
    content: {owl}; width: 76px; height: 100px; font-size: 3.6rem;
    background: {picture} center bottom / contain no-repeat;
    animation: otisBob {speed} ease-in-out infinite; transform-origin: bottom center;
}}
.st-key-otis_dock [data-testid="stPopover"] button:hover::before {{ animation-duration: .7s; }}
.st-key-otis_dock [data-testid="stPopover"] button p {{ font-weight: 800; font-size: 1rem; margin: 0; }}
@keyframes otisBob {{
    0%, 100% {{ transform: translateY(0) rotate(0deg); }}
    30% {{ transform: translateY(-6px) rotate(-4deg); }}
    65% {{ transform: translateY(-2px) rotate(4deg); }}
}}
@media (max-width: 700px) {{
    .st-key-otis_dock {{ right: 10px; bottom: 10px; }}
    .st-key-otis_dock [data-testid="stPopover"] button {{ width: 96px; }}
    .st-key-otis_dock [data-testid="stPopover"] button::before {{ width: 56px; height: 74px; }}
}}
</style>""",
            unsafe_allow_html=True,
        )
        with st.popover("Need help?"):
            st.markdown(f"**🦉 Otis: {headline}**")
            st.write(tip)
            for i, (label, target) in enumerate(guide["actions"]):
                for opt in nav_options or []:
                    if target.split(" ", 1)[-1].lower() in str(opt).lower():
                        target = str(opt)
                        break
                st.button(label, key=f"otis_go_{i}", on_click=_go_to, args=(target,), use_container_width=True)
