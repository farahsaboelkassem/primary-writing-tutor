"""Shared helpers for the Game Arena mini-games.

Keeps XP, progress, level selection and sentence checks in one place so every game behaves the same way.
"""
import random
import re
from datetime import date

import streamlit as st

from stages import LEVEL_LABELS, content_level

try:  # reuse the arena's daily cap so the new games can't bypass it
    import ink_quest
    DAILY_GAME_XP = int(getattr(ink_quest, "DAILY_GAME_XP", 100))
except Exception:
    DAILY_GAME_XP = 100

BAND_LABELS = list(LEVEL_LABELS.values())


# ---------------------------------------------------------------- level / band
def band_from_age_band(age_band):
    """Map the student's stage to 'lower' / 'middle' / 'upper' (see stages.py). Returns None if unknown."""
    return content_level(age_band) if age_band else None


def pick_band(container, label, key, default="lower", age_band=None):
    """Use the student's own level when the arena knows it; otherwise show the stage picker."""
    forced = band_from_age_band(age_band)
    if forced:
        return forced
    with container:
        choice = st.radio(label, BAND_LABELS, index=list(LEVEL_LABELS).index(default), key=key)
    return content_level(choice)


# ---------------------------------------------------------------- shuffling
def stable_order(key, n):
    """A shuffled index order that stays the same across reruns (so options don't jump around)."""
    store = st.session_state.setdefault("games_orders", {})
    if key not in store or len(store[key]) != n:
        order = list(range(n))
        random.shuffle(order)
        store[key] = order
    return store[key]


# ---------------------------------------------------------------- XP
def _xp_state():
    today = date.today().isoformat()
    s = st.session_state.get("games_xp_today")
    if not s or s.get("day") != today:
        s = {"day": today, "xp": 0}
        st.session_state["games_xp_today"] = s
    return s


def xp_earned_today():
    return _xp_state()["xp"]


def attempt(game_id, code, stage):
    """Count an attempt at a stage and return the running total."""
    counts = st.session_state.setdefault("games_attempts", {})
    key = f"{game_id}:{code}:{stage}"
    counts[key] = counts.get(key, 0) + 1
    return counts[key]


def scaled_xp(base, attempts):
    """Full XP first try, 70% on the second, 50% after that (never below 5)."""
    factor = 1.0 if attempts <= 1 else (0.7 if attempts == 2 else 0.5)
    return max(5, round(base * factor))


def _fallback_award(points):
    """Used only if a game is run without the app's award function."""
    st.session_state["xp"] = int(st.session_state.get("xp", 0)) + points
    try:
        from auth_progress import add_xp
        add_xp(points)
    except Exception:
        pass
    return points


def _pay(award_xp, points):
    """Pay XP through the app. Returns the XP really granted (the app may grant less than asked, for example at the daily limit)."""
    if callable(award_xp):
        result = award_xp(points)
        return points if result is None else max(0, int(result))
    return _fallback_award(points)


def claim_many(game_id, codes, stage, points_each, award_xp=None, reason=None):
    """Award XP for several items at once (e.g. every word a student got right in a round), as ONE payment.

    Each item still pays out only once per session. Respects the daily game cap. Returns the XP actually granted.
    """
    claimed = st.session_state.setdefault("games_claimed", set())
    fresh = []
    for code in dict.fromkeys(codes):  # de-duplicate, keep order
        key = f"{game_id}:{code}:{stage}"
        if key not in claimed:
            claimed.add(key)
            fresh.append(code)
    if not fresh:
        return 0

    wanted = int(points_each) * len(fresh)
    granted = min(wanted, max(0, DAILY_GAME_XP - _xp_state()["xp"]))
    actual = _pay(award_xp, granted) if granted > 0 else 0
    if actual <= 0:
        flash("🌙 You've reached today's game XP limit. Lessons still earn XP!")
        return 0
    _xp_state()["xp"] += actual
    flash(f"⭐ +{actual} XP")
    return actual


def claim_xp(game_id, code, stage, points, award_xp=None, reason=None):
    """Award XP once per (game, item, stage). Respects the daily game cap. Returns XP actually granted."""
    return claim_many(game_id, [code], stage, points, award_xp, reason)


# ---------------------------------------------------------------- celebrations
def flash(msg):
    st.session_state["games_flash"] = msg


def show_flash():
    msg = st.session_state.pop("games_flash", None)
    if msg:
        st.toast(msg)


