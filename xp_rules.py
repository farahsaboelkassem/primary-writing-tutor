"""Shared rules that keep XP fair: once-a-day awards and daily caps.

* once_today(key)   True the first time a key is used on a given day, False after that. The list of
                    used keys is saved with the child's work in progress (session_store.KEEP_EXACT),
                    so a page refresh or a new sign-in does not reset it.
* cap_left(section) how much XP a section can still pay today. It is counted from the activity log
                    in the child's account, so it cannot be reset by refreshing the page.
"""
from datetime import date

import streamlit as st

# Most XP per day for activities that can be repeated. (Lessons pay only the first time, spelling pays
# only for beating your best score, and the games have their own daily limit.)
DAILY_CAPS = {
    "Vocabulary Vault": 60,
    "Marking Arena": 120,
    "Reading": 80,
}


def once_today(key):
    """True the first time `key` is used today (and remembers it); False on every later use today."""
    today = date.today().isoformat()
    used = [k for k in st.session_state.get("xp_once", []) if str(k).startswith(today + "|")]  # drop old days
    token = f"{today}|{key}"
    if token in used:
        st.session_state["xp_once"] = used
        return False
    used.append(token)
    st.session_state["xp_once"] = used
    return True


def cap_left(section, cap=None):
    """XP this section can still pay today (never below 0)."""
    cap = DAILY_CAPS.get(section) if cap is None else cap
    if cap is None:
        return 10 ** 6
    try:
        from auth_progress import xp_logged_today
        return max(0, int(cap) - int(xp_logged_today(section)))
    except Exception as exc:
        print(f"[inky] could not check today's XP for {section}: {exc}")
        return int(cap)
