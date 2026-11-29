"""The Writing Adventure - Base Streamlit App, UI, Database & API Routing"""

import base64
from datetime import datetime
from io import BytesIO
import json
import math
import os
import random
import re
import time

from openai import OpenAI
from PIL import Image
import streamlit as st

try:
    from fpdf import FPDF
    FPDF_AVAILABLE = True
except ImportError:
    FPDF_AVAILABLE = False

from writing_tutor import (
    AGE_BANDS,
    BLOCK_ICONS,
    CATEGORY_COLORS,
    CATEGORY_ICONS,
    CATEGORY_LABELS,
    FICTION_STYLES,
    GRAMMAR_TOPICS,
    LANGUAGE_EXAMPLES,
    NON_FICTION_SUBGENRES,
    PERSUASIVE_LAYOUTS,
    RUBRICS,
    SINGLE_LINE_BLOCKS,
    STAGE6_CODES,
    SUBGENRE_ICONS,
    SUBGENRE_KEY,
    apply_word_count_rules,
    block_ai_guide_prompt,
    block_extra_help_prompt,
    block_feedback_prompt,
    canonical_subgenre,
    get_blocks,
    get_carousel_cards,
    get_step_blueprint_and_wagoll,
    piece_marking_prompt,
    quiz_prompt,
    toolkit_prompt,
    transcription_messages,
    whole_prompt_idea_prompt,
    word_count,
    worksheet_content_prompt,
)

