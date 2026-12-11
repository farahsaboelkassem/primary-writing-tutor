import os
import csv
import json
import random
from typing import Callable, Optional
import streamlit as st

import game_common as gc

DEFAULT_CSV_PATH = "sentence_linking_drills.csv"
SECTION_NAME = "Sentence & Paragraph Gym"   # the word "gym" in this name is how Home and reports find the section


@st.cache_data(ttl=600, show_spinner=False)
def _load_cached(_client, csv_path: str, table_name: str) -> list[dict]:
    return load_drill_bank(csv_path=csv_path, supabase_client=_client, table_name=table_name)


def _diagnose(client, table_name="sentence_linking_drills") -> str:
    """Why did the drills not load? A short plain-English reason for the teacher note."""
    if client is None:
        return "no database connection (check the Supabase secrets)."
    try:
        res = client.table(table_name).select("drill_id").limit(1).execute()
    except Exception as exc:
        return f"the query failed: {type(exc).__name__}: {str(exc)[:200]}"
    if not res.data:
        return ("the query worked but returned 0 rows. Either the table is empty, or Row Level Security is on with no "
                "SELECT policy (and the app is using the anon key).")
    return "the table is readable, so the rows were skipped as unusable (check drill_id values)."


def _drop_invalid(key, options):
    """Stop a remembered menu choice from crashing a menu whose options have changed."""
    if key in st.session_state and st.session_state[key] not in list(options):
        st.session_state.pop(key, None)


def load_drill_bank(csv_path: str = DEFAULT_CSV_PATH, supabase_client=None, table_name: str = "sentence_linking_drills") -> list[dict]:
    """
    Loads drills from Supabase if a client is supplied and reachable;
    otherwise falls back to the local CSV seed file.
    """
    rows = []
    if supabase_client is not None:
        try:
            res = supabase_client.table(table_name).select("*").limit(5000).execute()
            if res.data:
                rows = res.data
        except Exception as exc:
            print(f"[inky] gym: could not read {table_name}: {type(exc).__name__}: {exc}")
            rows = []

    if not rows and os.path.exists(csv_path):
        with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

    cleaned, seen_ids = [], set()
    for r in rows:
        try:
            xp = int(r.get("xp_reward") or 10)
        except (TypeError, ValueError):
            xp = 10
        item = {
            "drill_id": str(r.get("drill_id", "")).strip(),
            "level": str(r.get("level", "LP")).strip().upper(),
            "skill_category": str(r.get("skill_category", "")).strip(),
            "lesson_code": str(r.get("lesson_code", "")).strip(),
            "lesson_title": str(r.get("lesson_title", "")).strip(),
            "rule_tip": str(r.get("rule_tip", "")).strip(),
            "drill_type": str(r.get("drill_type", "mcq")).strip().lower(),
            "prompt_text": str(r.get("prompt_text", "")).strip(),
            "context_snippet": str(r.get("context_snippet", "")).strip(),
            "option_a": str(r.get("option_a", "")).strip(),
            "option_b": str(r.get("option_b", "")).strip(),
            "option_c": str(r.get("option_c", "")).strip(),
            "correct_answer": str(r.get("correct_answer", "")).strip(),
            "forbidden_starters": [
                x.strip().lower()
                for x in str(r.get("forbidden_starters", "")).split("|")
                if x.strip()
            ],
            "required_keywords": [
                x.strip().lower()
                for x in str(r.get("required_keywords", "")).split("|")
                if x.strip()
            ],
            "explanation": str(r.get("explanation", "")).strip(),
            "xp_reward": xp,
        }
        if item["drill_id"] and item["drill_id"] not in seen_ids:
            seen_ids.add(item["drill_id"])
            cleaned.append(item)
    return cleaned


def _deterministic_rewrite_check(user_text: str, drill: dict) -> tuple[bool, str]:
    """
    Fast zero-token rule check for 1-sentence rewrite drills before or instead of LLM grading.
    Checks sentence completeness, forbidden repetitive starters (He/It/Name), and optional target words.
    """
    text = (user_text or "").strip()
    if len(text.split()) < 4:
        return False, "Write a complete sentence with at least 4 words."

    if text[-1] not in ".!?":
        return False, "End your sentence with a period (.), exclamation mark (!), or question mark (?)."

    if not text[0].isupper():
        return False, "Start your sentence with a capital letter."

    lowered = text.lower()
    first_word = lowered.split()[0].strip(",.!?;:'\"")
    forbidden = drill.get("forbidden_starters", [])
    if first_word in forbidden:
        return (
            False,
            f"Otis noticed your sentence still starts with '{first_word}'. Try a time phrase, place phrase, or connector instead!",
        )

    req_keywords = drill.get("required_keywords", [])
    if req_keywords and not any(kw in lowered for kw in req_keywords):
        sample_kw = ", ".join(req_keywords[:4])
        return (
            False,
            f"Try linking your idea using one of the target connectors or bridge words (e.g., {sample_kw}).",
        )

    return True, f"Great job! {drill.get('explanation', '')}".strip()


