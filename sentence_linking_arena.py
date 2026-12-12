import csv
import os
import re
from typing import Callable, Optional
import streamlit as st


DEFAULT_CSV_PATH = "sentence_linking_drills.csv"


def _lesson_sort_key(lesson_code: str) -> tuple[int, str]:
    match = re.search(r"(\d+)", str(lesson_code or ""))
    num = int(match.group(1)) if match else 9999
    return (num, str(lesson_code or ""))


DEFAULT_LESSON_CAROUSELS = {
    "L1": [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": "Ditch Repetitive 'He / It / Name' Starters",
            "body": "When every sentence starts with **He**, **It**, or a character's name, your writing sounds choppy like a list. In this lesson, you will spot repetitive starters and swap them for fresher openings.",
            "before": "Tom walked to the pond. He saw a green frog. It jumped onto a lily pad.",
            "after": "Tom walked to the pond. **With a loud splash,** the frog leaped onto a lily pad.",
        },
        {
            "badge": "Slide 2 of 3 · How to Do It",
            "title": "Move WHEN or WHERE to the Front",
            "body": "Look for a time word or place phrase in your sentence and move it to the very front, followed by a **comma ( , )**.",
            "before": "Sara walked out the front door minutes later.",
            "after": "**Minutes later,** she walked out the front door.",
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Your Drill Checklist",
            "body": "1. Read the short story snippet carefully.\n2. Pick or write an opening that **does not** begin with *He*, *It*, or the repeated name.\n3. Check for a **capital letter** at the start and **end punctuation** (`.`, `!`, `?`).",
            "before": "He showed the key to his sister right away.",
            "after": "**Right away,** Leo showed the rusty key to his sister.",
        },
    ],
    "L2": [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": "Set the Scene with Time & Place Chips",
            "body": "Strong writers tell the reader **when** or **where** the action happens before naming who did it. This pulls the reader right into the moment.",
            "before": "The baker pulled warm bread from the oven.",
            "after": "**Inside the cozy bakery,** the baker pulled warm bread from the oven.",
        },
        {
            "badge": "Slide 2 of 3 · How to Do It",
            "title": "Use a Scene-Setting Phrase + Comma",
            "body": "Choose a clear place phrase (*In the attic,*, *Beneath the old oak tree,*) or time phrase (*At sunrise,*, *Right away,*) and put a comma right after it.",
            "before": "He found a rusty key in the attic.",
            "after": "**In the dusty attic,** Leo discovered a rusty key.",
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Your Drill Checklist",
            "body": "1. Spot the repeated pronoun or name.\n2. Replace or rewrite the opener with a **when** or **where** phrase.\n3. Make sure your rewritten sentence is a complete thought.",
            "before": "He was in the kitchen. He baked bread.",
            "after": "**Early that morning,** the baker pulled warm loaves from the oven.",
        },
    ],
    "L3": [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": "Upgrade Openers with Clauses & -ing Actions",
            "body": "Instead of writing two short, disconnected sentences, combine or open them with a dependent clause (**Although**, **Because**) or an **-ing** action phrase.",
            "before": "The trail looked steep and rocky. The scouts reached the summit before noon.",
            "after": "**Although the trail looked steep and rocky,** the scouts reached the summit before noon.",
        },
        {
            "badge": "Slide 2 of 3 · Watch Out for Tricky Openers!",
            "title": "Match the Subject After the Comma",
            "body": "When you start with an **-ing** action, the person doing that action **must** come right after the comma.",
            "before": "Walking into the dark lab, the monitor flickered at Omar.",
            "after": "**Walking into the dark lab, Omar** noticed the flickering monitor.",
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Your Drill Checklist",
            "body": "1. Avoid starting three sentences in a row with the same noun or pronoun.\n2. Use **Because**, **Although**, or an **-ing** phrase cleanly.\n3. Check that the comma separates the opener from the main clause.",
            "before": "The scientist measured it. The scientist heated it. The scientist recorded it.",
            "after": "**Once the bubbles appeared,** she recorded the temperature rise.",
        },
    ],
    "L4": [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": "Build Time-Order & Echo-Word Bridges",
            "body": "Sentences in a paragraph should hold hands, not stand apart. Link Sentence 2 to Sentence 1 using **sequence words** (*First, Next, Finally*) or by **echoing a key noun**.",
            "before": "The hikers reached a narrow wooden bridge. Something creaked.",
            "after": "The hikers reached a narrow wooden bridge. **That shaky bridge** creaked with every step.",
        },
        {
            "badge": "Slide 2 of 3 · How to Do It",
            "title": "Two Easy Bridge Moves",
            "body": "- **Time Bridge:** Use *First,*, *Next,*, *After that,*, or *Finally,* for steps.\n- **Echo Bridge:** Pick up an important noun from the end of Sentence 1 and reuse it in Sentence 2.",
            "before": "First, plant the seeds in damp soil. Put the pot by a window.",
            "after": "First, plant the seeds in damp soil. **Next,** place the pot near a sunny window.",
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Your Drill Checklist",
            "body": "1. Read Sentence 1 to find the key idea or step.\n2. Pick the bridge word or follow-up sentence that connects directly to it.\n3. Skip any option that jumps to a random topic.",
            "before": "The puppy chewed my slipper. My favorite color is blue.",
            "after": "The puppy chewed my slipper. **That slipper** now has two teeth marks in it.",
        },
    ],
    "L5": [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": "Stay Locked on One Topic",
            "body": "Every sentence in a paragraph has one job: support the **topic sentence**. If a sentence wanders off to a new subject, cut it!",
            "before": "Honeybees keep their hive clean and safe. Bears like to sleep in winter.",
            "after": "Honeybees keep their hive clean and safe. **Guard bees** watch the entrance to stop intruders.",
        },
        {
            "badge": "Slide 2 of 3 · How to Do It",
            "title": "Test Every Sentence Against the Topic",
            "body": "Ask yourself: *Does this sentence explain, prove, or give an example of the topic sentence?* If not, it does not belong in the paragraph.",
            "before": "Topic: Honeybees protect their hive. -> My uncle bought a bicycle.",
            "after": "Topic: Honeybees protect their hive. -> **Worker bees** fan their wings to keep the hive cool.",
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Your Drill Checklist",
            "body": "1. Read the **Topic** line at the top of the snippet.\n2. Select the sentence that directly supports that exact main idea.",
            "before": "My uncle bought a new bicycle yesterday.",
            "after": "Guard bees watch the entrance to stop intruders from entering.",
        },
    ],
    "L6": [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": "Use Purpose Connectors (Contrast vs. Result)",
            "body": "Instead of overusing *and* or *so*, pick a connector that shows the exact logical link between two ideas.",
            "before": "Solar panels cost more upfront, and they lower bills for years.",
            "after": "Solar panels cost more upfront; **however,** they lower electricity bills for years.",
        },
        {
            "badge": "Slide 2 of 3 · Connector Cheat Sheet",
            "title": "Match the Connector to Its Job",
            "body": "- **Contrast:** *however, although, on the other hand*\n- **Cause & Result:** *therefore, as a result, consequently*",
            "before": "Heavy silt blocked the canal; meanwhile, farmers cleared it.",
            "after": "Heavy silt blocked the canal; **therefore,** farmers had to clear the channel.",
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Your Drill Checklist",
            "body": "1. Decide whether Sentence 2 shows a **contrast** or a **result**.\n2. Choose the connector that matches that logical relationship.",
            "before": "Heavy silt blocked the canal; meanwhile, farmers cleared it.",
            "after": "Heavy silt blocked the canal; **therefore,** farmers cleared the channel.",
        },
    ],
    "L7": [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": "Weave Lexical Bridges for Paragraph Flow",
            "body": "Strong paragraphs carry a key concept from the end of one sentence straight into the next sentence—without falling back on *It* or *They*.",
            "before": "Strong ocean currents carry tiny pieces of plastic far from shore. They hurt turtles.",
            "after": "Strong ocean currents carry tiny pieces of plastic far from shore. **Because these currents spread microplastics so widely,** sea turtles often mistake them for food.",
        },
        {
            "badge": "Slide 2 of 3 · How to Do It",
            "title": "Echo Key Words + Vary Your Opener",
            "body": "1. Spot the key nouns in Sentence 1 (*ocean currents*, *plastic*).\n2. Start Sentence 2 with a clause or phrase (**Because...**, **As these...**) that echoes one of those key words.",
            "before": "They travel thousands of miles.",
            "after": "**Carried by these powerful currents,** microplastics reach even remote beaches.",
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Your Drill Checklist",
            "body": "1. Write **one complete sentence** that builds on Sentence 1.\n2. **Do not** begin with *It* or *They*.\n3. Include a bridge word echoing the topic (*currents*, *microplastics*, *plastic*, *ocean*).",
            "before": "It is bad for ocean animals.",
            "after": "**When marine animals swallow these plastics,** the waste can block their stomachs.",
        },
    ],
    "L8": [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": "Open Fiction Settings with Varied Starters",
            "body": "Instead of starting every story scene the same way, vary your openings using **Subject + Verb**, **Where/When + comma**, **Questions**, or **-ing / -ed / -ly + comma**.",
            "before": "The forest was dark. Trees were tall. A wolf howled.",
            "after": "**Deep inside the shadowy pine forest,** a lone wolf howled at the rising moon.",
        },
        {
            "badge": "Slide 2 of 3 · How to Do It",
            "title": "Pick the Right Starter for the Mood",
            "body": "- **Where/When + comma:** *By the rocky shore,* / *Before sunrise,*\n- **-ing / -ed + comma:** *Shivering in the damp cave,* / *Surrounded by tall reeds,*\n- **Question or -ly + comma:** *What echoed across the canyon?* / *Quietly, mist covered the valley.*",
            "before": "He opened the door. It was creaky.",
            "after": "**Slowly,** Leo pushed open the creaky cellar door.",
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Your Fiction Setting Checklist",
            "body": "1. Establish **where** or **when** the scene takes place.\n2. Include a **comma** after Where/When, -ing/-ed, or -ly openers.\n3. Check capital letters and end punctuation (`.`, `!`, `?`).",
            "before": "the cave was cold",
            "after": "**Damp and echoing,** the sea cave smelled of salt and kelp.",
        },
    ],
}