# ------------------------------------------------------------------
# Page & Theme
# ------------------------------------------------------------------
st.set_page_config(
    page_title="The Writing Adventure",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

from reading_section import render_reading_section, READING_UNIVERSE_CSS
from dictation import dictation_button, join_text
from games_arena import render_games_arena
from lesson_catalog import catalog_for
from parent_reports import handle_report_links, render_parent_reports
from next_steps import build_next_steps, render_next_steps
from spelling_arena import SPELLING_UNIVERSE_CSS, render_spelling_arena
from landing_page import (
    HOME_UNIVERSE_CSS, NAV_ARENA, NAV_DOJO, NAV_GAMES, NAV_GRAMMAR, NAV_HOME, NAV_LANGUAGE, NAV_OPTIONS,
    NAV_PROGRESS, NAV_READING, NAV_SPELLING, NAV_VAULT, apply_pending_nav, render_home,
)
from session_store import (
    autosave_state, drop_invalid_choice, end_session, ensure_session, restore_state, resume_session, saved_note,
)
from safeguarding import (
    blocked_for, check_model_flags, clear_block, is_overridden, render_block, set_block, take_force,
)
from auth_progress import (
    render_auth_page,
    render_profile_progress_tab,
    sign_out_student,
    get_student_dashboard_data,
    log_student_activity,
    upsert_student_vocabulary,
    add_xp,
)

profile = st.session_state.get("student_profile")

# LOCAL TESTING ONLY: run `DEV_SKIP_LOGIN=1 streamlit run app.py` (Mac/Linux) or
# `$env:DEV_SKIP_LOGIN=1; streamlit run app.py` (Windows PowerShell) to skip sign-in.
# It uses an environment variable, so it can never switch on in the deployed app.
if not profile and os.environ.get("DEV_SKIP_LOGIN") == "1":
    profile = {
        "student_id": "dev-test-student",
        "display_name": "Test Student",
        "current_title": "Novice Scribbler",
        "xp_points": 0,
        "badges": [],
    }
    st.session_state["student_profile"] = profile


def get_db():
    """The database connection, or None. Never raises."""
    try:
        from auth_progress import get_supabase_client
        return get_supabase_client()
    except Exception as exc:
        print(f"[inky] no database connection: {exc}")
        return None


# Links in report emails (confirm / stop) work without signing in.
if handle_report_links(get_db()):
    st.stop()

if not profile:
    profile = resume_session()

if not profile:
    render_auth_page()
    st.stop()

# Stay signed in after a refresh, and put back any work in progress.
ensure_session(profile["student_id"])
restore_state(profile["student_id"])

# ------------------------------------------------------------------
# Theme: shared look + one atmosphere (background universe) per section
# ------------------------------------------------------------------
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;600;700;800&family=Fredoka:wght@400;600;700&family=Nunito:wght@400;600;700;800&family=Patrick+Hand&display=swap');

:root {
  --ink: #2b2a4a; --muted: #64637f; --paper: #fffdf7; --line: #e8e4f3;
  --accent: #6b63d9; --accent-light: #7a72e6; --accent-dark: #4a43b0; --accent-soft: #eeecff;
  --hero-a: #3d3499; --hero-b: #8a63d8;
}

/* ---------- Base type ---------- */
html, body, [class*="css"] { font-family: 'Nunito', system-ui, sans-serif !important; }
[data-testid="stIconMaterial"], [class*="material-symbols"], .material-icons {
  font-family: 'Material Symbols Rounded', 'Material Icons' !important;
}
h1, h2, h3, h4, h5, [data-testid="stHeading"] {
  font-family: 'Baloo 2', cursive !important; color: var(--ink) !important; letter-spacing: .1px;
}
h1 { font-size: clamp(2rem, 4vw, 2.7rem) !important; font-weight: 800 !important; }
h2 { font-size: clamp(1.6rem, 3vw, 2.1rem) !important; font-weight: 800 !important; }
h3 { font-size: 1.4rem !important; font-weight: 700 !important; }
p, li, label, [data-testid="stMarkdownContainer"] { color: var(--ink); font-size: 1.03rem; line-height: 1.6; }
small, .stCaption, [data-testid="stCaptionContainer"] { color: var(--muted) !important; font-size: .94rem !important; }

/* ---------- Page shell: universe behind, paper panel in front ---------- */
.stApp { isolation: isolate; color: var(--ink); }
.stApp::before, .stApp::after { content: ""; position: fixed; pointer-events: none; z-index: -1; }
.stApp::before { inset: 0; }
.stApp::after { left: 0; right: 0; bottom: 0; }
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stDecoration"] { display: none !important; }
[data-testid="stToolbar"] {
  background: rgba(255,255,255,.92); border-radius: 999px; padding: 2px 8px;
  top: .55rem !important; right: 1rem !important; box-shadow: 0 2px 12px rgba(20,16,60,.22);
}
.block-container, [data-testid="stMainBlockContainer"] {
  width: min(1060px, calc(100% - 2.5rem)) !important; max-width: none !important;
  margin: 3.4rem auto 3rem !important; padding: 1.6rem 2.2rem 2.6rem !important;
  background: rgba(255,253,248,.98); border: 1px solid rgba(255,255,255,.75); border-radius: 28px;
  box-shadow: 0 26px 60px rgba(10,8,40,.30), inset 0 2px 0 rgba(255,255,255,.7);
}
/* The style block itself should not take up space in the layout */
[data-testid="stElementContainer"]:has(style), .element-container:has(style) { display: none !important; }

/* ---------- Section banner ---------- */
.uni-hero {
  position: relative; overflow: hidden; display: flex; align-items: center; gap: 1.1rem;
  padding: 1.15rem 1.4rem; margin: 0 0 1.4rem; border-radius: 22px; color: #fff;
  background: linear-gradient(120deg, var(--hero-a), var(--hero-b));
  box-shadow: 0 10px 24px rgba(20,16,60,.20);
}
.uni-hero::after {
  content: ""; position: absolute; right: -50px; top: -70px; width: 240px; height: 240px;
  border-radius: 50%; background: radial-gradient(circle, rgba(255,255,255,.28), transparent 68%); pointer-events: none;
}
.uni-hero .uni-hero-badge {
  flex: 0 0 auto; width: 58px; height: 58px; display: grid; place-items: center; font-size: 1.9rem;
  background: rgba(255,255,255,.2); border: 2px solid rgba(255,255,255,.55); border-radius: 18px;
}
.uni-hero .uni-hero-title {
  font-family: 'Baloo 2', cursive; font-weight: 800; font-size: clamp(1.55rem, 3vw, 2.1rem);
  line-height: 1.1; color: #fff !important;
}
.uni-hero .uni-hero-sub { color: rgba(255,255,255,.94) !important; font-size: 1rem; margin-top: .25rem; line-height: 1.4; }

/* ---------- Cards ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
  border: 1.5px solid var(--line) !important; border-radius: 18px !important; background: #fff;
  box-shadow: 0 4px 14px rgba(40,34,90,.05);
}
[data-testid="stExpander"] {
  border: 1.5px solid var(--line) !important; background: #fff !important; border-radius: 18px !important;
  box-shadow: 0 4px 14px rgba(40,34,90,.05); overflow: hidden;
}
[data-testid="stExpander"] summary { font-family: 'Baloo 2', cursive !important; font-size: 1.06rem !important; font-weight: 700 !important; }
[data-testid="stExpander"] summary:hover { background: var(--accent-soft); }
[data-testid="stMetric"] {
  background: #fff !important; border: 1.5px solid var(--line) !important; border-left: 6px solid var(--accent) !important;
  border-radius: 18px !important; padding: .9rem 1.1rem !important; box-shadow: 0 5px 16px rgba(40,34,90,.06) !important;
}
[data-testid="stMetricValue"] { font-family: 'Baloo 2', cursive !important; color: var(--accent-dark) !important; font-weight: 800 !important; }
.features-card {
  background: #fff; border: 1.5px solid var(--line); border-left: 6px solid var(--accent); border-radius: 18px;
  padding: 1rem 1.3rem; margin: .6rem 0 1rem; box-shadow: 0 5px 16px rgba(40,34,90,.05);
}
.features-card .features-title { font-family: 'Baloo 2', cursive; font-weight: 800; font-size: 1.15rem; color: var(--ink); margin-bottom: .35rem; }
.features-card ul { margin: 0; padding-left: 1.25rem; }
.features-card li { margin: .25rem 0; font-size: 1rem; }
.checklist-done-msg, .checklist-progress-msg { border-radius: 12px; padding: .45rem .8rem; font-weight: 700; font-size: .95rem; margin-top: .4rem; }
.checklist-done-msg { background: #e3f7ec; color: #1f6b47; }
.checklist-progress-msg { background: var(--accent-soft); color: var(--accent-dark); }
.stAlert { border-radius: 16px !important; border-width: 1.5px !important; }
[data-testid="stToast"] { border-radius: 16px !important; }
hr { border-color: var(--line) !important; }
[data-testid="stFileUploaderDropzone"] { border: 2px dashed var(--accent) !important; border-radius: 18px !important; background: var(--accent-soft) !important; }

/* ---------- The writing pad ---------- */
.stTextArea textarea {
  font-family: 'Patrick Hand', cursive !important; font-size: 1.38rem !important; line-height: 1.9 !important;
  color: #292744 !important; background-color: var(--paper) !important;
  background-image:
    linear-gradient(90deg, transparent 54px, rgba(255,135,111,.45) 54px, rgba(255,135,111,.45) 56px, transparent 56px),
    repeating-linear-gradient(transparent 0, transparent 35px, rgba(133,177,220,.27) 35px, rgba(133,177,220,.27) 36px) !important;
  background-attachment: local !important; border: 2px solid #e6dfca !important; border-radius: 18px !important;
  padding: 12px 18px 12px 70px !important;
  box-shadow: inset 0 2px 8px rgba(67,57,92,.06), 0 5px 14px rgba(67,57,92,.05) !important;
  caret-color: var(--accent) !important;
}
.stTextArea textarea:focus { border-color: var(--accent-light) !important; box-shadow: 0 0 0 4px rgba(107,99,217,.14), inset 0 2px 8px rgba(67,57,92,.05) !important; }
.stTextArea textarea::placeholder { color: #a09bb0 !important; opacity: 1 !important; }
.stTextInput input, .stNumberInput input, [data-testid="stDateInput"] input {
  font-family: 'Nunito', sans-serif !important; font-size: 1.02rem !important; background: #fffefb !important;
  color: var(--ink) !important; border: 2px solid #e5e0f2 !important; border-radius: 14px !important; min-height: 46px;
}
.stTextInput input:focus, .stNumberInput input:focus { border-color: var(--accent-light) !important; box-shadow: 0 0 0 3px rgba(107,99,217,.12) !important; }

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  font-family: 'Baloo 2', cursive !important; font-size: 1.06rem !important; font-weight: 800 !important;
  border: 0 !important; border-radius: 16px !important; min-height: 48px; padding: .5rem 1.25rem !important;
  background: linear-gradient(135deg, var(--accent-light) 0%, var(--accent) 100%) !important;
  box-shadow: 0 5px 0 var(--accent-dark), 0 9px 18px rgba(20,16,60,.16) !important;
  transition: transform .15s ease, box-shadow .15s ease, filter .15s ease !important;
}
.stButton > button, .stButton > button *, .stDownloadButton > button, .stDownloadButton > button *,
[data-testid="stFormSubmitButton"] > button, [data-testid="stFormSubmitButton"] > button * { color: #fff !important; }
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-2px) !important; filter: brightness(1.06);
  box-shadow: 0 7px 0 var(--accent-dark), 0 12px 20px rgba(20,16,60,.2) !important;
}
.stButton > button:active, .stDownloadButton > button:active { transform: translateY(3px) !important; box-shadow: 0 2px 0 var(--accent-dark) !important; }
.stButton > button:disabled { background: #d8d5e7 !important; box-shadow: 0 4px 0 #bcb8cf !important; }
.stButton > button:disabled, .stButton > button:disabled * { color: #7d7992 !important; }

/* ---------- Choice controls ---------- */
[data-testid="stRadio"] > label, [data-testid="stCheckbox"] label, [data-testid="stSelectbox"] label { font-weight: 700 !important; font-size: 1.02rem !important; }
[data-testid="stRadio"] [role="radiogroup"] { gap: .5rem !important; }
[data-testid="stRadio"] [role="radio"] { background: #fff; border: 1.5px solid #e5e0f2; border-radius: 14px; padding: .42rem .8rem; transition: border-color .15s, background .15s; }
[data-testid="stRadio"] [role="radio"]:hover { border-color: var(--accent-light); }
[data-testid="stRadio"] [role="radio"][aria-checked="true"] { border-color: var(--accent); background: var(--accent-soft); }
[data-testid="stRadio"] [role="radio"] p { font-size: 1rem !important; }
[data-testid="stCheckbox"] label { background: #faf9ff; border-radius: 12px; padding: .25rem .5rem; }
[data-testid="stSelectbox"] [data-baseweb="select"] > div, [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
  border: 2px solid #e5e0f2 !important; border-radius: 14px !important; background: #fffefb !important; min-height: 46px;
}
[data-testid="stToggle"] label { font-family: 'Baloo 2', cursive !important; font-size: 1.05rem !important; font-weight: 700 !important; }
.stProgress > div > div > div > div { background: linear-gradient(90deg, var(--accent-light), var(--accent), #ffd66b) !important; border-radius: 20px !important; }

/* ---------- Floating sidebar (hover or focus to open) ---------- */
[data-testid="stSidebar"] {
  position: fixed !important; top: 0 !important; left: 0 !important; height: 100vh !important;
  width: 300px !important; min-width: 300px !important; max-width: 300px !important; z-index: 999990 !important;
  background: #fcfbff !important; border-right: 1px solid #e3e0f1 !important; border-radius: 0 24px 24px 0 !important;
  box-shadow: inset 6px 0 0 var(--accent), 14px 0 40px rgba(20,16,60,.24) !important;
  transform: translateX(calc(-100% + 16px)) !important;
  transition: transform .28s cubic-bezier(.22,1,.36,1) !important;
}
[data-testid="stSidebar"]:hover, [data-testid="stSidebar"]:focus-within { transform: translateX(0) !important; }
[data-testid="stSidebar"]::after {
  content: "Menu"; position: absolute; top: 50%; right: -14px; transform: translateY(-50%);
  width: 30px; height: 92px; writing-mode: vertical-rl; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(180deg, var(--accent-light), var(--accent)); color: #fff;
  font-family: 'Baloo 2', cursive; font-weight: 700; font-size: .9rem; letter-spacing: .06em;
  border: 2px solid #fff; border-left: 0; border-radius: 0 14px 14px 0;
  box-shadow: 4px 4px 14px rgba(20,16,60,.26); cursor: pointer; transition: opacity .2s ease;
}
[data-testid="stSidebar"]:hover::after, [data-testid="stSidebar"]:focus-within::after { opacity: 0; pointer-events: none; }
[data-testid="stSidebarCollapseButton"], [data-testid="collapsedControl"], [data-testid="stSidebarHeader"] { display: none !important; }
[data-testid="stSidebarUserContent"] { padding: 1.2rem 1.15rem 1.6rem 1.4rem !important; }
[data-baseweb="popover"], [data-baseweb="menu"] { z-index: 999999 !important; }

.sb-brand { display: flex; align-items: center; gap: .8rem; padding: .1rem 0 1rem; border-bottom: 1px solid var(--line); margin-bottom: .3rem; }
.sb-brand img, .sb-brand svg { width: 54px; height: auto; flex: 0 0 auto; filter: drop-shadow(0 4px 6px rgba(55,48,100,.2)); }
.sb-brand .sb-brand-name { font-family: 'Baloo 2', cursive; font-weight: 800; font-size: 1.12rem; line-height: 1.1; color: var(--ink); }
.sb-brand .sb-brand-sub { font-size: .84rem; color: var(--muted); margin-top: .2rem; line-height: 1.3; }
.sb-label { font-family: 'Baloo 2', cursive; font-weight: 700; font-size: .95rem; color: var(--muted); margin: 1.05rem 0 .35rem; }
.sb-profile { display: flex; align-items: center; gap: .7rem; padding: .65rem .8rem; border-radius: 16px; background: var(--accent-soft); border: 1px solid var(--line); margin-bottom: .55rem; }
.sb-profile .sb-avatar {
  flex: 0 0 auto; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center;
  background: linear-gradient(135deg, var(--accent-light), var(--accent)); color: #fff;
  font-family: 'Baloo 2', cursive; font-weight: 800; font-size: 1.2rem;
}
.sb-profile .sb-pname { font-weight: 800; color: var(--ink); line-height: 1.15; overflow-wrap: anywhere; }
.sb-profile .sb-pband { font-size: .82rem; color: var(--muted); line-height: 1.25; }

/* Navigation list (radio restyled) */
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] { gap: .25rem !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] {
  width: 100%; margin: 0; padding: .6rem .8rem !important; background: transparent !important;
  border: 1px solid transparent !important; border-radius: 14px !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] > div:first-child:not(:has(p)) { display: none !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]:hover { background: var(--accent-soft) !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"] {
  background: var(--accent-soft) !important; border-color: var(--accent) !important; box-shadow: inset 4px 0 0 var(--accent);
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] p { font-family: 'Baloo 2', cursive; font-weight: 700; font-size: 1.04rem !important; margin: 0; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"] p { color: var(--accent-dark); }
[data-testid="stSidebar"] label p { font-size: .92rem; font-weight: 700; }
[data-testid="stSidebar"] .stTextInput input { min-height: 42px; font-size: .98rem !important; }
[data-testid="stSidebar"] hr { margin: 1rem 0; }
[data-testid="stSidebar"] .stButton > button { min-height: 42px; font-size: 1rem !important; box-shadow: 0 4px 0 var(--accent-dark), 0 7px 14px rgba(20,16,60,.12) !important; }

/* ---------- Inky ---------- */
.mascot-wrap { display: flex; justify-content: center; align-items: center; padding: .45rem 0; filter: drop-shadow(0 8px 9px rgba(55,48,100,.13)); }
.mascot-wrap svg, .mascot-wrap img { max-width: 100%; height: auto; }

/* ---------- Accessibility and small screens ---------- */
button:focus-visible, input:focus-visible, textarea:focus-visible, [role="radio"]:focus-visible { outline: 3px solid #ff9b83 !important; outline-offset: 3px !important; }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: .01ms !important; animation-iteration-count: 1 !important; transition-duration: .01ms !important; } }
@media (max-width: 700px) {
  .block-container, [data-testid="stMainBlockContainer"] { padding: 1.1rem 1rem 2rem !important; border-radius: 22px; width: calc(100% - 1.5rem) !important; }
  .stTextArea textarea { font-size: 1.2rem !important; padding-left: 56px !important; }
  .uni-hero { flex-wrap: wrap; }
}

/* ---------- This app's own components, in the section colours ---------- */
.hero-banner {
  position: relative; overflow: hidden; display: flex; align-items: center; gap: 1.1rem;
  padding: 1.15rem 1.4rem; margin: 0 0 1.4rem; border-radius: 22px; color: #fff;
  background: linear-gradient(120deg, var(--hero-a), var(--hero-b));
  box-shadow: 0 10px 24px rgba(20,16,60,.20);
}
.hero-banner::after {
  content: ""; position: absolute; right: -50px; top: -70px; width: 240px; height: 240px;
  border-radius: 50%; background: radial-gradient(circle, rgba(255,255,255,.28), transparent 68%); pointer-events: none;
}
.hero-banner h1 { margin: 0 !important; font-size: clamp(1.55rem, 3vw, 2.1rem) !important; color: #fff !important; line-height: 1.1; }
.hero-banner p { margin: .25rem 0 0 0 !important; font-size: 1rem; color: rgba(255,255,255,.94) !important; line-height: 1.4; }
.adventure-card {
  background: #fff; border: 1.5px solid var(--line); border-left: 6px solid var(--accent); border-radius: 18px;
  padding: 1rem 1.3rem; margin-bottom: .9rem; box-shadow: 0 5px 16px rgba(40,34,90,.06);
}
.step-pill {
  display: inline-block; background: var(--accent-soft); color: var(--accent-dark); font-weight: 800;
  padding: .22rem .75rem; border-radius: 999px; font-size: .85rem; margin-bottom: .35rem;
}
.xp-bar-wrap { background: var(--line); border-radius: 999px; height: 14px; overflow: hidden; margin: .4rem 0 .2rem 0; }
.xp-bar-fill { background: linear-gradient(90deg, var(--accent-light), var(--accent), #ffd66b); height: 100%; border-radius: 999px; transition: width .5s ease; }
.badge-chip {
  display: inline-block; background: var(--accent-soft); border: 1.5px solid var(--line); border-radius: 14px;
  padding: .35rem .7rem; margin: .2rem .25rem .2rem 0; font-weight: 800; font-size: .88rem; color: var(--ink) !important;
}
.wagoll-box { background: var(--accent-soft); border-left: 5px solid var(--accent); padding: .75rem 1rem; border-radius: 12px; margin: .5rem 0; }
.rule-carousel-card {
  background: #fff; border: 1.5px solid var(--line); border-radius: 16px; padding: .95rem 1rem; min-height: 155px;
  box-shadow: 0 4px 12px rgba(40,34,90,.07); margin: .35rem 0 .5rem 0;
}
.rule-carousel-kicker {
  display: inline-block; background: var(--accent); color: #fff; font-weight: 800; font-size: .76rem;
  padding: .16rem .55rem; border-radius: 999px; margin-bottom: .45rem;
}
.rule-carousel-body { font-size: .98rem; line-height: 1.45; color: var(--ink); font-weight: 600; }
/* Orange written directly into the page markup follows the section colour instead */
[style*="#FF6F00"], [style*="#ff6f00"], [style*="#B25200"] { color: var(--accent-dark) !important; }
/* Sidebar sections */
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 { font-size: 1.15rem !important; margin: .6rem 0 .3rem !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: var(--muted) !important; }
</style>
"""

UNIVERSE_CSS = {
    "Writing Dojo": """
:root { --accent:#6b63d9; --accent-light:#7a72e6; --accent-dark:#4a43b0; --accent-soft:#eeecff; --hero-a:#3d3499; --hero-b:#8a63d8; }
.stApp { background: linear-gradient(180deg, #1b1750 0%, #3a2f86 40%, #8a5fc7 72%, #f5a9b5 100%) !important; }
.stApp::before {
  background:
    radial-gradient(circle at 97% 13%, #fff6d4 0 34px, rgba(255,246,212,.28) 35px 62px, rgba(255,246,212,.08) 63px 110px, transparent 111px),
    radial-gradient(2.5px 2.5px at 18% 72%, #ffe58a 0 60%, transparent 100%),
    radial-gradient(2.5px 2.5px at 36% 82%, #ffe58a 0 60%, transparent 100%),
    radial-gradient(2.5px 2.5px at 61% 76%, #ffe58a 0 60%, transparent 100%),
    radial-gradient(2.5px 2.5px at 77% 86%, #ffe58a 0 60%, transparent 100%),
    radial-gradient(1.6px 1.6px at 32px 46px, #fff, transparent) 0 0 / 290px 210px,
    radial-gradient(1.2px 1.2px at 118px 88px, rgba(255,255,255,.9), transparent) 0 0 / 290px 210px,
    radial-gradient(1.4px 1.4px at 210px 30px, #fff, transparent) 0 0 / 290px 210px,
    radial-gradient(1px 1px at 70px 170px, rgba(255,255,255,.85), transparent) 0 0 / 290px 210px,
    radial-gradient(1.3px 1.3px at 150px 120px, #fff, transparent) 0 0 / 370px 260px,
    radial-gradient(1px 1px at 300px 200px, rgba(255,255,255,.8), transparent) 0 0 / 370px 260px;
  -webkit-mask-image: linear-gradient(180deg, #000 0%, #000 62%, transparent 100%);
  mask-image: linear-gradient(180deg, #000 0%, #000 62%, transparent 100%);
}
.stApp::after {
  height: 38vh;
  background:
    radial-gradient(70% 90% at 12% 100%, #2a2268 0 98%, transparent 100%),
    radial-gradient(80% 75% at 62% 100%, #342a7a 0 98%, transparent 100%),
    radial-gradient(60% 60% at 100% 100%, #1f1a56 0 98%, transparent 100%);
}
""",
    "Marking Arena": """
:root { --accent:#d0431c; --accent-light:#de5a32; --accent-dark:#a83214; --accent-soft:#fff0e6; --hero-a:#c4302b; --hero-b:#ff9a3c; }
.stApp { background: linear-gradient(180deg, #ff6b4a 0%, #ff9a3c 42%, #ffd27a 78%, #ffe9b5 100%) !important; }
.stApp::before {
  background:
    radial-gradient(circle at 50% 100%, #fff3b0 0 90px, rgba(255,243,176,.45) 91px 170px, transparent 171px),
    repeating-conic-gradient(from -90deg at 50% 100%, rgba(255,255,255,.20) 0deg 5deg, transparent 5deg 15deg);
  -webkit-mask-image: radial-gradient(circle at 50% 100%, #000 0, #000 35%, transparent 90%);
  mask-image: radial-gradient(circle at 50% 100%, #000 0, #000 35%, transparent 90%);
}
.stApp::after {
  height: 18vh;
  background:
    radial-gradient(circle at 15px 15px, #5a1a3d 0 11px, transparent 12px) 0 0 / 30px 30px repeat-x,
    linear-gradient(#5a1a3d, #5a1a3d) 0 15px / 100% 100% no-repeat,
    radial-gradient(circle at 30px 15px, #8f3350 0 11px, transparent 12px) 0 -12px / 30px 30px repeat-x,
    linear-gradient(#8f3350, #8f3350) 0 3px / 100% 100% no-repeat;
}
""",
    "Vocabulary Vault": """
:root { --accent:#0b7f72; --accent-light:#0f8f7e; --accent-dark:#086256; --accent-soft:#e2f7f3; --hero-a:#0a5d6b; --hero-b:#22b99c; }
.stApp { background: linear-gradient(165deg, #04252f 0%, #0a4f5a 48%, #0f7f6e 100%) !important; }
.stApp::before {
  background:
    radial-gradient(ellipse at 20% 15%, rgba(120,255,230,.22), transparent 45%),
    radial-gradient(ellipse at 85% 30%, rgba(160,200,255,.18), transparent 40%),
    radial-gradient(1.6px 1.6px at 40px 60px, rgba(255,255,255,.9), transparent) 0 0 / 260px 200px,
    radial-gradient(1.2px 1.2px at 170px 140px, rgba(190,255,245,.9), transparent) 0 0 / 260px 200px,
    linear-gradient(60deg, rgba(255,255,255,.03) 25%, transparent 25.5%) 0 0 / 110px 190px,
    linear-gradient(120deg, rgba(255,255,255,.025) 25%, transparent 25.5%) 0 0 / 110px 190px;
}
.stApp::after {
  height: 36vh;
  background:
    linear-gradient(to top left, #1fd1b8 50%, transparent 50%) 4vw 100% / 34px 230px no-repeat,
    linear-gradient(to top right, #12a897 50%, transparent 50%) calc(4vw + 34px) 100% / 34px 230px no-repeat,
    linear-gradient(to top left, #7be3c3 50%, transparent 50%) 18vw 100% / 28px 150px no-repeat,
    linear-gradient(to top right, #3fbf9c 50%, transparent 50%) calc(18vw + 28px) 100% / 28px 150px no-repeat,
    linear-gradient(to top left, #34d4e0 50%, transparent 50%) 36vw 100% / 44px 300px no-repeat,
    linear-gradient(to top right, #1a9db0 50%, transparent 50%) calc(36vw + 44px) 100% / 44px 300px no-repeat,
    linear-gradient(to top left, #5eead4 50%, transparent 50%) 58vw 100% / 30px 190px no-repeat,
    linear-gradient(to top right, #14b8a6 50%, transparent 50%) calc(58vw + 30px) 100% / 30px 190px no-repeat,
    linear-gradient(to top left, #67e8f9 50%, transparent 50%) 74vw 100% / 40px 270px no-repeat,
    linear-gradient(to top right, #22a6c4 50%, transparent 50%) calc(74vw + 40px) 100% / 40px 270px no-repeat,
    linear-gradient(to top left, #86efac 50%, transparent 50%) 90vw 100% / 28px 170px no-repeat,
    linear-gradient(to top right, #34c58a 50%, transparent 50%) calc(90vw + 28px) 100% / 28px 170px no-repeat;
}
""",
    "Grammar & Punctuation": """
:root { --accent:#be185d; --accent-light:#db2777; --accent-dark:#9d174d; --accent-soft:#fdecf4; --hero-a:#9d174d; --hero-b:#f472b6; }
.stApp { background: linear-gradient(180deg, #5b2a86 0%, #b04fa0 36%, #f48fb1 68%, #ffd7b5 100%) !important; }
.stApp::before {
  background:
    radial-gradient(circle at 50% 100%, rgba(255,236,179,.75) 0 90px, rgba(255,236,179,.28) 91px 240px, transparent 241px),
    radial-gradient(3px 3px at 30px 40px, rgba(255,255,255,.9), transparent) 0 0 / 210px 160px,
    radial-gradient(2.5px 2.5px at 120px 100px, rgba(255,214,235,.95), transparent) 0 0 / 210px 160px,
    radial-gradient(3.5px 3.5px at 170px 20px, rgba(255,255,255,.85), transparent) 0 0 / 210px 160px,
    radial-gradient(2.5px 2.5px at 60px 140px, rgba(255,200,225,.9), transparent) 0 0 / 210px 160px,
    radial-gradient(3px 3px at 90px 60px, rgba(255,255,255,.8), transparent) 0 0 / 290px 220px,
    radial-gradient(2.5px 2.5px at 230px 170px, rgba(255,214,235,.9), transparent) 0 0 / 290px 220px;
}
.stApp::after {
  height: 36vh;
  background:
    radial-gradient(circle 52px at 5vw 52%, #f9a8d4 0 98%, transparent 100%),
    radial-gradient(circle 66px at 10vw 40%, #f472b6 0 98%, transparent 100%),
    radial-gradient(circle 48px at 15vw 55%, #fbcfe8 0 98%, transparent 100%),
    linear-gradient(#4a1a3a, #4a1a3a) calc(10vw - 6px) 100% / 12px 46% no-repeat,
    radial-gradient(circle 46px at 35vw 62%, #fbcfe8 0 98%, transparent 100%),
    radial-gradient(circle 60px at 40vw 50%, #ec4899 0 98%, transparent 100%),
    radial-gradient(circle 44px at 45vw 64%, #f9a8d4 0 98%, transparent 100%),
    linear-gradient(#4a1a3a, #4a1a3a) calc(40vw - 6px) 100% / 12px 40% no-repeat,
    radial-gradient(circle 54px at 80vw 50%, #f9a8d4 0 98%, transparent 100%),
    radial-gradient(circle 68px at 86vw 38%, #f472b6 0 98%, transparent 100%),
    radial-gradient(circle 50px at 92vw 54%, #fbcfe8 0 98%, transparent 100%),
    linear-gradient(#4a1a3a, #4a1a3a) calc(86vw - 6px) 100% / 12px 48% no-repeat,
    radial-gradient(90% 38% at 25% 100%, #6b2a5a 0 98%, transparent 100%),
    radial-gradient(80% 32% at 80% 100%, #5a2150 0 98%, transparent 100%);
}
""",
    "Language Arts": """
:root { --accent:#15803d; --accent-light:#178f45; --accent-dark:#0f5f2d; --accent-soft:#e8f6ec; --hero-a:#0f5f2d; --hero-b:#3fae6a; }
.stApp { background: linear-gradient(180deg, #072