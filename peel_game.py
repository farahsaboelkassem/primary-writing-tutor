import csv
import html
import os
import random
import re
import streamlit as st

import game_common as gc

PEEL_META = {
    "P": {
        "name": "Point",
        "role": "States the main idea or claim clearly",
        "bg": "#dbeafe",
        "border": "#2563eb",
        "text": "#1e3a8a",
    },
    "E1": {
        "name": "Evidence",
        "role": "Gives a fact, example, or detail from the text/world",
        "bg": "#dcfce7",
        "border": "#16a34a",
        "text": "#14532d",
    },
    "E2": {
        "name": "Explanation",
        "role": "Explains how the evidence proves or supports the point",
        "bg": "#fef3c7",
        "border": "#d97706",
        "text": "#78350f",
    },
    "L": {
        "name": "Link",
        "role": "Wraps up the idea or connects back to the main point/next idea",
        "bg": "#f3e8ff",
        "border": "#9333ea",
        "text": "#581c87",
    },
}

FALLBACK_PARAGRAPHS = [
    {
        "item_code": "PEEL_LP_001",
        "grade_band": "lower",
        "topic_title": "Why Schools Need Reading Corners",
        "writing_purpose": "opinion_paragraph",
        "point_text": "Every classroom should have a cozy reading corner.",
        "evidence_text": "For example, soft cushions and a shelf of storybooks make reading time calmer and easier to focus on.",
        "explanation_text": "When students feel comfortable and have books within reach, they choose to read more often.",
        "link_text": "Because of this, a reading corner helps young readers build strong habits every day.",
        "otis_tip": "Start with a clear Point, back it up with a real example (Evidence), explain why it matters (Explanation), and wrap up with a Link.",
        "cambridge_code": "3Ws.03",
    },
    {
        "item_code": "PEEL_LP_002",
        "grade_band": "lower",
        "topic_title": "Camels in the Desert",
        "writing_purpose": "non_fiction_report",
        "point_text": "Camels are well suited for life in hot deserts.",
        "evidence_text": "They store fat in their humps and have wide pads on their feet.",
        "explanation_text": "Fat storage gives them energy when food is scarce, while wide feet keep them from sinking into soft sand.",
        "link_text": "These special body features help camels travel safely across dry desert land.",
        "otis_tip": "Notice how the Explanation connects the camel's humps and wide feet directly to surviving in the desert.",
        "cambridge_code": "3Ws.03",
    },
    {
        "item_code": "PEEL_UP_001",
        "grade_band": "upper",
        "topic_title": "Reducing Plastic Waste at School",
        "writing_purpose": "persuasive_peel",
        "point_text": "Replacing single-use plastic bottles with refillable water stations lowers school waste.",
        "evidence_text": "In a school trial of 400 students, installing two filtered refill stations cut plastic bottle litter by over half in one term.",
        "explanation_text": "Providing quick access to clean water removes the convenience excuse that leads students to buy disposable bottles.",
        "link_text": "Therefore, investing in refill stations is a practical step toward a cleaner campus.",
        "otis_tip": "Strong PEEL paragraphs pair specific evidence with clear reasoning rather than repeating the exact same words twice.",
        "cambridge_code": "5Ws.03",
    },
    {
        "item_code": "PEEL_UP_002",
        "grade_band": "upper",
        "topic_title": "Why Outdoor Breaks Boost Focus",
        "writing_purpose": "explanatory_peel",
        "point_text": "Short outdoor breaks between lessons help upper-primary students return ready to learn.",
        "evidence_text": "Stepping outside into daylight and fresh air gives tired eyes a rest from books and screens.",
        "explanation_text": "A mental reset lowers restlessness so students can concentrate better during the next subject.",
        "link_text": "Ultimately, brief outdoor breaks support both focus and balanced classroom routines.",
        "otis_tip": "A good Link sentence gives the paragraph a strong landing instead of trailing off abruptly.",
        "cambridge_code": "5Ws.03",
    },
]

