"""Otis Interactive Corner Mascot for The Writing Adventure (Streamlit)."""

import base64
import html
from pathlib import Path
import streamlit as st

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
        "tip": "Writing 61 words or more unlocks all of my feedback skills. Check your next steps below your stars!",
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
    p = Path(image_path)
    if not p.is_absolute():
        p = Path(__file__).resolve().parent / p
    if not p.exists():
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _detect_section(current_nav: str) -> str:
    nav_str = str(current_nav or "")
    for key in SECTION_GUIDANCE:
        if key.lower() in nav_str.lower():
            return key
    return "Home"


def _pick_mood(section_key: str, xp: int, last_marking: dict | None) -> str:
    if last_marking and section_key == "Marking Arena":
        return "celebrate"
    if xp >= 100 and section_key == "Progress & Badges":
        return "celebrate"
    return SECTION_GUIDANCE.get(section_key, {}).get("mood", "wave")


def _resolve_target(target_nav: str, nav_options: list[str] | None) -> str:
    if not nav_options:
        return target_nav
    for opt in nav_options:
        if str(opt).strip() == target_nav:
            return str(opt)
    tail = target_nav.split(" ", 1)[-1].lower()
    for opt in nav_options:
        if tail in str(opt).lower():
            return str(opt)
    return target_nav


def render_otis_mascot(
    current_nav: str = "",
    student_name: str = "",
    xp: int = 0,
    last_marking: dict | None = None,
    image_path: str = "otis_mascot.png",
    nav_options: list[str] | None = None,
):
    """Render Otis in the bottom-right corner with animations and native Streamlit navigation."""
    st.session_state.setdefault("otis_open", False)

    data_uri = _load_mascot_data_uri(image_path)
    section_key = _detect_section(current_nav)
    guide = SECTION_GUIDANCE.get(section_key, SECTION_GUIDANCE["Home"])
    mood = _pick_mood(section_key, xp, last_marking)

    clean_name = html.escape(student_name.strip()) if student_name and student_name.strip() else "Young Writer"
    headline = html.escape(guide["headline"])
    tip = html.escape(guide["tip"])

    if last_marking and section_key == "Marking Arena":
        headline = f"Awesome effort, {clean_name}!"
        tip = "Check your Two Stars and Next Steps above, then pick a lesson below or try another piece!"
    elif xp > 0:
        tip = f"You have {xp} XP so far, {clean_name}! " + tip

    mascot_img = (
        f'<img src="{data_uri}" alt="Otis the Owl" class="otis-fixed-img otis-anim-{mood}" />'
        if data_uri
        else f'<div class="otis-fixed-img otis-anim-{mood}" style="font-size:3.5rem;line-height:84px;text-align:center;">🦉</div>'
    )

    # Fixed bottom-right visual mascot (pure CSS animation—no JS required)
    st.markdown(
        f"""
        <style>
          #otis-visual-badge {{
            position: fixed;
            bottom: 18px;
            right: 22px;
            z-index: 999998;
            pointer-events: none;
            display: flex;
            flex-direction: column;
            align-items: flex-end;
            gap: 6px;
          }}
          #otis-visual-pill {{
            background: #fffdf7;
            color: #2b2a4a;
            border: 2px solid var(--accent, #6b63d9);
            border-radius: 14px 14px 4px 14px;
            padding: 5px 10px;
            font-size: 0.8rem;
            font-weight: 800;
            box-shadow: 0 6px 16px rgba(20, 16, 60, 0.22);
          }}
          .otis-fixed-img {{
            width: 84px;
            height: 88px;
            object-fit: contain;
            filter: drop-shadow(0 8px 14px rgba(18, 14, 58, 0.32));
            transform-origin: bottom center;
          }}
          .otis-anim-wave, .otis-anim-curious {{
            animation: otisBob 3.2s ease-in-out infinite;
          }}
          .otis-anim-bounce {{
            animation: otisHop 2.4s ease-in-out infinite;
          }}
          .otis-anim-celebrate {{
            animation: otisWiggle 1.5s ease-in-out infinite;
          }}
          .otis-anim-nod {{
            animation: otisNod 2.6s ease-in-out infinite;
          }}
          @keyframes otisBob {{
            0%, 100% {{ transform: translateY(0px) rotate(0deg); }}
            50% {{ transform: translateY(-6px) rotate(3deg); }}
          }}
          @keyframes otisHop {{
            0%, 100% {{ transform: translateY(0px) scale(1, 1); }}
            40% {{ transform: translateY(-12px) scale(0.96, 1.05); }}
          }}
          @keyframes otisWiggle {{
            0%, 100% {{ transform: translateY(0px) rotate(0deg); }}
            25% {{ transform: translateY(-9px) rotate(-7deg); }}
            75% {{ transform: translateY(-9px) rotate(7deg); }}
          }}
          @keyframes otisNod {{
            0%, 100% {{ transform: rotate(0deg); }}
            50% {{ transform: rotate(5deg) translateY(-3px); }}
          }}
        </style>
        <div id="otis-visual-badge">
          <div id="otis-visual-pill">🦉 Otis • {clean_name}</div>
          {mascot_img}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Interactive control bar anchored cleanly in the bottom-right so students can open/close & navigate
    with st.container():
        toggle_label = "✕ Close Otis" if st.session_state["otis_open"] else "🦉 Ask Otis"
        if st.button(toggle_label, key="otis_toggle_btn"):
            st.session_state["otis_open"] = not st.session_state["otis_open"]
            st.rerun()

        if st.session_state["otis_open"]:
            st.markdown(f"**🦉 {headline}**")
            st.caption(tip)
            for idx, (btn_label, raw_target) in enumerate(guide["actions"]):
                resolved = _resolve_target(raw_target, nav_options)
                if st.button(btn_label, key=f"otis_go_{section_key}_{idx}", use_container_width=True):
                    st.session_state["nav_choice"] = resolved
                    st.session_state["otis_open"] = False
                    st.rerun()