import csv
import html
import json
import os
import streamlit as st

from stages import levels_in

import game_common as gc

# Built-in detective cases so the game runs immediately before CSV import
FALLBACK_CASES = [
    {
        "item_code": "CLU_LP_001",
        "grade_band": "lower",
        "case_title": "The Case of the Vanishing Cupcake",
        "mystery_type": "character_action",
        "sentences": [
            "1. Mom left three chocolate cupcakes cooling on the kitchen counter.",
            "2. Leo walked in from soccer practice with muddy cleats.",
            "3. Ten minutes later, only two cupcakes remained on the plate.",
            "4. A trail of dark chocolate crumbs led straight to Toby the beagle's dog bed.",
        ],
        "question": "Who took the missing chocolate cupcake?",
        "inference_options": [
            "Toby the beagle ate the cupcake.",
            "Leo ate the cupcake after soccer practice.",
            "Mom put one cupcake in the fridge.",
        ],
        "correct_inference_idx": 0,
        "proof_sentence_idx": 3,
        "red_herring_idx": 1,
        "otis_debrief": "Leo coming home from soccer is a distraction—the trail of chocolate crumbs leading to Toby's bed proves who took it!",
        "cambridge_code": "3Ri.03",
    },
    {
        "item_code": "CLU_LP_002",
        "grade_band": "lower",
        "case_title": "The Midnight Visitor",
        "mystery_type": "setting_weather",
        "sentences": [
            "1. Tariq zipped up his tent before going to sleep under the stars.",
            "2. At midnight, heavy drops drummed loudly against the canvas roof.",
            "3. In the morning, the campfire ashes were cold and gray.",
            "4. Giant muddy puddles covered the entire campsite path.",
        ],
        "question": "What happened while Tariq was asleep?",
        "inference_options": [
            "It rained heavily during the night.",
            "A bear walked through the campsite.",
            "It snowed all morning.",
        ],
        "correct_inference_idx": 0,
        "proof_sentence_idx": 1,
        "red_herring_idx": 2,
        "otis_debrief": "The text never uses the word 'rain', but 'heavy drops drummed loudly against the canvas roof' tells us a rainstorm hit overnight!",
        "cambridge_code": "3Ri.03",
    },
    {
        "item_code": "CLU_UP_001",
        "grade_band": "upper",
        "case_title": "The Sabotaged Science Fair",
        "mystery_type": "motive_and_alibi",
        "sentences": [
            "1. At 8:00 AM, Nadia placed her working solar-powered rover on Table 4.",
            "2. Omar arrived at 8:05 AM wearing bright green paint on his sleeves from art class.",
            "3. Five minutes later, Nadia returned to find the rover's main battery wire snipped cleanly.",
            "4. A pair of silver craft scissors with smudges of bright green paint lay beside Table 4.",
            "5. The janitor had locked the hallway doors at 7:55 AM and gone to the roof.",
        ],
        "question": "Which conclusion is best supported by the evidence?",
        "inference_options": [
            "Omar used the craft scissors to cut the rover's wire.",
            "The janitor accidentally snipped the wire while cleaning.",
            "The rover's battery overheated and snapped on its own.",
        ],
        "correct_inference_idx": 0,
        "proof_sentence_idx": 3,
        "red_herring_idx": 4,
        "otis_debrief": "Connecting Sentence 2 (green paint on Omar's sleeves) with Sentence 4 (green paint on the scissors beside Table 4) locks in the culprit!",
        "cambridge_code": "5Ri.03",
    },
    {
        "item_code": "CLU_UP_002",
        "grade_band": "upper",
        "case_title": "The Secret Voyage",
        "mystery_type": "character_motive",
        "sentences": [
            "1. Captain Vance told the port inspector his ship was carrying empty wooden crates.",
            "2. However, four dockworkers struggled to lift a single crate up the gangplank.",
            "3. A crisp sea breeze rattled the ship's canvas sails as the tide rose.",
            "4. When one crate tilted, a faint metallic clinking echoed from inside.",
            "5. Vance nervously checked his pocket watch and ordered the crew to cast off early.",
        ],
        "question": "What can we infer about Captain Vance's cargo?",
        "inference_options": [
            "The crates are packed with heavy metal objects, not empty.",
            "The crates are filled with lightweight feathers and silk.",
            "Captain Vance forgot to load any crates onto the ship.",
        ],
        "correct_inference_idx": 0,
        "proof_sentence_idx": 1,
        "red_herring_idx": 2,
        "otis_debrief": "If crates were truly empty, four dockworkers wouldn't struggle to lift just one—and the metallic clinking confirms heavy cargo inside!",
        "cambridge_code": "5Ri.03",
    },
]

