import csv
import html
import json
import os
import re
import streamlit as st

import game_common as gc

# Built-in comic missions (works immediately out of the box even before CSV upload)
FALLBACK_MISSIONS = [
    {
        "item_code": "SSM_LP_001",
        "grade_band": "lower",
        "theme": "animal_action",
        "boring_sentence": "The dog went to the door.",
        "sentence_template": "{opener} {detail} {verb} to the front door!",
        "verb_options": [
            {"label": "bolted", "power": 35, "sfx": "ZAP!", "tag": "Fast & Exciting"},
            {"label": "tiptoed", "power": 35, "sfx": "SWOOSH!", "tag": "Sneaky & Quiet"},
            {"label": "went", "power": 5, "sfx": "yawn...", "tag": "Too Boring!"},
        ],
        "adjective_options": [
            {"label": "the shaggy golden puppy", "power": 35, "sfx": "POW!", "tag": "Vivid Picture"},
            {"label": "the muddy little terrier", "power": 35, "sfx": "BAM!", "tag": "Great Detail"},
            {"label": "the dog", "power": 5, "sfx": "zzz...", "tag": "No Detail"},
        ],
        "opener_options": [
            {"label": "Hearing the doorbell ring,", "power": 30, "sfx": "KABOOM!", "tag": "Action Opener"},
            {"label": "Wagging its tail wildly,", "power": 30, "sfx": "WHAM!", "tag": "How Opener"},
            {"label": "Then", "power": 5, "sfx": "meh...", "tag": "Weak Opener"},
        ],
        "super_example": "Hearing the doorbell ring, the shaggy golden puppy bolted to the front door!",
        "hero_tip": "Swapping 'went' for 'bolted' and adding a comma opener shows WHY and HOW the puppy moved!",
        "cambridge_code": "3Wv.02",
    },
    {
        "item_code": "SSM_LP_002",
        "grade_band": "lower",
        "theme": "weather_adventure",
        "boring_sentence": "The wind blew in the trees.",
        "sentence_template": "{opener} {detail} {verb} through the swaying trees!",
        "verb_options": [
            {"label": "howled", "power": 35, "sfx": "WHOOSH!", "tag": "Spooky Sound"},
            {"label": "whispered", "power": 35, "sfx": "SHHH!", "tag": "Gentle Sound"},
            {"label": "blew", "power": 5, "sfx": "yawn...", "tag": "Plain Verb"},
        ],
        "adjective_options": [
            {"label": "the icy midnight wind", "power": 35, "sfx": "CRACK!", "tag": "Sensory Cold"},
            {"label": "the warm summer breeze", "power": 35, "sfx": "GLOW!", "tag": "Sensory Warm"},
            {"label": "the wind", "power": 5, "sfx": "zzz...", "tag": "No Adjective"},
        ],
        "opener_options": [
            {"label": "High above the dark forest,", "power": 30, "sfx": "KABOOM!", "tag": "Where Opener"},
            {"label": "All through the stormy night,", "power": 30, "sfx": "ZAP!", "tag": "When Opener"},
            {"label": "And", "power": 5, "sfx": "meh...", "tag": "Weak Start"},
        ],
        "super_example": "High above the dark forest, the icy midnight wind howled through the swaying trees!",
        "hero_tip": "Personification verbs like 'howled' or 'whispered' make weather feel alive!",
        "cambridge_code": "3Wv.02",
    },
    {
        "item_code": "SSM_UP_001",
        "grade_band": "upper",
        "theme": "mystery_suspense",
        "boring_sentence": "Maya walked into the old house.",
        "sentence_template": "{opener} Maya {verb} into {detail}.",
        "verb_options": [
            {"label": "crept", "power": 35, "sfx": "CREAK!", "tag": "Builds Suspense"},
            {"label": "charged", "power": 35, "sfx": "SMASH!", "tag": "Bold & Fearless"},
            {"label": "walked", "power": 5, "sfx": "yawn...", "tag": "Sleepy Verb"},
        ],
        "adjective_options": [
            {"label": "the crumbling, cobweb-draped mansion", "power": 35, "sfx": "ZAP!", "tag": "Gothic Imagery"},
            {"label": "the shadowy, abandoned lighthouse", "power": 35, "sfx": "POW!", "tag": "Atmospheric"},
            {"label": "the old house", "power": 5, "sfx": "zzz...", "tag": "Dr. Yawn's Pick"},
        ],
        "opener_options": [
            {"label": "Clutching her flickering flashlight,", "power": 30, "sfx": "KABOOM!", "tag": "-ing Action Opener"},
            {"label": "Heart hammering against her ribs,", "power": 30, "sfx": "THUMP!", "tag": "Show-Don't-Tell"},
            {"label": "Next,", "power": 5, "sfx": "meh...", "tag": "Basic Transition"},
        ],
        "super_example": "Heart hammering against her ribs, Maya crept into the crumbling, cobweb-draped mansion.",
        "hero_tip": "Starting with a physical reaction ('Heart hammering...') hooks the reader before the main action even begins!",
        "cambridge_code": "5Wv.02",
    },
    {
        "item_code": "SSM_UP_002",
        "grade_band": "upper",
        "theme": "action_chase",
        "boring_sentence": "The thief took the jewel and left.",
        "sentence_template": "{opener} {detail} {verb}!",
        "verb_options": [
            {"label": "snatched the glowing emerald and vanished", "power": 35, "sfx": "FLASH!", "tag": "Double Power Verbs"},
            {"label": "pried loose the priceless diamond and bolted", "power": 35, "sfx": "CRACK!", "tag": "Precise Action"},
            {"label": "took the jewel and left", "power": 5, "sfx": "yawn...", "tag": "Vague & Flat"},
        ],
        "adjective_options": [
            {"label": "the masked phantom", "power": 35, "sfx": "WHOOSH!", "tag": "Mysterious Character"},
            {"label": "the nimble rooftop burglar", "power": 35, "sfx": "BAM!", "tag": "Vivid Character"},
            {"label": "the thief", "power": 5, "sfx": "zzz...", "tag": "Generic Noun"},
        ],
        "opener_options": [
            {"label": "Before the laser alarm could chime,", "power": 30, "sfx": "KABOOM!", "tag": "Time-Pressure Clause"},
            {"label": "Under the cover of a sudden blackout,", "power": 30, "sfx": "ZAP!", "tag": "Dramatic Setting"},
            {"label": "Then", "power": 5, "sfx": "meh...", "tag": "Dr. Yawn's Pick"},
        ],
        "super_example": "Before the laser alarm could chime, the masked phantom snatched the glowing emerald and vanished!",
        "hero_tip": "Pairing a time-pressure opener with two vivid verbs ('snatched... and vanished') creates instant momentum.",
        "cambridge_code": "5Wv.02",
    },
]