def render_sentence_linking_arena(
    csv_path: str = DEFAULT_CSV_PATH,
    supabase_client=None,
    award_xp_callback: Optional[Callable[[int, str], None]] = None,
    ai_eval_callback: Optional[Callable[[str, dict], tuple[bool, str]]] = None,
    age_band=None,
    log_activity: Optional[Callable] = None,
):
    """
    Renders the Sentence & Linking Drill Arena in Streamlit.

    Parameters
    ----------
    csv_path : str
        Path to the seed CSV question bank.
    supabase_client : optional
        Supabase client instance if loading drills from DB instead of CSV.
    award_xp_callback : optional callable(xp: int, reason: str)
        Hook into Inkight's auth_progress / session XP tracker.
    ai_eval_callback : optional callable(user_answer: str, drill: dict) -> (passed: bool, feedback: str)
        Optional lightweight LLM grader for 'rewrite' drills after deterministic checks pass.
    age_band : optional
        The student's school stage text. Picks Lower or Upper Primary to start on.
    log_activity : optional
        The app's safe_log_activity. Called once when a mini-lesson is finished.
    """
    gc.celebrate()
    st.markdown("## 🏋️ Sentence & Paragraph Gym")
    st.caption("Workout drills to upgrade choppy sentences and build stronger, better-linked paragraphs—one bite-sized rep at a time.")

    drills = _load_cached(supabase_client, csv_path, "sentence_linking_drills")
    if not drills:
        _load_cached.clear()   # never keep an empty result: try again on the next run
        st.info("The Gym is being set up. Come back soon!")
        st.caption(f"Teacher note: no drills found. Supabase: {_diagnose(supabase_client)} "
                   f"Fallback file `{csv_path}` was not found next to app.py either.")
        return

    # Initialize session state keys
    st.session_state.setdefault("sl_completed_ids", set())
    st.session_state.setdefault("sl_xp_earned", 0)
    st.session_state.setdefault("sl_streak", 0)
    st.session_state.setdefault("sl_feedback", None)
    st.session_state.setdefault("sl_logged_lessons", set())

    # Start on the student's own level, and follow them if they change their school stage.
    if age_band is not None and st.session_state.get("sl_stage_seen") != str(age_band):
        st.session_state["sl_stage_seen"] = str(age_band)
        st.session_state["sl_level_select"] = "LP" if str(age_band).startswith("Lower") else "UP"

    # Top Filter Bar: Level -> Skill Category -> Lesson
    col_lvl, col_cat, col_les = st.columns([1, 1.4, 1.8])
    with col_lvl:
        level_choice = st.selectbox(
            "Level Track",
            options=["LP", "UP"],
            format_func=lambda x: "Lower Primary (LP)" if x == "LP" else "Upper Primary (UP)",
            key="sl_level_select",
        )

    level_drills = [d for d in drills if d["level"] == level_choice]
    categories = sorted(list({d["skill_category"] for d in level_drills}))
    if not categories:
        st.info("No drills are ready for this level yet. Try the other level track!")
        return
    _drop_invalid("sl_cat_select", categories)

    with col_cat:
        cat_choice = st.selectbox(
            "Skill Focus",
            options=categories,
            key="sl_cat_select",
        )

    cat_drills = [d for d in level_drills if d["skill_category"] == cat_choice]
    lessons_map = {}
    for d in cat_drills:
        label = f"{d['lesson_code']}: {d['lesson_title']}"
        lessons_map.setdefault(label, []).append(d)

    _drop_invalid("sl_lesson_select", list(lessons_map.keys()))
    with col_les:
        lesson_label = st.selectbox(
            "Mini-Lesson",
            options=list(lessons_map.keys()),
            key="sl_lesson_select",
        )

    active_drills = lessons_map.get(lesson_label, [])
    if not active_drills:
        st.info("No drills available for this selection yet.")
        return

    # Progress & XP Strip
    completed_in_lesson = sum(1 for d in active_drills if d["drill_id"] in st.session_state["sl_completed_ids"])
    m1, m2, m3 = st.columns(3)
    m1.metric("Lesson Progress", f"{completed_in_lesson} / {len(active_drills)}")
    m2.metric("Gym XP", f"{st.session_state['sl_xp_earned']} XP")
    m3.metric("Current Streak", f"{st.session_state['sl_streak']} 🔥")
    st.progress(completed_in_lesson / max(len(active_drills), 1))

    # Pick current drill index per lesson
    idx_key = f"sl_idx_{level_choice}_{lesson_label}"
    st.session_state.setdefault(idx_key, 0)
    current_idx = st.session_state[idx_key] % len(active_drills)
    drill = active_drills[current_idx]

    # One-line rule reminder
    st.info(f"**Otis's Rule Tip:** {drill['rule_tip']}")

    # Drill Card Container
    with st.container(border=True):
        badge_status = "✅ Completed" if drill["drill_id"] in st.session_state["sl_completed_ids"] else f"⭐ +{drill['xp_reward']} XP"
        st.markdown(f"**Drill {current_idx + 1} of {len(active_drills)}** · `{drill['drill_id']}` · {badge_status}")
        st.markdown(f"### {drill['prompt_text']}")

        if drill["context_snippet"]:
            st.markdown(f"> {drill['context_snippet']}")

        form_key = f"sl_form_{drill['drill_id']}_{current_idx}"
        with st.form(key=form_key):
            user_response = ""
            if drill["drill_type"] in ("mcq", "chip"):
                options = [opt for opt in [drill["option_a"], drill["option_b"], drill["option_c"]] if opt]
                user_response = st.radio(
                    "Choose the best option:",
                    options=options,
                    index=None,
                    key=f"radio_{form_key}",
                )
            else:
                user_response = st.text_input(
                    "Type your improved sentence:",
                    placeholder="Write one complete, linked sentence...",
                    key=f"input_{form_key}",
                )

            submitted = st.form_submit_button("Check Answer", type="primary")

        if submitted:
            if not user_response:
                st.warning("Please select or type an answer before checking.")
            else:
                passed = False
                feedback_msg = ""

                if drill["drill_type"] in ("mcq", "chip"):
                    passed = user_response.strip().lower() == drill["correct_answer"].strip().lower()
                    if passed:
                        feedback_msg = f"Spot on! {drill['explanation']}"
                    else:
                        feedback_msg = f"Not quite. Best answer: **{drill['correct_answer']}**. {drill['explanation']}"
                else:
                    # Step 1: Deterministic check first (0 tokens)
                    passed, feedback_msg = _deterministic_rewrite_check(user_response, drill)
                    # Step 2: Optional LLM check if configured and deterministic check passed
                    if passed and ai_eval_callback is not None:
                        passed, feedback_msg = ai_eval_callback(user_response, drill)

                st.session_state["sl_feedback"] = (drill["drill_id"], passed, feedback_msg)

                if passed:
                    st.session_state["sl_streak"] += 1
                    if drill["drill_id"] not in st.session_state["sl_completed_ids"]:
                        st.session_state["sl_completed_ids"].add(drill["drill_id"])
                        st.session_state["sl_xp_earned"] += drill["xp_reward"]
                        if award_xp_callback is not None:
                            award_xp_callback(drill["xp_reward"], f"Drill {drill['drill_id']}")
                        gc.flash(f"⭐ +{drill['xp_reward']} XP")
                        # One activity-log entry when the whole mini-lesson is finished.
                        done_now = sum(1 for d in active_drills if d["drill_id"] in st.session_state["sl_completed_ids"])
                        lesson_key = f"{level_choice}|{lesson_label}"
                        if done_now == len(active_drills) and lesson_key not in st.session_state["sl_logged_lessons"]:
                            st.session_state["sl_logged_lessons"].add(lesson_key)
                            gc.queue_balloons()
                            if log_activity is not None:
                                log_activity(
                                    "quiz", SECTION_NAME, lesson_label,
                                    score_or_grade=f"{done_now}/{len(active_drills)}",
                                    genre_or_skill=cat_choice,
                                    xp_earned=sum(d["xp_reward"] for d in active_drills),
                                )
                else:
                    st.session_state["sl_streak"] = 0
                st.rerun()   # refresh the progress, XP and streak numbers above

        # Show feedback for active drill
        fb = st.session_state.get("sl_feedback")
        if fb and fb[0] == drill["drill_id"]:
            _, is_ok, msg = fb
            if is_ok:
                st.success(msg)
                if drill["drill_type"] == "rewrite" and drill["correct_answer"]:
                    st.caption(f"**WAGOLL Sample:** {drill['correct_answer']}")
            else:
                st.error(msg)

        # Navigation row
        nav1, nav2, nav3 = st.columns([1, 1, 2])
        with nav1:
            if st.button("⬅️ Previous", key=f"prev_{form_key}"):
                st.session_state[idx_key] = (current_idx - 1) % len(active_drills)
                st.session_state["sl_feedback"] = None
                st.rerun()
        with nav2:
            if st.button("Next Drill ➡️", key=f"next_{form_key}"):
                st.session_state[idx_key] = (current_idx + 1) % len(active_drills)
                st.session_state["sl_feedback"] = None
                st.rerun()


if __name__ == "__main__":
    st.set_page_config(page_title="Inkight - Sentence & Paragraph Gym", page_icon="🦉", layout="centered")
    render_sentence_linking_arena()