PEEL_CSS = """
<style>
.peel-banner {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    border: 3px solid #f59e0b;
    border-radius: 16px;
    padding: 16px 22px;
    color: #ffffff;
    box-shadow: 0 6px 14px rgba(15, 23, 42, 0.2);
    margin-bottom: 14px;
}
.peel-tower {
    display: flex;
    flex-direction: column-reverse;
    gap: 8px;
    padding: 14px;
    background: #f8fafc;
    border: 2px solid #cbd5e1;
    border-radius: 14px;
}
.peel-block {
    padding: 11px 14px;
    border-radius: 10px;
    line-height: 1.45;
    font-size: 0.98rem;
}
.peel-empty {
    background: #ffffff;
    border: 2px dashed #cbd5e1;
    color: #94a3b8;
    font-weight: 700;
    text-align: center;
    padding: 11px 14px;
    border-radius: 10px;
}
.peel-paragraph-card {
    background: #fffdf7;
    border: 2px solid #16a34a;
    border-radius: 14px;
    padding: 16px 20px;
    font-size: 1.08rem;
    line-height: 1.7;
    color: #0f172a;
    margin: 10px 0;
}
</style>
"""


def _normalize_row(row: dict) -> dict:
    return {
        "item_code": str(row.get("item_code", "")).strip(),
        "grade_band": str(row.get("grade_band", "lower")).strip().lower(),
        "topic_title": str(row.get("topic_title", "PEEL Challenge")).strip(),
        "writing_purpose": str(row.get("writing_purpose", "paragraph")).strip(),
        "point_text": str(row.get("point_text", "")).strip(),
        "evidence_text": str(row.get("evidence_text", "")).strip(),
        "explanation_text": str(row.get("explanation_text", "")).strip(),
        "link_text": str(row.get("link_text", "")).strip(),
        "otis_tip": str(row.get("otis_tip", "Check that Point, Evidence, Explanation, and Link flow in order.")).strip(),
        "cambridge_code": str(row.get("cambridge_code", "")).strip(),
    }