def queue_balloons():
    """Balloons fired right before st.rerun() are lost, so queue them for the next run."""
    st.session_state["games_balloons"] = True


def celebrate():
    """Call at the top of every game's render function."""
    if st.session_state.pop("games_balloons", False):
        st.balloons()
    show_flash()


# ---------------------------------------------------------------- progress
def is_done(game_id, code):
    return f"{game_id}:{code}" in st.session_state.get("games_done", set())


def mark_done(game_id, code):
    st.session_state.setdefault("games_done", set()).add(f"{game_id}:{code}")


def start_index(game_id, items):
    """Open on the first item the student hasn't finished yet."""
    for i, it in enumerate(items):
        if not is_done(game_id, it.get("item_code")):
            return i
    return 0


def step_index(game_id, items, current, step, skip_done=True):
    n = len(items)
    if n == 0:
        return 0
    for k in range(1, n + 1):
        j = (current + step * k) % n
        if not skip_done or not is_done(game_id, items[j].get("item_code")):
            return j
    return (current + step) % n


def progress(game_id, items):
    total = len(items)
    done = sum(1 for it in items if is_done(game_id, it.get("item_code")))
    st.progress(done / total if total else 0.0, text=f"✅ {done} of {total} completed")
    if total and done == total:
        st.success("🎉 You've finished every challenge at this level! Replay any for practice, or try the other level.")
    return done, total


# ---------------------------------------------------------------- Supabase + embedded-page helpers
def supabase_client():
    """The app's Supabase client (shared by the arena), or one built from st.secrets['supabase']."""
    client = st.session_state.get("supabase")
    if client is None:
        try:
            if "supabase" in st.secrets:
                from supabase import create_client
                sb = st.secrets["supabase"]
                client = create_client(sb["url"], sb["key"])
        except Exception:
            client = None
    return client


def fetch_rows(table, limit=5000):
    """All rows of a Supabase table, cached for 10 minutes. Raises if Supabase can't be reached (failures aren't cached)."""
    @st.cache_data(ttl=600, show_spinner=False)
    def _cached(table_name, row_limit):
        client = supabase_client()
        if client is None:
            raise RuntimeError("Supabase is not configured.")
        return client.table(table_name).select("*").limit(row_limit).execute().data or []

    return _cached(table, limit)


def embed_html(markup, height):
    """Show a small HTML page inside the app. Newer Streamlit versions replace components.html with st.iframe."""
    if hasattr(st, "iframe"):
        st.iframe(markup, height=height)
    else:
        import streamlit.components.v1 as components
        components.html(markup, height=height, scrolling=True)


def html_component(name, page_html):
    """Serve an embedded HTML page as a two-way Streamlit component (it can send results back to Python).

    Returns the component function: result = comp(data=..., height=..., key=..., default=None)
    """
    import tempfile
    from pathlib import Path
    import streamlit.components.v1 as components

    @st.cache_resource
    def _declare(comp_name, page):
        data = page.encode("utf-8")
        for base in (Path(__file__).parent, Path(tempfile.gettempdir())):
            try:
                folder = base / f"_{comp_name}_component"
                folder.mkdir(exist_ok=True)
                target = folder / "index.html"
                if not target.exists() or target.read_bytes() != data:
                    target.write_bytes(data)
                return components.declare_component(comp_name, path=str(folder))
            except OSError:
                continue
        raise OSError(f"Could not prepare the {comp_name} component folder.")

    return _declare(name, page_html)


# ---------------------------------------------------------------- free-text checks (zero AI)
def check_sentence(text, min_words=5, must_include=None):
    """Quick, friendly sanity check for a student-written sentence. Returns (ok, message)."""
    text = (text or "").strip()
    words = re.findall(r"[^\W\d_']+(?:'[^\W\d_']+)*", text)
    if not text:
        return False, "Type your sentence first!"
    if must_include and must_include.lower() not in [w.lower() for w in words]:
        return False, f"Make sure you use the word **{must_include}**."
    if len(words) < min_words:
        return False, f"Stretch it a little more. Aim for at least {min_words} words!"
    if len({w.lower() for w in words}) < max(3, min_words - 2):
        return False, "Try using more different words in your sentence."
    if not text[0].isupper():
        return False, "Start your sentence with a capital letter."
    if text[-1] not in ".!?":
        return False, "End your sentence with a full stop, ! or ?"
    return True, ""