BUILTIN_FALLBACK_DRILLS = [
    {
        "drill_id": "GYM-L1-001",
        "level": "LP",
        "skill_category": "Sentence Openers",
        "lesson_code": "L1",
        "lesson_title": "Ditching He / It / Name Starters",
        "rule_tip": "Move WHEN or WHERE to the front of a sentence so every line does not start with He, It, or a name.",
        "drill_type": "mcq",
        "prompt_text": "Which sentence avoids starting with 'He', 'It', or a character's name?",
        "context_snippet": "Tom walked to the pond. He saw a green frog. It jumped onto a lily pad.",
        "option_a": "He hopped into the cool water.",
        "option_b": "With a loud splash, the frog leaped into the cool water.",
        "option_c": "Tom watched the frog swim away.",
        "correct_answer": "With a loud splash, the frog leaped into the cool water.",
        "forbidden_starters": [],
        "required_keywords": [],
        "explanation": "Starting with 'With a loud splash,' adds action and breaks up repetitive name/pronoun openers.",
        "xp_reward": 10,
    },
]


def _emit_activity(log_activity: Optional[Callable], event_name: str, payload: dict):
    if log_activity is None:
        return
    try:
        log_activity(event_name, payload)
    except TypeError:
        try:
            log_activity(payload)
        except Exception:
            pass
    except Exception:
        pass