COMIC_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bangers&display=swap');

.comic-banner {
    background: repeating-linear-gradient(
        -45deg,
        #1e1b4b,
        #1e1b4b 14px,
        #312e81 14px,
        #312e81 28px
    );
    border: 4px solid #0f172a;
    border-radius: 18px;
    padding: 18px 22px;
    color: #ffffff;
    box-shadow: 6px 6px 0px #0f172a;
    margin-bottom: 16px;
}
.comic-title {
    font-family: 'Bangers', 'Impact', sans-serif;
    font-size: 2.1rem;
    letter-spacing: 1.5px;
    color: #facc15;
    text-shadow: 3px 3px 0px #dc2626;
    margin: 0;
}
.villain-panel {
    background: #e2e8f0;
    border: 3px solid #334155;
    border-radius: 14px;
    padding: 14px 18px;
    box-shadow: 4px 4px 0px #334155;
    color: #334155;
    margin-bottom: 12px;
}
.hero-panel {
    background: linear-gradient(135deg, #fef08a 0%, #fde047 50%, #facc15 100%);
    border: 4px solid #0f172a;
    border-radius: 16px;
    padding: 18px 20px;
    box-shadow: 6px 6px 0px #dc2626;
    color: #0f172a;
    margin: 12px 0;
}
.sfx-burst {
    display: inline-block;
    background: #dc2626;
    color: #fef08a;
    font-family: 'Bangers', 'Impact', sans-serif;
    font-size: 1.25rem;
    letter-spacing: 1px;
    padding: 3px 12px;
    border: 2px solid #0f172a;
    border-radius: 8px;
    transform: rotate(-3deg);
    box-shadow: 2px 2px 0px #0f172a;
}
.power-meter-bg {
    width: 100%;
    height: 24px;
    background: #1e293b;
    border: 3px solid #0f172a;
    border-radius: 999px;
    overflow: hidden;
    margin: 8px 0 14px 0;
}
</style>
"""


def _parse_json_field(val):
    if isinstance(val, list):
        return val
    if isinstance(val, str):
        try:
            return json.loads(val)
        except Exception:
            return []
    return []


@st.cache_data(ttl=600)
def load_smash_missions(grade_band: str = "lower", csv_path: str = "sentence_smash_batch_01.csv"):
    """Loads missions from Supabase first, then local CSV, then built-in comic missions."""
    missions = []

    try:
        supabase_client = st.session_state.get("supabase")
        if supabase_client is None and "supabase" in st.secrets:
            from supabase import create_client
            sb_sec = st.secrets["supabase"]
            supabase_client = create_client(sb_sec["url"], sb_sec["key"])

        if supabase_client is not None:
            res = (
                supabase_client.table("sentence_smash")
                .select("*")
                .eq("grade_band", grade_band)
                .execute()
            )
            if res.data:
                for row in res.data:
                    row["verb_options"] = _parse_json_field(row.get("verb_options"))
                    row["adjective_options"] = _parse_json_field(row.get("adjective_options"))
                    row["opener_options"] = _parse_json_field(row.get("opener_options"))
                    missions.append(row)
    except Exception:
        pass

    if not missions and os.path.exists(csv_path):
        try:
            with open(csv_path, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("grade_band", "").strip().lower() == grade_band.lower():
                        row["verb_options"] = _parse_json_field(row.get("verb_options"))
                        row["adjective_options"] = _parse_json_field(row.get("adjective_options"))
                        row["opener_options"] = _parse_json_field(row.get("opener_options"))
                        missions.append(row)
        except Exception:
            pass

    if not missions:
        missions = [m for m in FALLBACK_MISSIONS if m["grade_band"] == grade_band] or FALLBACK_MISSIONS

    return missions


def _assemble_hero_sentence(mission: dict, opener_choice: dict, adj_choice: dict, verb_choice: dict) -> str:
    """Builds the sentence from the 3 power-ups using the mission's sentence_template.

    Template placeholders: {opener} {detail} {verb}, e.g. "{opener} Maya {verb} into {detail}."
    Without a template it falls back to the old "{opener} {detail} {verb}!" shape.
    """
    opener = opener_choice["label"].strip()
    if opener and not opener.endswith(","):
        opener += ","
    template = str(mission.get("sentence_template") or "").strip() or "{opener} {detail} {verb}!"
    sentence = (template.replace("{opener}", opener)
                .replace("{detail}", adj_choice["label"].strip())
                .replace("{verb}", verb_choice["label"].strip()))
    sentence = re.sub(r"\s+", " ", sentence).strip()
    return sentence[:1].upper() + sentence[1:]


def render_sentence_smash(default_grade_band: str = "lower", csv_path: str = "sentence_smash_batch_01.csv",
                          age_band=None, award_xp=None, student_id=None, log_activity=None):
    """Main entry point for Captain Ink: Sentence Smash!"""
    gc.celebrate()
    st.markdown(COMIC_CSS, unsafe_allow_html=True)

    col_head, col_lvl = st.columns([3, 1.3])
    with col_head:
        st.markdown(
            """
            <div class="comic-banner">
                <div class="comic-title">🦸‍♂️ CAPTAIN INK: SENTENCE SMASH!</div>
                <div style="font-size:0.95rem; color:#e0e7ff; margin-top:4px;">
                    <b>Dr. Yawn</b> has trapped this story in a sleepy sentence! Charge all 3 Power Gadgets to smash it!
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    grade_band = gc.pick_band(col_lvl, "Hero Rank", "ssm_band_selector", default_grade_band, age_band)

    missions = [m for m in load_smash_missions(grade_band=grade_band, csv_path=csv_path)
                if m.get("verb_options") and m.get("adjective_options") and m.get("opener_options")]
    if not missions:
        st.info("No missions are ready for this level yet. Check back soon!")
        return

    idx_key = f"ssm_idx_{grade_band}"
    if idx_key not in st.session_state:
        st.session_state[idx_key] = gc.start_index("sentence_smash", missions)

    current_idx = st.session_state[idx_key] % len(missions)
    mission = missions[current_idx]
    code = mission["item_code"]
    solved_key = f"ssm_solved_{code}"

    gc.progress("sentence_smash", missions)
    st.markdown(
        f"""
        <div class="villain-panel">
            <div style="font-weight:800; font-size:0.85rem; text-transform:uppercase; color:#64748b;">
                😴 Dr. Yawn's Sleepy Sentence (Mission {current_idx + 1} of {len(missions)})
            </div>
            <div style="font-size:1.35rem; font-weight:700; margin-top:6px; color:#1e293b;">
                “{html.escape(mission['boring_sentence'])}”
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3 gadget selectors. Options are shuffled and the "Too Boring!" style tags are only shown AFTER a pick,
    # so the answer is no longer given away by the label or by its position.
    st.markdown("### ⚡ Choose Your 3 Hero Power-Ups:")
    gadgets = [
        ("1️⃣ Opener Turbo", "opener_options", "o", "Opener"),
        ("2️⃣ Character / Detail Shield", "adjective_options", "a", "Detail"),
        ("3️⃣ Action Verb Blast", "verb_options", "v", "Verb"),
    ]
    choices = []
    for col, (title, field, short, nice) in zip(st.columns(3), gadgets):
        with col:
            st.markdown(f"**{title}**")
            opts = mission[field]
            order = gc.stable_order(f"ssm_{short}_{code}", len(opts))
            sel = st.radio(
                nice,
                options=order,
                index=None,
                format_func=lambda i, o=opts: o[i]["label"],
                key=f"ssm_{short}_{code}",
                label_visibility="collapsed",
            )
            if sel is None:
                choices.append(None)
            else:
                choices.append(opts[sel])
                st.caption(f"💬 {opts[sel].get('tag', '')}")

    picked = [c for c in choices if c is not None]
    all_picked = len(picked) == 3
    total_power = min(100, sum(int(c.get("power", 0)) for c in picked))
    bar_color = "#22c55e" if total_power >= 90 else ("#f59e0b" if total_power >= 60 else "#94a3b8")

    st.markdown(
        f"""
        <div style="display:flex; justify-content:space-between; font-weight:800; margin-top:8px;">
            <span>⚡ CAPTAIN INK POWER METER</span>
            <span>{total_power}% CHARGED</span>
        </div>
        <div class="power-meter-bg">
            <div style="width:{total_power}%; height:100%; background:{bar_color}; transition:width 0.3s ease;"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    hero_sentence = ""
    if all_picked:
        opener_choice, adj_choice, verb_choice = choices
        hero_sentence = _assemble_hero_sentence(mission, opener_choice, adj_choice, verb_choice)
        sfx_combo = " ".join(html.escape(str(c.get("sfx", ""))) for c in choices)
        st.markdown(
            f"""
            <div class="hero-panel">
                <span class="sfx-burst">{sfx_combo}</span>
                <div style="font-size:1.35rem; font-weight:800; margin-top:10px; line-height:1.4;">
                    “{html.escape(hero_sentence)}”
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info("👆 Pick one power-up in each column to build your hero sentence!")

    if st.session_state.get(solved_key):
        st.success(f"🏆 **DR. YAWN DEFEATED!**\n\n🦉 **Otis's Hero Tip:** {mission['hero_tip']}")
        if mission.get("super_example"):
            st.caption(f"✨ Otis's super example: “{mission['super_example']}”")
    elif all_picked and total_power >= 90:
        if st.button("💥 SMASH DR. YAWN! (+25 XP)", type="primary", use_container_width=True, key=f"smash_btn_{code}"):
            st.session_state[solved_key] = True
            gc.claim_xp("sentence_smash", code, "smash", 25, award_xp)
            gc.mark_done("sentence_smash", code)
            vault = st.session_state.setdefault("vocab_vault", [])
            top_word = verb_choice["label"].split()[0]
            if not any(v.get("word") == top_word for v in vault):
                vault.append({
                    "word": top_word,
                    "base_word": mission["boring_sentence"],
                    "example": hero_sentence,
                    "source": "Sentence Smash",
                })
            gc.queue_balloons()
            st.rerun()
    elif all_picked:
        weak = [nice for ch, (_, _, _, nice) in zip(choices, gadgets) if int(ch.get("power", 0)) < 20]
        st.info(f"💡 **Power Hint:** Your **{' and '.join(weak)}** gadget still has a sleepy choice. Swap it to reach 100% power!")

    # Bonus Boss Challenge: write your own sentence
    with st.expander("🔥 Ultimate Finisher (up to +25 XP): Write Your Own Super-Sentence!"):
        st.caption(f"Can you defeat **“{mission['boring_sentence']}”** with your own imagination? "
                   "Use at least 7 words, start with a capital letter and end with . ! or ?")
        custom_sent = st.text_input(
            "Your Hero Sentence:",
            placeholder="Type your action-packed sentence here...",
            key=f"ssm_custom_{code}",
        )
        if st.button("⚡ Unleash Finisher!", key=f"ssm_finisher_btn_{code}"):
            ok, msg = gc.check_sentence(custom_sent, min_words=7)
            if not ok:
                st.warning(msg)
            elif custom_sent.strip().lower() == mission["boring_sentence"].strip().lower():
                st.warning("That's still Dr. Yawn's boring sentence! Power it up!")
            else:
                gc.claim_xp("sentence_smash", code, "finisher", 25, award_xp)
                gc.show_flash()
                st.success("💥 **CRITICAL HIT!** Dr. Yawn didn't stand a chance!")

    solved = bool(st.session_state.get(solved_key))
    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("⬅️ Previous Mission", use_container_width=True, key="ssm_prev"):
            st.session_state[idx_key] = gc.step_index("sentence_smash", missions, current_idx, -1, skip_done=False)
            st.rerun()
    with c2:
        if st.button("Next Mission ➡️" if solved else "Skip Mission ➡️", type="primary" if solved else "secondary",
                     use_container_width=True, key="ssm_next"):
            st.session_state[idx_key] = gc.step_index("sentence_smash", missions, current_idx, +1)
            st.rerun()
