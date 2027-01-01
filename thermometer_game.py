import csv
import html
import json
import os
import random
import streamlit as st

from stages import levels_in

import game_common as gc

# Built-in safety fallback if Supabase & CSV are both unavailable
FALLBACK_ITEMS = [
    {
        "item_code": "SOM_LP_001",
        "grade_band": "lower",
        "category": "temperature",
        "base_word": "cold",
        "cline_ordered": ["cool", "chilly", "cold", "freezing"],
        "context_sentence": "Without a winter coat, the snowy wind felt ____.",
        "target_word": "freezing",
        "distractors": ["cool", "warm", "mild"],
        "explanation": "Snowy wind without a coat is extremely cold, so 'freezing' is the strongest match.",
        "cambridge_code": "3Rv.03",
    },
    {
        "item_code": "SOM_UP_001",
        "grade_band": "upper",
        "category": "character_trait",
        "base_word": "confident",
        "cline_ordered": ["assured", "confident", "proud", "boastful", "arrogant"],
        "context_sentence": "Instead of congratulating his teammates, the ____ captain bragged that he won the match alone.",
        "target_word": "arrogant",
        "distractors": ["assured", "humble", "modest"],
        "explanation": "Bragging and looking down on teammates shows a negative shade of pride: 'arrogant'.",
        "cambridge_code": "5Rv.03",
    },
]

THERMOMETER_CSS = """
<style>
.som-card {
    background: linear-gradient(135deg, #fffdf7 0%, #fff7e6 100%);
    border: 2px solid #f59e0b;
    border-radius: 18px;
    padding: 18px 22px;
    margin-bottom: 14px;
    box-shadow: 0 4px 12px rgba(245, 158, 11, 0.12);
}
.som-badge {
    display: inline-block;
    background: #fef3c7;
    color: #92400e;
    font-weight: 700;
    font-size: 0.8rem;
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid #f59e0b;
    margin-right: 6px;
}
.thermo-wrap {
    display: flex;
    flex-direction: column-reverse;
    align-items: center;
    gap: 8px;
    padding: 14px;
    background: #f8fafc;
    border: 2px dashed #cbd5e1;
    border-radius: 16px;
}
.thermo-slot {
    width: 100%;
    max-width: 340px;
    padding: 10px 14px;
    border-radius: 12px;
    text-align: center;
    font-weight: 800;
    font-size: 1.05rem;
    transition: all 0.2s ease;
}
.thermo-bulb {
    width: 58px;
    height: 58px;
    border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, #f87171, #dc2626);
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.4rem;
    font-weight: 900;
    box-shadow: 0 4px 10px rgba(220, 38, 38, 0.35);
}
.sentence-box {
    background: #eff6ff;
    border-left: 5px solid #3b82f6;
    padding: 14px 18px;
    border-radius: 10px;
    font-size: 1.15rem;
    font-weight: 600;
    color: #1e293b;
    margin: 10px 0;
}
</style>
"""


def _parse_json_list(val):
    if isinstance(val, list):
        return val
    if isinstance(val, str):
        try:
            parsed = json.loads(val)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            return [x.strip() for x in val.split(",") if x.strip()]
    return []