def load_drill_bank(
    csv_path: str = DEFAULT_CSV_PATH,
    supabase_client=None,
    table_name: str = "sentence_linking_drills",
) -> list[dict]:
    rows = []
    if supabase_client is not None:
        try:
            res = supabase_client.table(table_name).select("*").execute()
            data = getattr(res, "data", None)
            if isinstance(data, list) and len(data) > 0:
                rows = data
        except Exception:
            rows = []

    if not rows:
        for candidate in [csv_path, "sentence_linking_drills-v2.csv", "sentence_linking_drills.csv"]:
            if candidate and os.path.exists(candidate):
                try:
                    with open(candidate, mode="r", encoding="utf-8-sig", newline="") as f:
                        reader = csv.DictReader(f)
                        rows = list(reader)
                    if rows:
                        break
                except Exception:
                    rows = []

    if not rows:
        rows = list(BUILTIN_FALLBACK_DRILLS)

    cleaned = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        try:
            xp_val = int(float(r.get("xp_reward") or 10))
        except Exception:
            xp_val = 10
        item = {
            "drill_id": str(r.get("drill_id", "")).strip(),
            "level": str(r.get("level", "")).strip().upper(),
            "skill_category": str(r.get("skill_category", "Sentence Skills")).strip() or "Sentence Skills",
            "lesson_code": str(r.get("lesson_code", "L1")).strip().upper() or "L1",
            "lesson_title": str(r.get("lesson_title", "Sentence Practice")).strip() or "Sentence Practice",
            "rule_tip": str(r.get("rule_tip", "")).strip(),
            "drill_type": str(r.get("drill_type", "mcq")).strip().lower() or "mcq",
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
            "xp_reward": xp_val,
        }
        if item["drill_id"]:
            cleaned.append(item)

    cleaned.sort(key=lambda d: (_lesson_sort_key(d["lesson_code"]), d["drill_id"]))
    return cleaned