@st.cache_data(ttl=600)
def load_peel_items(grade_band: str = "lower", csv_path: str = "peel_paragraphs_batch_01.csv"):
    """Loads PEEL paragraphs from Supabase first, then local CSV, then built-in fallback."""
    items = []

    try:
        supabase_client = st.session_state.get("supabase")
        if supabase_client is None and "supabase" in st.secrets:
            from supabase import create_client
            sb_sec = st.secrets["supabase"]
            supabase_client = create_client(sb_sec["url"], sb_sec["key"])

        if supabase_client is not None:
            res = (
                supabase_client.table("peel_paragraphs")
                .select("*")
                .eq("grade_band", grade_band)
                .execute()
            )
            if res.data:
                for row in res.data:
                    norm = _normalize_row(row)
                    if all(norm[k] for k in ("point_text", "evidence_text", "explanation_text", "link_text")):
                        items.append(norm)
    except Exception:
        pass

    if not items and os.path.exists(csv_path):
        try:
            with open(csv_path, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("grade_band", "").strip().lower() == grade_band.lower():
                        norm = _normalize_row(row)
                        if all(norm[k] for k in ("point_text", "evidence_text", "explanation_text", "link_text")):
                            items.append(norm)
        except Exception:
            pass

    if not items:
        items = [x for x in FALLBACK_PARAGRAPHS if x["grade_band"] == grade_band] or FALLBACK_PARAGRAPHS

    return items


def _build_blocks(item: dict) -> list[dict]:
    return [
        {"code": "P", "text": item["point_text"]},
        {"code": "E1", "text": item["evidence_text"]},
        {"code": "E2", "text": item["explanation_text"]},
        {"code": "L", "text": item["link_text"]},
    ]


def _init_peel_round(item: dict):
    blocks = _build_blocks(item)
    shuffled = blocks[:]
    while [b["code"] for b in shuffled] == ["P", "E1", "E2", "L"]:
        random.shuffle(shuffled)

    st.session_state["peel_current_code"] = item["item_code"]
    st.session_state["peel_pool"] = shuffled
    st.session_state["peel_stacked"] = []
    st.session_state["peel_solved"] = False
    st.session_state["peel_feedback"] = None
    st.session_state["peel_bonus_done"] = False


LINK_WORDS = ("therefore", "overall", "ultimately", "in conclusion", "this shows", "because of this", "as a result", "so ")


def render_peel_game(default_grade_band: str = "lower", csv_path: str = "peel_paragraphs_batch_01.csv",
                     age_band=None, award_xp=None, student_id=None, log_activity=None):
    """Main entry point for PEEL Tower Builder."""
    gc.celebrate()
    st.markdown(PEEL_CSS, unsafe_allow_html=True)

    col_head, col_lvl = st.columns([3, 1.3])
    with col_head:
        st.markdown(
            """
            <div class="peel-banner">
                <h2 style="margin:0; color:#fbbf24;">🏗️ PEEL Tower Builder</h2>
                <div style="font-size:0.94rem; color:#e2e8f0; margin-top:4px;">
                    Stack <b>Point</b> → <b>Evidence</b> → <b>Explanation</b> → <b>Link</b> from bottom to top to build a rock-solid paragraph!
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    grade_band = gc.pick_band(col_lvl, "Builder Level", "peel_band_selector", default_grade_band, age_band)

    items = load_peel_items(grade_band=grade_band, csv_path=csv_path)
    idx_key = f"peel_idx_{grade_band}"
    if idx_key not in st.session_state:
        st.session_state[idx_key] = gc.start_index("peel", items)

    current_idx = st.session_state[idx_key] % len(items)
    item = items[current_idx]
    code = item["item_code"]

    if st.session_state.get("peel_current_code") != code:
        _init_peel_round(item)

    expected_order = ["P", "E1", "E2", "L"]
    stacked = st.session_state["peel_stacked"]
    stacked_codes = [b["code"] for b in stacked]

    gc.progress("peel", items)
    st.markdown(
        f"**📘 Topic {current_idx + 1} of {len(items)}: {item['topic_title']}** "
        f"(`{item['writing_purpose'].replace('_', ' ').title()}`)"
    )

    left_col, right_col = st.columns([1.1, 1.15])

    # LEFT: PEEL Tower (bottom = P, top = L)
    with left_col:
        st.markdown("### 🧱 Your PEEL Tower (Bottom to Top)")
        tower_html = ['<div class="peel-tower">']
        for slot_idx in range(4):
            meta = PEEL_META[expected_order[slot_idx]]
            if slot_idx < len(stacked):
                blk = stacked[slot_idx]
                b_meta = PEEL_META[blk["code"]]
                tower_html.append(
                    f'<div class="peel-block" style="background:{b_meta["bg"]}; border:2px solid {b_meta["border"]}; color:{b_meta["text"]};">'
                    f'<b>Level {slot_idx + 1} · {b_meta["name"]} ({blk["code"][0]})</b><br/>{html.escape(blk["text"])}'
                    f'</div>'
                )
            else:
                tower_html.append(
                    f'<div class="peel-empty">Level {slot_idx + 1} — Place {meta["name"]} ({meta["role"]})</div>'
                )
        tower_html.append("</div>")
        st.markdown("".join(tower_html), unsafe_allow_html=True)

    # RIGHT: shuffled sentence blocks and controls
    with right_col:
        st.markdown("### 🧩 Tap Sentences to Stack Them")
        remaining = [b for b in st.session_state["peel_pool"] if b["code"] not in stacked_codes]

        if remaining and not st.session_state["peel_solved"]:
            for b in remaining:
                if st.button(f"➕ {b['text']}", key=f"peel_add_{code}_{b['code']}", use_container_width=True):
                    st.session_state["peel_stacked"].append(b)
                    st.session_state["peel_feedback"] = None
                    st.rerun()

        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("↩️ Undo", disabled=len(stacked) == 0 or st.session_state["peel_solved"], use_container_width=True, key="peel_undo"):
                st.session_state["peel_stacked"].pop()
                st.session_state["peel_feedback"] = None
                st.rerun()
        with c2:
            if st.button("🔄 Reset", disabled=len(stacked) == 0 or st.session_state["peel_solved"], use_container_width=True, key="peel_reset"):
                st.session_state["peel_stacked"] = []
                st.session_state["peel_feedback"] = None
                st.rerun()
        with c3:
            ready = len(stacked) == 4 and not st.session_state["peel_solved"]
            if st.button("✅ Check Tower", type="primary", disabled=not ready, use_container_width=True, key="peel_check"):
                tries = gc.attempt("peel", code, "tower")
                if stacked_codes == expected_order:
                    st.session_state["peel_solved"] = True
                    st.session_state["peel_feedback"] = ("success", "🏗️ Rock-solid PEEL tower! Every sentence is in its right spot.")
                    gc.claim_xp("peel", code, "tower", gc.scaled_xp(25, tries), award_xp)
                    gc.mark_done("peel", code)
                else:
                    first_bad = next(
                        (i for i, (got, exp) in enumerate(zip(stacked_codes, expected_order)) if got != exp),
                        0,
                    )
                    got_name = PEEL_META[stacked_codes[first_bad]]["name"]
                    exp_meta = PEEL_META[expected_order[first_bad]]
                    msg = (f"At Level {first_bad + 1}, you placed **{got_name}**, but this spot calls for "
                           f"**{exp_meta['name']}**. Hit Reset or Undo to adjust!")
                    if tries >= 2:
                        msg += f"\n\n💡 Hint: the {exp_meta['name']} sentence {exp_meta['role'].lower()}."
                    st.session_state["peel_feedback"] = ("warning", msg)
                st.rerun()

        fb = st.session_state.get("peel_feedback")
        if fb:
            (st.success if fb[0] == "success" else st.warning)(fb[1])

    # Completed paragraph and bonus writing challenge
    if st.session_state["peel_solved"]:
        st.markdown("---")
        st.markdown("### ✨ Finished PEEL Paragraph")
        joined = " ".join([item["point_text"], item["evidence_text"], item["explanation_text"], item["link_text"]])
        st.markdown(f'<div class="peel-paragraph-card">{html.escape(joined)}</div>', unsafe_allow_html=True)
        st.info(f"🦉 **Otis's Writing Tip:** {item['otis_tip']}")

        with st.expander("✍️ Bonus (+20 XP): Write Your Own 'Link' Sentence for This Topic"):
            st.caption(f"Topic: **{item['topic_title']}** — write a strong closing/link sentence (at least 6 words).")
            custom_link = st.text_input(
                "Your Link Sentence:",
                placeholder="e.g., Therefore, this simple change makes a big difference for students.",
                key=f"peel_link_input_{code}",
            )
            if st.button("🚀 Save Link & Claim +20 XP", key=f"peel_link_btn_{code}"):
                ok, msg = gc.check_sentence(custom_link, min_words=6)
                if not ok:
                    st.warning(msg)
                else:
                    gc.claim_xp("peel", code, "link_bonus", 20, award_xp)
                    gc.show_flash()
                    st.balloons()
                    tip = ""
                    if not any(w in custom_link.lower() for w in LINK_WORDS):
                        tip = "\n\n💡 Tip: Link sentences often start with *Therefore*, *Overall* or *This shows*."
                    st.success("🎉 **Great Link sentence!**" + tip)

    solved = bool(st.session_state["peel_solved"])
    st.markdown("---")
    n1, n2 = st.columns(2)
    with n1:
        if st.button("⬅️ Previous Topic", use_container_width=True, key="peel_prev"):
            st.session_state[idx_key] = gc.step_index("peel", items, current_idx, -1, skip_done=False)
            st.rerun()
    with n2:
        if st.button("Next Topic ➡️" if solved else "Skip Topic ➡️", type="primary" if solved else "secondary",
                     use_container_width=True, key="peel_next"):
            st.session_state[idx_key] = gc.step_index("peel", items, current_idx, +1)
            st.rerun()