DETECTIVE_CSS = """
<style>
.case-header {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 3px solid #d97706;
    border-radius: 16px;
    padding: 16px 22px;
    color: #f8fafc;
    box-shadow: 0 6px 16px rgba(15, 23, 42, 0.25);
    margin-bottom: 14px;
}
.case-stamp {
    display: inline-block;
    background: #fef3c7;
    color: #92400e;
    font-weight: 800;
    font-size: 0.78rem;
    letter-spacing: 1px;
    padding: 3px 10px;
    border-radius: 6px;
    border: 1px solid #f59e0b;
    text-transform: uppercase;
    margin-right: 8px;
}
.dossier-paper {
    background: #fffbeb;
    border: 2px solid #d97706;
    border-left: 8px solid #b45309;
    border-radius: 12px;
    padding: 18px 20px;
    margin: 10px 0 16px 0;
    box-shadow: 3px 3px 10px rgba(180, 83, 9, 0.08);
}
.clue-line {
    font-size: 1.08rem;
    line-height: 1.65;
    color: #1e293b;
    padding: 6px 10px;
    margin: 4px 0;
    border-radius: 8px;
}
.clue-highlight-proof {
    background: #dcfce7;
    border: 2px solid #16a34a;
    font-weight: 700;
    color: #14532d;
}
.clue-highlight-herring {
    background: #fee2e2;
    border: 1px dashed #dc2626;
    color: #7f1d1d;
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
            return [x.strip() for x in val.split("|") if x.strip()]
    return []


@st.cache_data(ttl=600)
def load_clue_cases(grade_band: str = "lower", csv_path: str = "clue_hunter_batch_01.csv"):
    """Loads detective cases from Supabase first, then local CSV, then built-in fallback."""
    cases = []

    try:
        supabase_client = st.session_state.get("supabase")
        if supabase_client is None and "supabase" in st.secrets:
            from supabase import create_client
            sb_sec = st.secrets["supabase"]
            supabase_client = create_client(sb_sec["url"], sb_sec["key"])

        if supabase_client is not None:
            res = (
                supabase_client.table("clue_hunter")
                .select("*")
                .in_("grade_band", list(levels_in(grade_band)))
                .execute()
            )
            if res.data:
                for row in res.data:
                    row["sentences"] = _parse_json_list(row.get("sentences"))
                    row["inference_options"] = _parse_json_list(row.get("inference_options"))
                    row["correct_inference_idx"] = int(row.get("correct_inference_idx", 0))
                    row["proof_sentence_idx"] = int(row.get("proof_sentence_idx", 0))
                    rh = row.get("red_herring_idx")
                    row["red_herring_idx"] = int(rh) if rh not in (None, "", "None") else None
                    cases.append(row)
    except Exception:
        pass

    if not cases and os.path.exists(csv_path):
        try:
            with open(csv_path, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("grade_band", "").strip().lower() in levels_in(grade_band):
                        row["sentences"] = _parse_json_list(row.get("sentences"))
                        row["inference_options"] = _parse_json_list(row.get("inference_options"))
                        row["correct_inference_idx"] = int(row.get("correct_inference_idx", 0))
                        row["proof_sentence_idx"] = int(row.get("proof_sentence_idx", 0))
                        rh = row.get("red_herring_idx")
                        row["red_herring_idx"] = int(rh) if rh not in (None, "", "None") else None
                        cases.append(row)
        except Exception:
            pass

    if not cases:
        cases = [c for c in FALLBACK_CASES if c["grade_band"] in levels_in(grade_band)] or FALLBACK_CASES

    return cases


def render_clue_hunter(default_grade_band: str = "lower", csv_path: str = "clue_hunter_batch_01.csv",
                       age_band=None, award_xp=None, student_id=None, log_activity=None):
    """Main entry point to render Detective Otis: Clue Hunter."""
    gc.celebrate()
    st.markdown(DETECTIVE_CSS, unsafe_allow_html=True)

    col_head, col_lvl = st.columns([3, 1.3])
    with col_head:
        st.markdown(
            """
            <div class="case-header">
                <span class="case-stamp">🔍 Top Secret Case File</span>
                <span class="case-stamp">🦉 Detective Otis</span>
                <h2 style="margin:8px 0 4px 0; color:#fbbf24;">Clue Hunter: Inference & Proof</h2>
                <div style="font-size:0.93rem; color:#cbd5e1;">
                    Read between the lines to solve the mystery, then spotlight the exact sentence that proves it!
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    grade_band = gc.pick_band(col_lvl, "Detective Rank", "clu_band_selector", default_grade_band, age_band)

    cases = [c for c in load_clue_cases(grade_band=grade_band, csv_path=csv_path)
             if c.get("sentences") and c.get("inference_options")]
    if not cases:
        st.info("No cases are ready for this level yet. Check back soon!")
        return

    idx_key = f"clu_idx_{grade_band}"
    if idx_key not in st.session_state:
        st.session_state[idx_key] = gc.start_index("clue_hunter", cases)

    current_idx = st.session_state[idx_key] % len(cases)
    case = cases[current_idx]
    code = case["item_code"]

    inf_solved_key = f"clu_inf_solved_{code}"
    proof_solved_key = f"clu_proof_solved_{code}"

    gc.progress("clue_hunter", cases)
    mystery = str(case.get("mystery_type") or "mystery").replace("_", " ").title()
    st.markdown(f"**📂 Case #{current_idx + 1} of {len(cases)}: {case['case_title']}** (`{mystery}`)")

    dossier_html = ['<div class="dossier-paper">']
    for idx_s, sent in enumerate(case["sentences"]):
        css_extra = ""
        badge = ""
        if st.session_state.get(proof_solved_key):
            if idx_s == case["proof_sentence_idx"]:
                css_extra = " clue-highlight-proof"
                badge = " ✅ [KEY EVIDENCE]"
            elif case.get("red_herring_idx") is not None and idx_s == case["red_herring_idx"]:
                css_extra = " clue-highlight-herring"
                badge = " 🐟 [RED HERRING]"
        dossier_html.append(f'<div class="clue-line{css_extra}">{html.escape(str(sent))}{badge}</div>')
    dossier_html.append("</div>")
    st.markdown("".join(dossier_html), unsafe_allow_html=True)

    # STEP 1: Solve the Inference
    st.markdown(f"### 🕵️ Step 1: Crack the Mystery — *{case['question']}*")

    if not st.session_state.get(inf_solved_key):
        options = case["inference_options"]
        order = gc.stable_order(f"clu_inf_{code}", len(options))  # correct answer is no longer always first
        choice_idx = st.radio(
            "Pick the best conclusion:",
            options=order,
            index=None,
            format_func=lambda i: options[i],
            key=f"clu_inf_radio_{code}",
            label_visibility="collapsed",
        )
        if st.button("🔎 Submit Conclusion (up to +15 XP)", type="primary", key=f"clu_inf_btn_{code}",
                     disabled=choice_idx is None):
            tries = gc.attempt("clue_hunter", code, "inference")
            if choice_idx == case["correct_inference_idx"]:
                st.session_state[inf_solved_key] = True
                gc.claim_xp("clue_hunter", code, "inference", gc.scaled_xp(15, tries), award_xp)
                st.rerun()
            else:
                msg = "🤔 Not quite! Re-read the clues carefully. What is the text hinting at without saying it directly?"
                if tries >= 2:
                    msg += "\n\n💡 Hint: ask yourself which choice is backed up by **more than one** sentence."
                st.warning(msg)
    else:
        st.success(f"✅ **Conclusion Locked:** {case['inference_options'][case['correct_inference_idx']]}")

    # STEP 2: Pin the Proof (unlocks after Step 1)
    if st.session_state.get(inf_solved_key):
        st.markdown("---")
        st.markdown("### 📌 Step 2: Pin the Proof! Which sentence proves your answer?")

        if not st.session_state.get(proof_solved_key):
            proof_idx = st.radio(
                "Select the strongest clue sentence:",
                options=range(len(case["sentences"])),
                index=None,
                format_func=lambda i: case["sentences"][i],
                key=f"clu_proof_radio_{code}",
                label_visibility="collapsed",
            )
            if st.button("🔦 Spotlight Evidence (up to +20 XP)", type="primary", key=f"clu_proof_btn_{code}",
                         disabled=proof_idx is None):
                tries = gc.attempt("clue_hunter", code, "proof")
                if proof_idx == case["proof_sentence_idx"]:
                    st.session_state[proof_solved_key] = True
                    gc.claim_xp("clue_hunter", code, "proof", gc.scaled_xp(20, tries), award_xp)
                    gc.mark_done("clue_hunter", code)
                    gc.queue_balloons()
                    st.rerun()
                elif case.get("red_herring_idx") is not None and proof_idx == case["red_herring_idx"]:
                    st.error("🐟 **You caught a Red Herring!** That detail is a distraction. It doesn't prove the answer. Try another sentence!")
                else:
                    st.warning("Close! That sentence sets the scene, but another sentence gives the strongest direct clue.")
        else:
            st.success(
                f"🏆 **CASE CLOSED!**\n\n"
                f"🦉 **Detective Otis's Debrief:** {case['otis_debrief']}"
            )

    # Navigation Footer
    solved = bool(st.session_state.get(proof_solved_key))
    st.markdown("---")
    nav1, nav2 = st.columns(2)
    with nav1:
        if st.button("⬅️ Previous Case", use_container_width=True, key="clu_prev"):
            st.session_state[idx_key] = gc.step_index("clue_hunter", cases, current_idx, -1, skip_done=False)
            st.rerun()
    with nav2:
        if st.button("Next Case ➡️" if solved else "Skip Case ➡️", type="primary" if solved else "secondary",
                     use_container_width=True, key="clu_next"):
            st.session_state[idx_key] = gc.step_index("clue_hunter", cases, current_idx, +1)
            st.rerun()