def _get_slides_for_lesson(lesson_code: str, lesson_title: str, sample_drill: dict) -> list[dict]:
    if lesson_code in DEFAULT_LESSON_CAROUSELS:
        return DEFAULT_LESSON_CAROUSELS[lesson_code]
    return [
        {
            "badge": "Slide 1 of 3 · The Goal",
            "title": f"{lesson_code}: {lesson_title}",
            "body": sample_drill.get("rule_tip") or "Practice upgrading your sentences and linking ideas smoothly.",
            "before": sample_drill.get("context_snippet", ""),
            "after": sample_drill.get("correct_answer", ""),
        },
        {
            "badge": "Slide 2 of 3 · Example Walkthrough",
            "title": "See How It Works",
            "body": sample_drill.get("explanation") or "Compare the rough version with the upgraded version below.",
            "before": sample_drill.get("context_snippet", ""),
            "after": sample_drill.get("correct_answer", ""),
        },
        {
            "badge": "Slide 3 of 3 · What's Expected",
            "title": "Ready for Your Drills?",
            "body": "Read each prompt carefully, apply the rule tip above, and check your answer to earn XP!",
            "before": "",
            "after": "",
        },
    ]


def _deterministic_rewrite_check(user_text: str, drill: dict) -> tuple[bool, str]:
    text = (user_text or "").strip()
    if len(text.split()) < 4:
        return False, "Write a complete sentence with at least 4 words."
    if text[-1] not in ".!?":
        return False, "End your sentence with a period (.), exclamation mark (!), or question mark (?)."
    if not text[0].isupper():
        return False, "Start your sentence with a capital letter."
    lowered = text.lower()
    punct_chars = ",.!?;:" + chr(39) + chr(34) + "`"
    first_word = lowered.split()[0].strip(punct_chars)
    forbidden = drill.get("forbidden_starters", [])
    if first_word in forbidden:
        return False, f"Otis noticed your sentence still starts with '{first_word}'. Try a time phrase, place phrase, or connector instead!"
    req_keywords = drill.get("required_keywords", [])
    if req_keywords and not any(kw in lowered for kw in req_keywords):
        sample_kw = ", ".join(req_keywords[:4])
        return False, f"Try linking your idea using one of the target connectors or bridge words (e.g., {sample_kw})."
    return True, f"Great job! {drill.get('explanation', '')}".strip()


