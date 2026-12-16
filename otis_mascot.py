"""Otis Interactive Corner Mascot for The Writing Adventure (Streamlit)."""

import base64
import html
import random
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

def render_otis_mascot(
    current_nav: str = "",
    student_name: str = "",
    xp: int = 0,
    last_marking: dict | None = None,
    image_path: str = "otis_mascot.png",
    nav_options: list[str] | None = None,
):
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
    elif xp > 0 and random.random() < 0.25:
        tip = f"You have {xp} XP so far, {clean_name}! " + tip

    buttons_html = "".join(
        f'<button type="button" class="otis-action-btn" data-nav="{html.escape(target)}">{html.escape(label)}</button>'
        for label, target in guide["actions"]
    )

    mascot_visual = (
        f'<img src="{data_uri}" alt="Otis the Owl" class="otis-sprite" />'
        if data_uri
        else '<span class="otis-emoji-fallback">🦉</span>'
    )

    st.html(
        f"""
        <style>
          #otis-dock {{
            position: fixed;
            bottom: 20px;
            right: 22px;
            z-index: 2147483000;
            font-family: 'Nunito', system-ui, sans-serif;
            display: flex;
            flex-direction: column;
            align-items: flex-end;
            pointer-events: none;
          }}
          #otis-nudge {{
            pointer-events: auto;
            background: #fffdf7;
            color: #2b2a4a;
            border: 2px solid var(--accent, #6b63d9);
            border-radius: 16px 16px 4px 16px;
            padding: 7px 12px;
            margin-bottom: 8px;
            font-size: 0.85rem;
            font-weight: 800;
            box-shadow: 0 8px 20px rgba(20, 16, 60, 0.22);
            cursor: pointer;
            max-width: 220px;
          }}
          #otis-dock.otis-open #otis-nudge {{ display: none; }}
          #otis-card {{
            pointer-events: auto;
            width: 295px;
            background: #fffdf8;
            border: 2px solid var(--accent, #6b63d9);
            border-radius: 22px;
            padding: 15px 16px;
            margin-bottom: 10px;
            box-shadow: 0 18px 40px rgba(15, 12, 50, 0.28);
            display: none;
          }}
          #otis-dock.otis-open #otis-card {{ display: block; }}
          .otis-card-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
          .otis-card-title {{ font-family: 'Baloo 2', cursive; font-weight: 800; font-size: 1.05rem; color: var(--accent-dark, #4a43b0); }}
          .otis-close-btn {{ background: var(--accent-soft, #eeecff); border: none; color: var(--accent-dark, #4a43b0); width: 26px; height: 26px; border-radius: 50%; font-weight: 800; cursor: pointer; }}
          .otis-card-tip {{ font-size: 0.92rem; line-height: 1.45; color: #2b2a4a; margin: 0 0 10px 0; }}
          .otis-actions {{ display: flex; flex-direction: column; gap: 6px; }}
          .otis-action-btn {{
            width: 100%; text-align: left; background: var(--accent-soft, #eeecff); color: var(--accent-dark, #4a43b0);
            border: 1.5px solid transparent; border-radius: 12px; padding: 8px 11px;
            font-family: 'Baloo 2', cursive; font-weight: 700; font-size: 0.94rem; cursor: pointer;
          }}
          .otis-action-btn:hover {{ background: var(--accent, #6b63d9); color: #ffffff; }}
          #otis-avatar-btn {{
            pointer-events: auto; position: relative; width: 92px; height: 98px;
            border: none; background: transparent; padding: 0; cursor: pointer;
            filter: drop-shadow(0 10px 16px rgba(18, 14, 58, 0.32));
          }}
          .otis-sprite {{ width: 100%; height: 100%; object-fit: contain; display: block; transform-origin: bottom center; }}
          .otis-emoji-fallback {{ font-size: 4rem; line-height: 1; }}
          .otis-mood-wave .otis-sprite, .otis-mood-curious .otis-sprite {{ animation: otisIdleBob 3.4s ease-in-out infinite; }}
          .otis-mood-bounce .otis-sprite {{ animation: otisHop 2.6s ease-in-out infinite; }}
          .otis-mood-celebrate .otis-sprite {{ animation: otisCelebrate 1.6s ease-in-out infinite; }}
          .otis-mood-nod .otis-sprite {{ animation: otisNod 2.8s ease-in-out infinite; }}
          #otis-avatar-btn:hover .otis-sprite {{ animation: otisExcitedFlutter 0.65s ease-in-out infinite; }}
          @keyframes otisIdleBob {{
            0%, 100% {{ transform: translateY(0px) rotate(0deg); }}
            50% {{ transform: translateY(-6px) rotate(3deg); }}
          }}
          @keyframes otisHop {{
            0%, 100% {{ transform: translateY(0px) scale(1, 1); }}
            40% {{ transform: translateY(-13px) scale(0.96, 1.05); }}
          }}
          @keyframes otisCelebrate {{
            0%, 100% {{ transform: translateY(0px) rotate(0deg); }}
            25% {{ transform: translateY(-10px) rotate(-7deg); }}
            75% {{ transform: translateY(-10px) rotate(7deg); }}
          }}
          @keyframes otisNod {{
            0%, 100% {{ transform: rotate(0deg); }}
            50% {{ transform: rotate(5deg) translateY(-3px); }}
          }}
          @keyframes otisExcitedFlutter {{
            0%, 100% {{ transform: translateY(-2px) rotate(-4deg) scale(1.04); }}
            50% {{ transform: translateY(-8px) rotate(4deg) scale(1.07); }}
          }}
        </style>
        <div id="otis-dock" class="otis-mood-{mood}">
          <div id="otis-card" role="dialog" aria-label="Otis Writing Coach Helper">
            <div class="otis-card-header">
              <span class="otis-card-title">🦉 Otis • {headline}</span>
              <button type="button" class="otis-close-btn" id="otis-close" aria-label="Minimize Otis">✕</button>
            </div>
            <p class="otis-card-tip">{tip}</p>
            <div class="otis-actions">{buttons_html}</div>
          </div>
          <div id="otis-nudge">Need a hand, {clean_name}?</div>
          <button type="button" id="otis-avatar-btn" aria-label="Toggle Otis Helper">
            {mascot_visual}
          </button>
        </div>
        <script>
          (() => {{
            const dock = document.getElementById("otis-dock");
            if (!dock) return;
            const avatar = document.getElementById("otis-avatar-btn");
            const nudge = document.getElementById("otis-nudge");
            const closeBtn = document.getElementById("otis-close");
            if (avatar) avatar.onclick = () => dock.classList.toggle("otis-open");
            if (nudge) nudge.onclick = () => dock.classList.add("otis-open");
            if (closeBtn) closeBtn.onclick = (e) => {{ e.stopPropagation(); dock.classList.remove("otis-open"); }};
            dock.querySelectorAll(".otis-action-btn").forEach((btn) => {{
              btn.onclick = () => {{
                const target = btn.getAttribute("data-nav");
                const radios = document.querySelectorAll('[data-testid="stSidebar"] [role="radio"]');
                for (const r of radios) {{
                  if (r.textContent && r.textContent.trim() === target) {{
                    dock.classList.remove("otis-open");
                    r.click();
                    return;
                  }}
                }}
                dock.classList.remove("otis-open");
              }};
            }});
          }})();
        </script>
        """
    )