@st.cache_data(ttl=600)
def load_shades_items(grade_band: str = "lower", csv_path: str = "shades_of_meaning_batch_01.csv"):
    """Loads items from Supabase first, then local CSV, then built-in fallback."""
    items = []

    # 1. Try Supabase client if configured in secrets/session
    try:
        supabase_client = st.session_state.get("supabase")
        if supabase_client is None and "supabase" in st.secrets:
            from supabase import create_client
            sb_sec = st.secrets["supabase"]
            supabase_client = create_client(sb_sec["url"], sb_sec["key"])

        if supabase_client is not None:
            res = (
                supabase_client.table("shades_of_meaning")
                .select("*")
                .in_("grade_band", list(levels_in(grade_band)))
                .execute()
            )
            if res.data:
                for row in res.data:
                    row["cline_ordered"] = _parse_json_list(row.get("cline_ordered"))
                    row["distractors"] = _parse_json_list(row.get("distractors"))
                    items.append(row)
    except Exception:
        pass

    # 2. Fallback to local CSV file if Supabase returned nothing
    if not items and os.path.exists(csv_path):
        try:
            with open(csv_path, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("grade_band", "").strip().lower() in levels_in(grade_band):
                        row["cline_ordered"] = _parse_json_list(row.get("cline_ordered"))
                        row["distractors"] = _parse_json_list(row.get("distractors"))
                        items.append(row)
        except Exception:
            pass

    # 3. Final safety fallback
    if not items:
        items = [x for x in FALLBACK_ITEMS if x["grade_band"] in levels_in(grade_band)] or FALLBACK_ITEMS

    return items


def _init_round(item: dict):
    words = list(item["cline_ordered"])
    shuffled = words[:]
    while shuffled == words and len(shuffled) > 1:
        random.shuffle(shuffled)

    st.session_state["som_current_code"] = item["item_code"]
    st.session_state["som_pool"] = shuffled
    st.session_state["som_placed"] = []
    st.session_state["som_last_check"] = None
    st.session_state["som_thermo_solved"] = False
    st.session_state["som_thermo_feedback"] = None
    st.session_state["som_cloze_solved"] = False
    st.session_state["som_cloze_msg"] = None
    st.session_state["som_forge_done"] = False


def render_shades_thermometer(default_grade_band: str = "lower", csv_path: str = "shades_of_meaning_batch_01.csv",
                              age_band=None, award_xp=None, student_id=None, log_activity=None):
    """Main entry point to render the Shades of Meaning Thermometer mini-game."""
    gc.celebrate()
    st.markdown(THERMOMETER_CSS, unsafe_allow_html=True)

    col_title, col_band = st.columns([3, 1.3])
    with col_title:
        st.markdown("## 🌡️ Ink Thermometer: Shades of Meaning")
        st.caption("Arrange synonyms from **coolest/mildest** to **hottest/strongest**, then forge a sentence!")
    grade_band = gc.pick_band(col_band, "Level", "som_band_selector", default_grade_band, age_band)

    items = [i for i in load_shades_items(grade_band=grade_band, csv_path=csv_path)
             if len(i.get("cline_ordered") or []) >= 2]
    if not items:
        st.info("No word sets are ready for this level yet. Check back soon!")
        return

    idx_key = f"som_idx_{grade_band}"
    if idx_key not in st.session_state:
        st.session_state[idx_key] = gc.start_index("shades", items)

    current_idx = st.session_state[idx_key] % len(items)
    item = items[current_idx]
    code = item["item_code"]

    if st.session_state.get("som_current_code") != code:
        _init_round(item)

    target_cline = item["cline_ordered"]
    total_slots = len(target_cline)

    gc.progress("shades", items)
    st.markdown(
        f"""
        <div class="som-card">
            <span class="som-badge">🦉 Otis's Word Lab</span>
            <span class="som-badge">Base Word: {html.escape(str(item.get('base_word', '')).upper())}</span>
            <span class="som-badge">Theme: {html.escape(str(item.get('category', 'words')).replace('_', ' ').title())}</span>
            <span class="som-badge">Item {current_idx + 1} / {len(items)}</span>
            <p style="margin:10px 0 0 0; color:#475569; font-size:0.95rem;">
                <b>Mission:</b> Click the word chips below to stack the thermometer from
                <b>1 (Mildest)</b> at the bottom up to <b>{total_slots} (Strongest)</b> at the top!
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1.15, 1])

    # LEFT: visual rising thermometer (✅/❌ marks appear after a wrong check)
    with left_col:
        slot_colors = [
            ("#dbeafe", "#1e40af"),
            ("#e0f2fe", "#0369a1"),
            ("#fef3c7", "#b45309"),
            ("#fed7aa", "#c2410c"),
            ("#fecaca", "#b91c1c"),
        ]
        placed = st.session_state["som_placed"]
        last_check = st.session_state.get("som_last_check")
        thermo_html = ['<div class="thermo-wrap">', '<div class="thermo-bulb">🔥</div>']
        for i in range(total_slots):
            bg, fg = slot_colors[min(i, len(slot_colors) - 1)]
            if i < len(placed):
                mark = ""
                if last_check and i < len(last_check):
                    mark = "✅ " if last_check[i] else "❌ "
                    if not last_check[i]:
                        bg, fg = "#fee2e2", "#b91c1c"
                label = f"{mark}#{i + 1} — {html.escape(placed[i].upper())}"
                style = f"background:{bg}; color:{fg}; border:2px solid {fg};"
            else:
                hint = "Mildest" if i == 0 else ("Strongest!" if i == total_slots - 1 else f"Step {i + 1}")
                label = f"#{i + 1} — [ {hint} ]"
                style = "background:#ffffff; color:#94a3b8; border:2px dashed #cbd5e1;"
            thermo_html.append(f'<div class="thermo-slot" style="{style}">{label}</div>')
        thermo_html.append("</div>")
        st.markdown("".join(thermo_html), unsafe_allow_html=True)

    # RIGHT: word chips and controls
    with right_col:
        st.markdown("### 1️⃣ Tap Words in Order")
        remaining = [w for w in st.session_state["som_pool"] if w not in placed]

        if remaining and not st.session_state["som_thermo_solved"]:
            chip_cols = st.columns(2)
            for idx_w, word in enumerate(remaining):
                with chip_cols[idx_w % 2]:
                    if st.button(f"➕ {word}", key=f"chip_{code}_{word}", use_container_width=True):
                        st.session_state["som_placed"].append(word)
                        st.session_state["som_last_check"] = None
                        st.session_state["som_thermo_feedback"] = None
                        st.rerun()

        ctrl1, ctrl2, ctrl3 = st.columns(3)
        with ctrl1:
            if st.button("↩️ Undo", disabled=len(placed) == 0 or st.session_state["som_thermo_solved"],
                         use_container_width=True, key="som_undo"):
                st.session_state["som_placed"].pop()
                st.session_state["som_last_check"] = None
                st.session_state["som_thermo_feedback"] = None
                st.rerun()
        with ctrl2:
            if st.button("🔄 Clear", disabled=len(placed) == 0 or st.session_state["som_thermo_solved"],
                         use_container_width=True, key="som_clear"):
                st.session_state["som_placed"] = []
                st.session_state["som_last_check"] = None
                st.session_state["som_thermo_feedback"] = None
                st.rerun()
        with ctrl3:
            check_ready = len(placed) == total_slots and not st.session_state["som_thermo_solved"]
            if st.button("✅ Check", type="primary", disabled=not check_ready, use_container_width=True, key="som_check"):
                tries = gc.attempt("shades", code, "cline")
                if placed == target_cline:
                    st.session_state["som_thermo_solved"] = True
                    st.session_state["som_last_check"] = None
                    st.session_state["som_thermo_feedback"] = ("success", "🌡️ Spot on! You calibrated the Ink Thermometer!")
                    gc.claim_xp("shades", code, "cline", gc.scaled_xp(15, tries), award_xp)
                    gc.mark_done("shades", code)
                else:
                    flags = [a == b for a, b in zip(placed, target_cline)]
                    st.session_state["som_last_check"] = flags
                    st.session_state["som_thermo_feedback"] = (
                        "error",
                        f"Not quite! {sum(flags)} of {total_slots} words are in the right heat level. "
                        "✅ means right spot, ❌ means try moving it.",
                    )
                st.rerun()

        fb = st.session_state.get("som_thermo_feedback")
        if fb:
            (st.success if fb[0] == "success" else st.warning)(fb[1])

    # STAGE 2: sentence challenge (unlocks once the thermometer is solved)
    if st.session_state["som_thermo_solved"]:
        st.markdown("---")
        st.markdown("### 2️⃣ Ink Forge: Put the Right Shade to Work!")

        blank = '<b style="background:#fde68a; padding:0 .5rem; border-radius:6px;">[ ? ]</b>'
        sentence_display = html.escape(item["context_sentence"]).replace("____", blank)
        st.markdown(f'<div class="sentence-box">📖 {sentence_display}</div>', unsafe_allow_html=True)

        if not st.session_state["som_cloze_solved"]:
            st.write("Pick the word that fits this scene best:")
            known = {w.lower() for w in target_cline}
            options = list(target_cline) + [d for d in (item.get("distractors") or []) if d.lower() not in known]
            order = gc.stable_order(f"som_cloze_{code}", len(options))
            tried = st.session_state.setdefault(f"som_tried_{code}", set())
            if st.session_state.get("som_cloze_msg"):
                st.error(st.session_state["som_cloze_msg"])
            for start in range(0, len(order), 3):
                for col, oi in zip(st.columns(3), order[start:start + 3]):
                    word = options[oi]
                    with col:
                        if st.button(f"✨ {word}", key=f"cloze_{code}_{word}", use_container_width=True,
                                     disabled=word in tried):
                            tries = gc.attempt("shades", code, "cloze")
                            if word.lower() == item["target_word"].lower():
                                st.session_state["som_cloze_solved"] = True
                                st.session_state["som_cloze_msg"] = None
                                gc.claim_xp("shades", code, "cloze", gc.scaled_xp(15, tries), award_xp)
                            else:
                                tried.add(word)
                                st.session_state["som_cloze_msg"] = (
                                    f"Close! '{word}' doesn't fit yet. Check the intensity clue in the sentence.")
                            st.rerun()
        else:
            filled = item["context_sentence"].replace("____", f"**{item['target_word'].upper()}**")
            st.success(f"🎉 **Nailed it!** {filled}\n\n🦉 **Otis says:** {item['explanation']}")

            with st.expander("✍️ Bonus (+20 XP): Forge Your Own Sentence & Save to Word Vault", expanded=True):
                chosen_word = st.selectbox(
                    "Choose any shade from this thermometer to power up your writing:",
                    options=target_cline,
                    index=len(target_cline) - 1,
                    key=f"forge_pick_{code}",
                )
                user_sentence = st.text_input(
                    f"Write an exciting sentence using **{chosen_word}**:",
                    placeholder=f"e.g., The {chosen_word} dragon...",
                    key=f"forge_input_{code}",
                )
                if st.button("🚀 Forge Sentence & Collect XP", key=f"forge_btn_{code}"):
                    ok, msg = gc.check_sentence(user_sentence, min_words=5, must_include=chosen_word)
                    if not ok:
                        st.warning(msg)
                    else:
                        gc.claim_xp("shades", code, "forge", 20, award_xp)
                        gc.show_flash()
                        vault = st.session_state.setdefault("vocab_vault", [])
                        if not any(v.get("word") == chosen_word for v in vault):
                            vault.append({
                                "word": chosen_word,
                                "base_word": item.get("base_word", ""),
                                "example": user_sentence.strip(),
                                "source": "Ink Thermometer",
                            })
                        st.balloons()
                        st.success(f"🔥 **Masterpiece forged!** **'{chosen_word}'** has been added to your Vocabulary Vault!")

    solved = bool(st.session_state["som_thermo_solved"])
    st.markdown("---")
    nav1, nav2 = st.columns(2)
    with nav1:
        if st.button("⬅️ Previous Word Set", use_container_width=True, key="som_prev"):
            st.session_state[idx_key] = gc.step_index("shades", items, current_idx, -1, skip_done=False)
            st.rerun()
    with nav2:
        if st.button("Next Word Set ➡️" if solved else "Skip Word Set ➡️", type="primary" if solved else "secondary",
                     use_container_width=True, key="som_next"):
            st.session_state[idx_key] = gc.step_index("shades", items, current_idx, +1)
            st.rerun()