def _render_lesson_carousel(lesson_code: str, lesson_title: str, sample_drill: dict):
    slides = _get_slides_for_lesson(lesson_code, lesson_title, sample_drill)
    slide_key = f"gym_slide_{lesson_code}"
    st.session_state.setdefault(slide_key, 0)
    current_slide = st.session_state[slide_key] % len(slides)
    slide = slides[current_slide]
    with st.container(border=True):
        top_left, top_right = st.columns([3, 1])
        with top_left:
            st.caption(f"🦉 **Otis's Lesson Guide** · {slide['badge']}")
            st.markdown(f"#### {slide['title']}")
        with top_right:
            dots = " ".join(["●" if i == current_slide else "○" for i in range(len(slides))])
            st.markdown(f"<div style='text-align:right; font-size:1.1rem; padding-top:0.4rem;'>{dots}</div>", unsafe_allow_html=True)
        st.markdown(slide["body"])
        if slide.get("before") or slide.get("after"):
            ex1, ex2 = st.columns(2)
            if slide.get("before"):
                with ex1:
                    st.markdown("**Before (Choppy / Weak)**")
                    st.warning(slide["before"])
            if slide.get("after"):
                with ex2:
                    st.markdown("**After (Upgraded)**")
                    st.success(slide["after"])
        c_prev, c_mid, c_next = st.columns([1, 2, 1])
        with c_prev:
            if st.button("◀ Prev Tip", key=f"c_prev_{lesson_code}", disabled=(current_slide == 0), use_container_width=True):
                st.session_state[slide_key] = max(0, current_slide - 1)
                st.rerun()
        with c_mid:
            st.markdown(f"<div style='text-align:center; color:gray; padding-top:0.35rem;'>Guide Card {current_slide + 1} of {len(slides)}</div>", unsafe_allow_html=True)
        with c_next:
            if current_slide < len(slides) - 1:
                if st.button("Next Tip ▶", key=f"c_next_{lesson_code}", type="primary", use_container_width=True):
                    st.session_state[slide_key] = current_slide + 1
                    st.rerun()
            else:
                st.button("✅ Ready!", key=f"c_done_{lesson_code}", disabled=True, use_container_width=True)


