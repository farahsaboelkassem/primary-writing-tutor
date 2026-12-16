"""Otis / Inky Interactive Corner Mascot for The Writing Adventure (Streamlit).

Drop `otis_mascot.py` and `otis_mascot.png` into the same repo folder as `app.py`,
then call `render_otis_mascot(...)` at the bottom of `app.py`.
"""

import base64
import html
import os
import random
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components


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


def render_otis_mascot(
    current_nav: str = "",
    student_name: str = "",
    xp: int = 0,
    last_marking: dict | None = None,
    image_path: str = "otis_mascot.png",
    nav_options: list[str] | None = None,
):
    """Render Otis minimized in the bottom-right corner with interactive movement & navigation.

    Parameters
    ----------
    current_nav : str
        Current `nav` value from `st.radio("Choose Your Adventure", NAV_OPTIONS, key="nav_choice")`.
    student_name : str
        Student's display name for personalized encouragement.
    xp : int
        Student's current XP total.
    last_marking : dict | None
        `st.session_state.get("last_marking")` so Otis celebrates when feedback arrives.
    image_path : str
        Path to the cleaned transparent PNG (`otis_mascot.png`).
    nav_options : list[str] | None
        Pass `NAV_OPTIONS` from `landing_page` so Otis clicks match your exact sidebar radio labels.
    """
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

    # Resolve action targets against actual NAV_OPTIONS if provided
    resolved_actions = []
    for btn_label, target_nav in guide["actions"]:
        matched_target = target_nav
        if nav_options:
            for opt in nav_options:
                if target_nav.split(" ", 1)[-1].lower() in str(opt).lower():
                    matched_target = str(opt)
                    break
        resolved_actions.append((btn_label, matched_target))

    buttons_html = "".join(
        f'<button type="button" class="otis-action-btn" data-nav="{html.escape(target)}">{html.escape(label)}</button>'
        for label, target in resolved_actions
    )

    mascot_visual = (
        f'<img src="{data_uri}" alt="Otis the Owl" class="otis-sprite" />'
        if data_uri
        else '<span class="otis-emoji-fallback">🦉</span>'
    )

    # Inject fixed overlay + interactive animations into the parent Streamlit document
    widget_html = f"""
    <script>
    (function() {{
      const doc = window.parent.document;
      if (!doc) return;

      // 1. Inject styles once
      if (!doc.getElementById("otis-mascot-styles")) {{
        const style = doc.createElement("style");
        style.id = "otis-mascot-styles";
        style.textContent = `
          #otis-dock {{
            position: fixed;
            bottom: 20px;
            right: 22px;
            z-index: 999995;
            font-family: 'Nunito', system-ui, sans-serif;
            display: flex;
            flex-direction: column;
            align-items: flex-end;
            pointer-events: none;
          }}

          /* Speech nudge pill when minimized */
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
            transform-origin: bottom right;
            animation: otisNudgePop 0.45s cubic-bezier(.22, 1.35, .36, 1) forwards;
            transition: opacity 0.2s ease, transform 0.2s ease;
          }}
          #otis-nudge:hover {{
            transform: scale(1.04);
          }}
          #otis-dock.otis-open #otis-nudge {{
            display: none;
          }}

          /* Interactive Popover Card */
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
            transform-origin: bottom right;
            animation: otisCardIn 0.25s cubic-bezier(.22, 1.25, .36, 1) forwards;
          }}
          #otis-dock.otis-open #otis-card {{
            display: block;
          }}

          .otis-card-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
          }}
          .otis-card-title {{
            font-family: 'Baloo 2', cursive;
            font-weight: 800;
            font-size: 1.05rem;
            color: var(--accent-dark, #4a43b0);
          }}
          .otis-close-btn {{
            background: var(--accent-soft, #eeecff);
            border: none;
            color: var(--accent-dark, #4a43b0);
            width: 26px;
            height: 26px;
            border-radius: 50%;
            font-weight: 800;
            cursor: pointer;
            line-height: 1;
          }}
          .otis-card-tip {{
            font-size: 0.92rem;
            line-height: 1.45;
            color: #2b2a4a;
            margin: 0 0 10px 0;
          }}
          .otis-actions {{
            display: flex;
            flex-direction: column;
            gap: 6px;
          }}
          .otis-action-btn {{
            width: 100%;
            text-align: left;
            background: var(--accent-soft, #eeecff);
            color: var(--accent-dark, #4a43b0);
            border: 1.5px solid transparent;
            border-radius: 12px;
            padding: 8px 11px;
            font-family: 'Baloo 2', cursive;
            font-weight: 700;
            font-size: 0.94rem;
            cursor: pointer;
            transition: transform 0.14s ease, background 0.14s ease, border-color 0.14s ease;
          }}
          .otis-action-btn:hover {{
            background: var(--accent, #6b63d9);
            color: #ffffff;
            transform: translateX(3px);
          }}

          /* Minimized Mascot Button + Interactive Movement States */
          #otis-avatar-btn {{
            pointer-events: auto;
            position: relative;
            width: 92px;
            height: 98px;
            border: none;
            background: transparent;
            padding: 0;
            cursor: pointer;
            outline: none;
            filter: drop-shadow(0 10px 16px rgba(18, 14, 58, 0.32));
            transition: transform 0.2s cubic-bezier(.22, 1.4, .36, 1);
          }}
          #otis-avatar-btn:hover {{
            transform: scale(1.1) translateY(-4px);
          }}
          #otis-avatar-btn:active {{
            transform: scale(0.95);
          }}

          .otis-sprite {{
            width: 100%;
            height: 100%;
            object-fit: contain;
            display: block;
            transform-origin: bottom center;
          }}
          .otis-emoji-fallback {{
            font-size: 4rem;
            line-height: 1;
          }}

          /* Movement 1: Gentle breathing + curious head tilt (default idle) */
          .otis-mood-wave .otis-sprite,
          .otis-mood-curious .otis-sprite {{
            animation: otisIdleBob 3.4s ease-in-out infinite;
          }}
          /* Movement 2: Energetic hop (Writing Dojo) */
          .otis-mood-bounce .otis-sprite {{
            animation: otisHop 2.6s ease-in-out infinite;
          }}
          /* Movement 3: Happy wiggle celebration (Marking Arena / Badges) */
          .otis-mood-celebrate .otis-sprite {{
            animation: otisCelebrate 1.6s ease-in-out infinite;
          }}
          /* Movement 4: Encouraging nod (Grammar / Language Arts) */
          .otis-mood-nod .otis-sprite {{
            animation: otisNod 2.8s ease-in-out infinite;
          }}

          /* Hover excited flutter overrides idle loop */
          #otis-avatar-btn:hover .otis-sprite {{
            animation: otisExcitedFlutter 0.65s ease-in-out infinite;
          }}

          /* Click jump burst */
          .otis-jump-burst {{
            animation: otisClickJump 0.45s cubic-bezier(.22, 1.5, .36, 1) !important;
          }}

          /* Little ground shadow beneath Otis that scales with his hops */
          #otis-shadow {{
            position: absolute;
            bottom: 2px;
            left: 50%;
            transform: translateX(-50%);
            width: 54px;
            height: 10px;
            border-radius: 50%;
            background: rgba(20, 16, 60, 0.25);
            animation: otisShadowPulse 3.4s ease-in-out infinite;
            pointer-events: none;
          }}

          @keyframes otisIdleBob {{
            0%, 100% {{ transform: translateY(0px) rotate(0deg) scaleY(1); }}
            30% {{ transform: translateY(-5px) rotate(-3deg) scaleY(1.02); }}
            65% {{ transform: translateY(-2px) rotate(3.5deg) scaleY(0.99); }}
          }}
          @keyframes otisHop {{
            0%, 100% {{ transform: translateY(0px) scale(1, 1); }}
            15% {{ transform: translateY(3px) scale(1.06, 0.92); }}
            40% {{ transform: translateY(-13px) scale(0.95, 1.06); }}
            65% {{ transform: translateY(0px) scale(1.03, 0.96); }}
          }}
          @keyframes otisCelebrate {{
            0%, 100% {{ transform: translateY(0px) rotate(0deg) scale(1); }}
            20% {{ transform: translateY(-10px) rotate(-8deg) scale(1.05); }}
            45% {{ transform: translateY(-12px) rotate(8deg) scale(1.05); }}
            70% {{ transform: translateY(-4px) rotate(-4deg) scale(1.02); }}
          }}
          @keyframes otisNod {{
            0%, 100% {{ transform: rotate(0deg) translateY(0px); }}
            25% {{ transform: rotate(5deg) translateY(2px); }}
            55% {{ transform: rotate(-4deg) translateY(-4px); }}
          }}
          @keyframes otisExcitedFlutter {{
            0%, 100% {{ transform: translateY(-2px) rotate(-5deg) scale(1.04); }}
            50% {{ transform: translateY(-8px) rotate(5deg) scale(1.07); }}
          }}
          @keyframes otisClickJump {{
            0% {{ transform: scale(1.12, 0.86) translateY(4px); }}
            45% {{ transform: scale(0.92, 1.1) translateY(-18px); }}
            100% {{ transform: scale(1, 1) translateY(0px); }}
          }}
          @keyframes otisShadowPulse {{
            0%, 100% {{ transform: translateX(-50%) scale(1); opacity: 0.28; }}
            50% {{ transform: translateX(-50%) scale(0.82); opacity: 0.16; }}
          }}
          @keyframes otisNudgePop {{
            0% {{ opacity: 0; transform: scale(0.7) translateY(8px); }}
            100% {{ opacity: 1; transform: scale(1) translateY(0); }}
          }}
          @keyframes otisCardIn {{
            0% {{ opacity: 0; transform: scale(0.85) translateY(12px); }}
            100% {{ opacity: 1; transform: scale(1) translateY(0); }}
          }}

          @media (max-width: 700px) {{
            #otis-dock {{ bottom: 12px; right: 12px; }}
            #otis-avatar-btn {{ width: 74px; height: 80px; }}
            #otis-card {{ width: 260px; }}
          }}
        `;
        doc.head.appendChild(style);
      }}

      // 2. Create or update the dock container
      let dock = doc.getElementById("otis-dock");
      const wasOpen = dock ? dock.classList.contains("otis-open") : false;
      if (!dock) {{
        dock = doc.createElement("div");
        dock.id = "otis-dock";
        doc.body.appendChild(dock);
      }}

      dock.className = "otis-mood-{mood}" + (wasOpen ? " otis-open" : "");
      dock.innerHTML = `
        <div id="otis-card" role="dialog" aria-label="Otis Writing Coach Helper">
          <div class="otis-card-header">
            <span class="otis-card-title">🦉 Otis • {headline}</span>
            <button type="button" class="otis-close-btn" id="otis-close" aria-label="Minimize Otis">✕</button>
          </div>
          <p class="otis-card-tip">{tip}</p>
          <div class="otis-actions">
            {buttons_html}
          </div>
        </div>
        <div id="otis-nudge" title="Click Otis for next steps!">Need a hand, {clean_name}?</div>
        <button type="button" id="otis-avatar-btn" aria-label="Toggle Otis Helper">
          <div id="otis-shadow"></div>
          {mascot_visual}
        </button>
      `;

      // 3. Wire click interactions (toggle open/minimized + jump animation)
      const avatarBtn = doc.getElementById("otis-avatar-btn");
      const nudge = doc.getElementById("otis-nudge");
      const closeBtn = doc.getElementById("otis-close");
      const sprite = dock.querySelector(".otis-sprite");

      function toggleOtis(forceOpen) {{
        if (typeof forceOpen === "boolean") {{
          dock.classList.toggle("otis-open", forceOpen);
        }} else {{
          dock.classList.toggle("otis-open");
        }}
        if (sprite) {{
          sprite.classList.remove("otis-jump-burst");
          void sprite.offsetWidth; // trigger reflow so animation replays cleanly
          sprite.classList.add("otis-jump-burst");
        }}
      }}

      avatarBtn.onclick = () => toggleOtis();
      nudge.onclick = () => toggleOtis(true);
      closeBtn.onclick = (e) => {{
        e.stopPropagation();
        toggleOtis(false);
      }};

      // 4. Wire navigation buttons to click the matching Streamlit sidebar radio option
      dock.querySelectorAll(".otis-action-btn").forEach((btn) => {{
        btn.onclick = () => {{
          const targetLabel = btn.getAttribute("data-nav");
          const sidebarRadios = doc.querySelectorAll('[data-testid="stSidebar"] [role="radio"]');
          for (const radio of sidebarRadios) {{
            if (radio.textContent && radio.textContent.trim() === targetLabel) {{
              dock.classList.remove("otis-open");
              radio.click();
              return;
            }}
          }}
          // Fallback: close popover if already on that page
          dock.classList.remove("otis-open");
        }};
      }});
    }})();
    </script>
    """
    components.html(widget_html, height=0, width=0)