def render_sentence_linking_arena(
    csv_path: str = DEFAULT_CSV_PATH,
    supabase_client=None,
    award_xp_callback: Optional[Callable[[int, str], None]] = None,
    ai_eval_callback: Optional[Callable[[str, dict], tuple[bool, str]]] = None,
    log_activity: Optional[Callable] = None,
    **kwargs,
):
    st.info("DEBUG 1: Entered render_sentence_linking_arena()")
    try:
        st.markdown("## 🏋️ Sentence & Paragraph Gym")
        st.caption("DEBUG 2: Drew Gym header")
        st.caption("Workout drills to upgrade choppy sentences and build stronger, better-linked paragraphs—one lesson at a time.")

        drills = load_drill_bank(csv_path=csv_path, supabase_client=supabase_client)
        st.caption(f"DEBUG 3: Loaded {len(drills)} drills")
        if not drills:
            st.warning("No drills were loaded. Check your CSV or Supabase `sentence_linking_drills` table.")
            return

        st.session_state.setdefault("sl_completed_ids", set())
        st.session_state.setdefault("sl_xp_earned", 0)
        st.session_state.setdefault("sl_streak", 0)
        st.session_state.setdefault("sl_feedback", None)

        lessons_ordered = []
        lessons_by_label = {}
        lesson_meta = {}
        for d in drills:
            num_match = re.search(r"(\d+)", d["lesson_code"])
            lesson_num = num_match.group(1) if num_match else d["lesson_code"]
            label = f"Lesson {lesson_num}: {d['lesson_title']} ({d['skill_category']})"
            if label not in lessons_by_label:
                lessons_ordered.append(label)
                lessons_by_label[label] = []
                lesson_meta[label] = (d["lesson_code"], d["lesson_title"])
            lessons_by_label[label].append(d)

        if "gym_lesson_select" in st.session_state and st.session_state["gym_lesson_select"] not in lessons_ordered:
            st.session_state["gym_lesson_select"] = lessons_ordered[0]

        total_completed = len(st.session_state["sl_completed_ids"])
        col_les, col_xp, col_str = st.columns([2.6, 1, 1])
        with col_les:
            lesson_label = st.selectbox("Choose Lesson (in order)", options=lessons_ordered, key="gym_lesson_select")
        with col_xp:
            st.metric("Gym XP", f"{st.session_state['sl_xp_earned']} XP")
        with col_str:
            st.metric("Streak", f"{st.session_state['sl_streak']} 🔥")

        active_drills = lessons_by_label.get(lesson_label, [])
        if not active_drills:
            st.info("No drills available for this lesson yet.")
            return

        lesson_code, lesson_title = lesson_meta[lesson_label]
        _render_lesson_carousel(lesson_code, lesson_title, active_drills[0])

        st.markdown("---")

        completed_in_lesson = sum(1 for d in active_drills if d["drill_id"] in st.session_state["sl_completed_ids"])
        st.markdown(f"**Lesson Progress:** `{completed_in_lesson} / {len(active_drills)}` drills completed · Total Gym Completed: `{total_completed} / {len(drills)}`")
        st.progress(completed_in_lesson / max(len(active_drills), 1))

        idx_key = f"gym_idx_{lesson_code}"
        st.session_state.setdefault(idx_key, 0)
        current_idx = st.session_state[idx_key] % len(active_drills)
        drill = active_drills[current_idx]

        with st.container(border=True):
            badge_status = "✅ Completed" if drill["drill_id"] in st.session_state["sl_completed_ids"] else f"⭐ +{drill['xp_reward']} XP"
            st.markdown(f"**Drill {current_idx + 1} of {len(active_drills)}** · `{drill['drill_id']}` · {badge_status}")
            st.markdown(f"### {drill['prompt_text']}")
            if drill["context_snippet"]:
                st.markdown(f"> {drill['context_snippet']}")

            form_key = f"gym_form_{drill['drill_id']}_{current_idx}"
            with st.form(key=form_key):
                user_response = ""
                if drill["drill_type"] in ("mcq", "chip"):
                    options = [opt for opt in [drill["option_a"], drill["option_b"], drill["option_c"]] if opt]
                    user_response = st.radio("Choose the best option:", options=options, index=None, key=f"radio_{form_key}")
                else:
                    user_response = st.text_input("Type your improved sentence:", placeholder="Write one complete, linked sentence...", key=f"input_{form_key}")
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
                        passed, feedback_msg = _deterministic_rewrite_check(user_response, drill)
                        if passed and ai_eval_callback is not None:
                            passed, feedback_msg = ai_eval_callback(user_response, drill)
                    st.session_state["sl_feedback"] = (drill["drill_id"], passed, feedback_msg)
                    if passed:
                        st.session_state["sl_streak"] += 1
                        xp_gained = 0
                        if drill["drill_id"] not in st.session_state["sl_completed_ids"]:
                            st.session_state["sl_completed_ids"].add(drill["drill_id"])
                            xp_gained = drill["xp_reward"]
                            st.session_state["sl_xp_earned"] += xp_gained
                            if award_xp_callback is not None:
                                award_xp_callback(xp_gained, f"Gym {drill['drill_id']}")
                        _emit_activity(log_activity, "sentence_gym_drill_passed", {"arena": "sentence_paragraph_gym", "drill_id": drill["drill_id"], "lesson_code": drill["lesson_code"], "passed": True, "xp_awarded": xp_gained})
                    else:
                        st.session_state["sl_streak"] = 0
                        _emit_activity(log_activity, "sentence_gym_drill_retry", {"arena": "sentence_paragraph_gym", "drill_id": drill["drill_id"], "lesson_code": drill["lesson_code"], "passed": False})

            fb = st.session_state.get("sl_feedback")
            if fb and fb[0] == drill["drill_id"]:
                _, is_ok, msg = fb
                if is_ok:
                    st.success(msg)
                    if drill["drill_type"] == "rewrite" and drill["correct_answer"]:
                        st.caption(f"**WAGOLL Sample:** {drill['correct_answer']}")
                else:
                    st.error(msg)

            nav1, nav2, nav3 = st.columns([1, 1, 1.3])
            with nav1:
                if st.button("⬅️ Previous Drill", key=f"prev_{form_key}", use_container_width=True):
                    st.session_state[idx_key] = (current_idx - 1) % len(active_drills)
                    st.session_state["sl_feedback"] = None
                    st.rerun()
            with nav2:
                if st.button("Next Drill ➡️", key=f"next_{form_key}", use_container_width=True):
                    st.session_state[idx_key] = (current_idx + 1) % len(active_drills)
                    st.session_state["sl_feedback"] = None
                    st.rerun()
            with nav3:
                curr_lesson_pos = lessons_ordered.index(lesson_label)
                if curr_lesson_pos < len(lessons_ordered) - 1:
                    if st.button("Next Lesson ⏭️", key=f"next_les_{form_key}", use_container_width=True):
                        st.session_state["gym_lesson_select"] = lessons_ordered[curr_lesson_pos + 1]
                        st.session_state["sl_feedback"] = None
                        st.rerun()
    except Exception as exc:
        st.error(f"Sentence & Paragraph Gym error: {exc}")
        st.exception(exc)


if __name__ == "__main__":
    st.set_page_config(page_title="Inkight - Sentence & Paragraph Gym", page_icon="🏋️", layout="centered")
    render_sentence_linking_arena()
