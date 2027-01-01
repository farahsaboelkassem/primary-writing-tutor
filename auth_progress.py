import json
import math
import os
import re
import time
from datetime import datetime, timedelta, timezone
import streamlit as st
from supabase import create_client, Client

import account_email
import emailer
import pin_security

def _get_secret_value(*names: str) -> str:
    """Find a secret by any of the given names, at the top level or inside a [supabase] section."""
    try:
        secrets = st.secrets
        for name in names:
            if name in secrets:
                return str(secrets[name]).strip()
        for section in ("supabase", "SUPABASE", "connections"):
            if section in secrets:
                sub = secrets[section]
                for name in names:
                    try:
                        if name in sub:
                            return str(sub[name]).strip()
                    except TypeError:
                        break
    except Exception:
        pass
    raise KeyError(
        f"Missing secret. Expected one of: {', '.join(names)}. "
        "Locally, put them in .streamlit/secrets.toml inside the folder you run 'streamlit run' from."
    )


TITLE_TIERS = [
    (0, "Novice Scribbler"),
    (100, "Word Explorer"),
    (250, "Paragraph Builder"),
    (450, "Story & Fact Crafter"),
    (700, "Master Pen-Wielder"),
]

BADGE_RULES = [
    ("first_step", "First Ink Drop", "Completed your first logged activity"),
    ("marker_pro", "Arena Contender", "Had at least 3 pieces of writing marked"),
    ("vocab_collector", "Vault Keeper", "Saved or practiced at least 10 vocabulary words/phrases"),
    ("quiz_ace", "Quiz Challenger", "Completed at least 3 quizzes or grammar/language drills"),
    ("rising_star", "Rising Quill", "Reached 250+ XP points"),
    ("rising_author", "Rising Author", "Reached 100 XP"),
    ("master_storyteller", "Master Storyteller", "Reached 500 XP"),
]

# Badges that depend only on total XP. add_xp checks these every time XP is added.
XP_BADGE_THRESHOLDS = {"rising_author": 100, "rising_star": 250, "master_storyteller": 500}

BADGE_ICONS = {
    "first_step": "🌱", "marker_pro": "🏟️", "vocab_collector": "💎", "quiz_ace": "🧠",
    "rising_star": "✨", "rising_author": "⭐", "master_storyteller": "🏆",
}

# Badges that are earned by doing one thing (given by grant_badge). The label is what the app passes in.
EVENT_BADGE_INFO = {
    "🏅 First Arena Score": "Had a piece of writing marked in the Marking Arena",
    "🌟 High Flyer (20+/25)": "Scored 20 or more out of 25",
    "🧱 Block Builder": "Got Otis's feedback on a part of your writing",
    "📈 Rewriter": "Beat your best score on a piece you had written before",
    "🧩 Gap Filler": "Finished a Fill the Gaps text",
    "🎲 Story Dice Star": "Used your Story Dice words in a marked story",
    "📚 Word Wizard": "Scored 5 or more out of 6 on a Vocabulary Vault quiz",
    "🎭 Language Legend": "Practised 5 Language Arts lessons",
    "✏️ Grammar Guardian": "Practised 8 Grammar & Punctuation lessons",
}


@st.cache_resource
def get_supabase_client() -> Client:
    url = _get_secret_value("SUPABASE_URL", "supabase_url", "url")
    try:
        # Server-side only. Lets the database stay locked to the public (anon) key.
        key = _get_secret_value("SUPABASE_SERVICE_KEY", "supabase_service_key", "SUPABASE_SERVICE_ROLE_KEY")
    except KeyError:
        key = _get_secret_value("SUPABASE_KEY", "supabase_key", "SUPABASE_ANON_KEY", "key")
    return create_client(url, key)


def normalize_student_id(raw_name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_]", "_", raw_name.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned


def compute_title(xp_points: int) -> str:
    current = TITLE_TIERS[0][1]
    for threshold, title in TITLE_TIERS:
        if xp_points >= threshold:
            current = title
    return current


def distinct_words(rows) -> list[dict]:
    """One entry per word or phrase, even when it is saved in several of the student's lists.

    The first row (the most recent when the rows are newest first) is kept for display, with
    "lists" naming every list that holds it and the highest practice count.
    """
    merged = {}
    for row in rows or []:
        word = str(row.get("word_or_phrase") or "").strip()
        if not word:
            continue
        key = word.lower()
        list_name = str(row.get("list_name") or "").strip()
        cur = merged.get(key)
        if cur is None:
            merged[key] = {**row, "lists": [list_name] if list_name else []}
            continue
        if list_name and list_name not in cur["lists"]:
            cur["lists"].append(list_name)
        if int(row.get("times_practiced") or 0) > int(cur.get("times_practiced") or 0):
            cur["times_practiced"] = row.get("times_practiced")
    return list(merged.values())


def _parse_badges(raw_badges) -> list[dict]:
    if isinstance(raw_badges, list):
        return raw_badges
    if isinstance(raw_badges, str) and raw_badges.strip():
        try:
            parsed = json.loads(raw_badges)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            pass
    return []


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(raw_email: str) -> str:
    return (raw_email or "").strip().lower()


# ------------------------------------------------------------------
# PIN safety: hashed PINs, a lock after too many wrong tries, and no PIN data kept in the session
# ------------------------------------------------------------------
MAX_PIN_TRIES = 5            # wrong PINs in a row before the account is locked for a while
LOCK_MINUTES = 15
SESSION_FAIL_LIMIT = 10      # wrong sign-ins from one browser visit before it has to wait
SESSION_FAIL_WINDOW = 600    # seconds
SECRET_FIELDS = ("pin_code", "pin_hash", "failed_attempts", "locked_until")
BAD_LOGIN = "That email and PIN do not match. Please check them and try again, or create a new account."


def _pepper() -> str:
    """The optional PIN_PEPPER secret (see pin_security.py). Empty if it is not set."""
    try:
        return _get_secret_value("PIN_PEPPER")
    except KeyError:
        return os.environ.get("PIN_PEPPER", "").strip()


def public_profile(row) -> dict:
    """A profile without anything secret in it. This is the only form that is kept in the session."""
    return {k: v for k, v in dict(row or {}).items() if k not in SECRET_FIELDS}


def _lock_minutes_left(profile) -> int:
    raw = profile.get("locked_until")
    if not raw:
        return 0
    try:
        until = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if until.tzinfo is None:
            until = until.replace(tzinfo=timezone.utc)
    except Exception:
        return 0
    left = (until - datetime.now(timezone.utc)).total_seconds()
    return max(0, math.ceil(left / 60))


def _lock_message(minutes: int) -> str:
    return (f"Too many wrong PINs. Please wait {minutes} minute{'s' if minutes != 1 else ''} and try again, "
            "or ask a parent or teacher to help.")


def _session_fails() -> list:
    now = time.time()
    fails = [t for t in st.session_state.get("_signin_fails", []) if now - t < SESSION_FAIL_WINDOW]
    st.session_state["_signin_fails"] = fails
    return fails


def _session_wait_minutes() -> int:
    """Minutes this browser visit must wait (0 if it can try now). Slows down someone trying many accounts."""
    fails = _session_fails()
    if len(fails) < SESSION_FAIL_LIMIT:
        return 0
    return max(1, math.ceil((fails[0] + SESSION_FAIL_WINDOW - time.time()) / 60))


def _record_failure(supabase, profile) -> str | None:
    """Count a wrong PIN against the account. Returns a message if that locked it, else None."""
    st.session_state["_signin_fails"] = _session_fails() + [time.time()]
    tries = int(profile.get("failed_attempts") or 0) + 1
    changes = {"failed_attempts": tries}
    locked = tries >= MAX_PIN_TRIES
    if locked:
        changes = {"failed_attempts": 0, "locked_until": (datetime.now(timezone.utc) + timedelta(minutes=LOCK_MINUTES)).isoformat()}
    try:
        supabase.table("student_profiles").update(changes).eq("student_id", profile["student_id"]).execute()
    except Exception as exc:   # the lock columns are added by pin_setup.sql; until then only the visit limit applies
        print(f"[otis] could not record a failed sign-in (has pin_setup.sql been run?): {str(exc)[:160]}")
        return None
    return _lock_message(LOCK_MINUTES) if locked else None


def sign_up_student(display_name: str, email: str, pin_code: str, code_checked: bool = False) -> tuple[bool, str]:
    """Make an account. When the app can send email, a code is emailed first and (True, "") means "now ask for it"."""
    clean_name = (display_name or "").strip()
    clean_email = normalize_email(email)
    clean_pin = (pin_code or "").strip()

    if len(clean_name) < 2:
        return False, "Please enter your name (at least 2 letters)."
    if len(clean_email) > 254 or not EMAIL_PATTERN.match(clean_email):
        return False, "Please enter a real email address, like name@example.com."
    if not clean_pin.isdigit() or not (4 <= len(clean_pin) <= 8):
        return False, "Please choose a PIN with 4 to 8 numbers (for example, 1234)."

    supabase = get_supabase_client()
    existing = (
        supabase.table("student_profiles")
        .select("student_id")
        .eq("email", clean_email)
        .execute()
    )
    if existing.data:
        return False, "That email already has an account. Please use Sign in instead."
    if not code_checked:
        if emailer.smtp_ready():
            return account_email.start_signup({"name": clean_name, "email": clean_email, "pin": clean_pin})
        print("[otis] sign-up without checking the email address: the SMTP_ settings are missing")

    payload = {
        # The email is unique, so it doubles as the account ID. Two students with the same name never clash.
        "student_id": clean_email,
        "display_name": clean_name,
        "email": clean_email,
        "pin_hash": pin_security.hash_pin(clean_pin, _pepper()),
        "pin_code": "",   # the PIN itself is never stored
        "current_title": "Novice Scribbler",
        "xp_points": 0,
        "badges": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_active": datetime.now(timezone.utc).isoformat(),
    }
    try:
        res = supabase.table("student_profiles").insert(payload).execute()
    except Exception as exc:
        # The database may not have the pin_hash column yet (run pin_setup.sql). Sign-up must keep working,
        # so fall back to the old way for now. Those accounts are hashed the first time they sign in.
        print(f"[otis] sign-up without pin_hash (has pin_setup.sql been run?): {str(exc)[:160]}")
        payload.pop("pin_hash", None)
        payload["pin_code"] = clean_pin
        res = supabase.table("student_profiles").insert(payload).execute()
    if res.data:
        st.session_state["student_profile"] = public_profile(res.data[0])
        return True, f"Welcome, {clean_name}! Your account is ready."
    return False, "Could not create the account. Please check your Supabase connection."


def set_new_pin(student_id: str, pin_code: str) -> tuple[bool, str]:
    """Used by the 'forgot my PIN' link. Also unlocks the account and signs out every device."""
    clean_pin = (pin_code or "").strip()
    if not clean_pin.isdigit() or not (4 <= len(clean_pin) <= 8):
        return False, "Please choose a PIN with 4 to 8 numbers."
    supabase = get_supabase_client()
    table = supabase.table("student_profiles")
    table.update({"pin_hash": pin_security.hash_pin(clean_pin, _pepper()), "pin_code": ""}).eq("student_id", student_id).execute()
    for job, query in (
        ("unlock", supabase.table("student_profiles").update({"failed_attempts": 0, "locked_until": None})),
        ("sign out other devices", supabase.table("student_sessions").delete()),
    ):
        try:
            query.eq("student_id", student_id).execute()
        except Exception as exc:
            print(f"[otis] PIN reset: could not {job}: {type(exc).__name__}")
    return True, "Your new PIN is ready. You can sign in with it now."


def sign_in_student(email_or_name: str, pin_code: str) -> tuple[bool, str]:
    identifier = (email_or_name or "").strip()
    clean_pin = (pin_code or "").strip()

    if not identifier or not clean_pin:
        return False, "Please enter both your email and your PIN."
    wait = _session_wait_minutes()
    if wait:
        return False, f"Too many tries. Please wait {wait} minute{'s' if wait != 1 else ''} and try again."

    supabase = get_supabase_client()
    table = supabase.table("student_profiles").select("*")
    if "@" in identifier:
        res = table.eq("email", normalize_email(identifier)).execute()
    else:
        # Accounts made before emails were added were found by student name; keep them working.
        res = table.eq("student_id", normalize_student_id(identifier)).execute()
    if not res.data:
        st.session_state["_signin_fails"] = _session_fails() + [time.time()]
        return False, BAD_LOGIN   # the same message whether the account exists or not

    profile = res.data[0]
    minutes = _lock_minutes_left(profile)
    if minutes:
        return False, _lock_message(minutes)

    stored_hash = str(profile.get("pin_hash") or "")
    if stored_hash:
        ok = pin_security.verify_pin(clean_pin, stored_hash, _pepper())
    else:   # an account from before PINs were hashed
        ok = pin_security.matches_plain(clean_pin, profile.get("pin_code"))
    if not ok:
        return False, _record_failure(supabase, profile) or BAD_LOGIN

    now = datetime.now(timezone.utc).isoformat()
    supabase.table("student_profiles").update({"last_active": now}).eq("student_id", profile["student_id"]).execute()
    if not stored_hash:   # upgrade quietly: hash the PIN now that we know it. Nothing else about the account changes.
        try:
            supabase.table("student_profiles").update(
                {"pin_hash": pin_security.hash_pin(clean_pin, _pepper())}
            ).eq("student_id", profile["student_id"]).execute()
        except Exception as exc:
            print(f"[otis] could not hash a PIN yet (has pin_setup.sql been run?): {str(exc)[:160]}")
    if profile.get("failed_attempts") or profile.get("locked_until"):
        try:
            supabase.table("student_profiles").update(
                {"failed_attempts": 0, "locked_until": None}
            ).eq("student_id", profile["student_id"]).execute()
        except Exception as exc:
            print(f"[otis] could not clear failed sign-ins: {str(exc)[:160]}")

    profile["last_active"] = now
    st.session_state["_signin_fails"] = []
    st.session_state["student_profile"] = public_profile(profile)
    return True, f"Welcome back, {profile['display_name']}!"


def sign_out_student() -> None:
    # Clear everything so the next student on this device starts fresh
    # (name, XP, badges, word list and history must never carry over).
    st.session_state.clear()


def refresh_student_profile() -> dict | None:
    profile = st.session_state.get("student_profile")
    if not profile:
        return None
    supabase = get_supabase_client()
    res = (
        supabase.table("student_profiles")
        .select("*")
        .eq("student_id", profile["student_id"])
        .execute()
    )
    if res.data:
        st.session_state["student_profile"] = public_profile(res.data[0])
        return st.session_state["student_profile"]
    return profile


def _recalculate_title_and_badges(student_id: str) -> None:
    supabase = get_supabase_client()

    prof_res = (
        supabase.table("student_profiles")
        .select("xp_points, badges")
        .eq("student_id", student_id)
        .execute()
    )
    if not prof_res.data:
        return

    xp = int(prof_res.data[0].get("xp_points") or 0)
    existing_badges = _parse_badges(prof_res.data[0].get("badges"))
    earned_ids = {b.get("id") for b in existing_badges if isinstance(b, dict)}

    logs = (
        supabase.table("student_activity_log")
        .select("activity_type")
        .eq("student_id", student_id)
        .execute()
        .data
        or []
    )
    vocab = (
        supabase.table("student_vocabulary")
        .select("word_or_phrase")
        .eq("student_id", student_id)
        .execute()
        .data
        or []
    )

    total_logs = len(logs)
    marked_count = sum(1 for row in logs if row.get("activity_type") == "marked_item")
    quiz_count = sum(1 for row in logs if row.get("activity_type") == "quiz")
    vocab_count = len(distinct_words(vocab))   # a word in two lists counts once

    conditions = {
        "first_step": total_logs >= 1,
        "marker_pro": marked_count >= 3,
        "vocab_collector": vocab_count >= 10,
        "quiz_ace": quiz_count >= 3,
    }
    for _badge_id, _threshold in XP_BADGE_THRESHOLDS.items():
        conditions[_badge_id] = xp >= _threshold

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for badge_id, badge_name, badge_desc in BADGE_RULES:
        if conditions.get(badge_id) and badge_id not in earned_ids:
            existing_badges.append(
                {
                    "id": badge_id,
                    "name": badge_name,
                    "description": badge_desc,
                    "earned_on": now_str,
                }
            )
            earned_ids.add(badge_id)

    new_title = compute_title(xp)
    supabase.table("student_profiles").update(
        {
            "current_title": new_title,
            "badges": existing_badges,
            "last_active": datetime.now(timezone.utc).isoformat(),
        }
    ).eq("student_id", student_id).execute()

    refresh_student_profile()


def badge_label(badge) -> str:
    """The text for a badge chip: its icon (if it has one) and its name."""
    if isinstance(badge, dict):
        icon = badge.get("icon") or BADGE_ICONS.get(badge.get("id"), "")
        return f"{icon} {badge.get('name', 'Badge')}".strip()
    return str(badge)


def _new_xp_badges(xp: int, earned_ids: set) -> list[dict]:
    """XP-threshold badges the student has now reached but does not have yet."""
    names = {bid: (name, desc) for bid, name, desc in BADGE_RULES}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = []
    for badge_id, threshold in XP_BADGE_THRESHOLDS.items():
        if xp >= threshold and badge_id not in earned_ids:
            name, desc = names[badge_id]
            out.append({"id": badge_id, "name": name, "description": desc, "earned_on": today})
    return out


def _atomic_add_xp(supabase, student_id: str, points: int):
    """Add XP in one step in the database (see xp_setup.sql). Returns the new total, or None if that is not set up."""
    if st.session_state.get("_xp_rpc_off"):
        return None
    try:
        res = supabase.rpc("add_student_xp", {"p_student_id": student_id, "p_points": int(points)}).execute()
        data = res.data
        if isinstance(data, list):
            data = data[0] if data else None
        if isinstance(data, dict):
            data = next(iter(data.values()), None)
        return int(data) if data is not None else None
    except Exception as exc:
        st.session_state["_xp_rpc_off"] = True   # not set up: use the older method for the rest of the visit
        print(f"[otis] add_student_xp is not available, using read-then-write: {str(exc)[:160]}")
        return None


def add_xp(points: int) -> bool:
    """Add XP to the signed-in student's account and keep the session copy in step.
    The account's xp_points is the one true XP total: the sidebar, Home and Progress & Badges all read it.
    Also keeps the title right and grants any XP-threshold badge (Rising Author and so on)."""
    profile = st.session_state.get("student_profile")
    points = int(points or 0)
    if not profile or points <= 0:
        return False
    student_id = profile["student_id"]
    supabase = get_supabase_client()
    now_iso = datetime.now(timezone.utc).isoformat()

    new_xp = _atomic_add_xp(supabase, student_id, points)
    if new_xp is None:
        res = supabase.table("student_profiles").select("xp_points").eq("student_id", student_id).execute()
        if not res.data:
            return False
        new_xp = int(res.data[0].get("xp_points") or 0) + points
        supabase.table("student_profiles").update(
            {"xp_points": new_xp, "last_active": now_iso}
        ).eq("student_id", student_id).execute()

    title = compute_title(new_xp)
    changes = {}
    if title != profile.get("current_title"):
        changes["current_title"] = title
    have = {b.get("id") for b in _parse_badges(profile.get("badges")) if isinstance(b, dict)}
    if any(new_xp >= t and bid not in have for bid, t in XP_BADGE_THRESHOLDS.items()):
        fresh = supabase.table("student_profiles").select("badges").eq("student_id", student_id).execute()
        current = _parse_badges(fresh.data[0].get("badges")) if fresh.data else []
        got = {b.get("id") for b in current if isinstance(b, dict)}
        current += _new_xp_badges(new_xp, got)
        changes["badges"] = current
    if changes:
        supabase.table("student_profiles").update(changes).eq("student_id", student_id).execute()

    profile["xp_points"] = new_xp
    profile.update(changes)
    st.session_state["student_profile"] = profile
    return True


def grant_badge(label: str) -> bool:
    """Give the student a one-off badge such as '🧱 Block Builder'. Saved to their account; a badge is only ever given once.
    Returns True if it was newly given."""
    profile = st.session_state.get("student_profile")
    label = str(label or "").strip()
    if not profile or not label:
        return False
    parts = label.split(" ", 1)
    icon, name = (parts[0], parts[1].strip()) if len(parts) == 2 and not parts[0][:1].isalnum() else ("", label)
    badge_id = "ev_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    supabase = get_supabase_client()
    res = supabase.table("student_profiles").select("badges").eq("student_id", profile["student_id"]).execute()
    if not res.data:
        return False
    current = _parse_badges(res.data[0].get("badges"))
    if any(isinstance(b, dict) and b.get("id") == badge_id for b in current):
        profile["badges"] = current
        return False
    current.append({
        "id": badge_id, "name": name, "icon": icon,
        "description": EVENT_BADGE_INFO.get(label, "Earned in The Writing Adventure"),
        "earned_on": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    })
    supabase.table("student_profiles").update({"badges": current}).eq("student_id", profile["student_id"]).execute()
    profile["badges"] = current
    st.session_state["student_profile"] = profile
    return True


def _today_start() -> str:
    return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()


def xp_logged_today(section_name: str) -> int:
    """XP already paid today for one section, counted from the activity log in the student's account."""
    profile = st.session_state.get("student_profile")
    if not profile:
        return 0
    rows = (
        get_supabase_client().table("student_activity_log").select("xp_earned")
        .eq("student_id", profile["student_id"]).eq("section_name", section_name)
        .gte("created_at", _today_start()).execute().data or []
    )
    return sum(int(r.get("xp_earned") or 0) for r in rows)


def logged_before(section_name: str, item_title: str, activity_type: str | None = None) -> bool:
    """Has this student already finished this item (same section and title)? Used to pay XP only the first time.
    If the database can't be reached this says False, so a child is never blocked from XP by a hiccup."""
    profile = st.session_state.get("student_profile")
    if not profile:
        return False
    try:
        q = (
            get_supabase_client().table("student_activity_log").select("item_title")
            .eq("student_id", profile["student_id"]).eq("section_name", section_name).eq("item_title", item_title)
        )
        if activity_type:
            q = q.eq("activity_type", activity_type)
        return bool(q.limit(1).execute().data)
    except Exception as exc:
        print(f"[otis] could not check earlier activity: {exc}")
        return False


def logged_scores(section_name: str) -> dict:
    """{lesson title: (score, total, tries)} from the activity log: the best saved score for each lesson in a section."""
    profile = st.session_state.get("student_profile")
    if not profile:
        return {}
    rows = (
        get_supabase_client().table("student_activity_log").select("item_title,score_or_grade")
        .eq("student_id", profile["student_id"]).eq("section_name", section_name)
        .eq("activity_type", "quiz").limit(1000).execute().data or []
    )
    best = {}
    for r in rows:
        m = re.fullmatch(r"(\d+)/(\d+)", str(r.get("score_or_grade") or ""))
        if not m or not int(m[2]):
            continue
        score, total = int(m[1]), int(m[2])
        old = best.get(r.get("item_title"), (0, 1, 0))
        keep = (score, total) if score / total >= old[0] / old[1] else old[:2]
        best[r.get("item_title")] = (*keep, old[2] + 1)
    return best


def distinct_logged_titles(section_name: str, activity_type: str = "quiz") -> int:
    """How many different items the student has finished in a section (used for 'practised 5 lessons' badges)."""
    profile = st.session_state.get("student_profile")
    if not profile:
        return 0
    rows = (
        get_supabase_client().table("student_activity_log").select("item_title")
        .eq("student_id", profile["student_id"]).eq("section_name", section_name)
        .eq("activity_type", activity_type).execute().data or []
    )
    return len({r.get("item_title") for r in rows if r.get("item_title")})


def log_student_activity(
    activity_type: str,
    section_name: str,
    item_title: str,
    score_or_grade: str = "",
    genre_or_skill: str = "",
    xp_earned: int = 15,
    details: dict | None = None,
    update_profile_xp: bool = True,
) -> bool:
    """
    Call this whenever a student completes:
    - a marked piece of writing ('marked_item', e.g. score_or_grade='17/20')
    - a quiz or grammar/language drill ('quiz', e.g. score_or_grade='4/5')
    - a guided lesson ('lesson', e.g. score_or_grade='Completed')
    - independent reading practice ('reading_practice', e.g. score_or_grade='Completed')

    xp_earned is always written to the activity log. It is also added to the student's XP total
    unless update_profile_xp is False (the app passes False because award_xp has already saved it).
    """
    profile = st.session_state.get("student_profile")
    if not profile:
        return False

    student_id = profile["student_id"]
    supabase = get_supabase_client()

    log_payload = {
        "student_id": student_id,
        "activity_type": activity_type,
        "section_name": section_name,
        "item_title": item_title,
        "genre_or_skill": genre_or_skill,
        "score_or_grade": score_or_grade,
        "xp_earned": int(xp_earned),
        "details": details or {},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    res = supabase.table("student_activity_log").insert(log_payload).execute()
    if not res.data:
        return False

    if update_profile_xp:
        add_xp(int(xp_earned))

    _recalculate_title_and_badges(student_id)
    return True


def upsert_student_vocabulary(
    word_or_phrase: str,
    genre_or_category: str = "General",
    meaning_or_note: str = "",
    mastery_status: str = "Reviewed",
    xp_earned: int = 5,
) -> bool:
    profile = st.session_state.get("student_profile")
    if not profile:
        return False

    clean_term = word_or_phrase.strip()
    if not clean_term:
        return False

    student_id = profile["student_id"]
    supabase = get_supabase_client()

    existing = (
        supabase.table("student_vocabulary")
        .select("*")
        .eq("student_id", student_id)
        .eq("word_or_phrase", clean_term)
        .execute()
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    if existing.data:
        row = existing.data[0]
        new_times = int(row.get("times_practiced") or 1) + 1
        supabase.table("student_vocabulary").update(
            {
                "genre_or_category": genre_or_category or row.get("genre_or_category", "General"),
                "meaning_or_note": meaning_or_note or row.get("meaning_or_note", ""),
                "mastery_status": mastery_status,
                "times_practiced": new_times,
                "updated_at": now_iso,
            }
        ).eq("id", row["id"]).execute()
    else:
        supabase.table("student_vocabulary").insert(
            {
                "student_id": student_id,
                "word_or_phrase": clean_term,
                "genre_or_category": genre_or_category,
                "meaning_or_note": meaning_or_note,
                "mastery_status": mastery_status,
                "times_practiced": 1,
                "updated_at": now_iso,
            }
        ).execute()

    add_xp(int(xp_earned))

    _recalculate_title_and_badges(student_id)
    return True


def get_student_dashboard_data(student_id: str) -> dict:
    supabase = get_supabase_client()
    activities = (
        supabase.table("student_activity_log")
        .select("*")
        .eq("student_id", student_id)
        .order("created_at", desc=True)
        .limit(100)
        .execute()
        .data
        or []
    )
    vocab = (
        supabase.table("student_vocabulary")
        .select("*")
        .eq("student_id", student_id)
        .order("updated_at", desc=True)
        .limit(200)
        .execute()
        .data
        or []
    )
    return {
        "activities": activities,
        "marked_history": [a for a in activities if a.get("activity_type") == "marked_item"],
        "quizzes": [a for a in activities if a.get("activity_type") == "quiz"],
        "lessons": [a for a in activities if a.get("activity_type") in ("lesson", "reading_practice")],
        "vocabulary": distinct_words(vocab),
    }


AUTH_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@600;700;800&family=Nunito:wght@400;600;700;800&display=swap');
:root { --ink:#2b2a4a; --muted:#64637f; --line:#e8e4f3; --accent:#6b63d9; --accent-dark:#4a43b0; --accent-soft:#eeecff; }
html, body, .stApp, .stApp p, .stApp label, .stApp input, .stApp button { font-family:'Nunito', system-ui, sans-serif; }
[data-testid="stIconMaterial"], [class*="material-symbols"] { font-family:'Material Symbols Rounded','Material Icons' !important; }
[data-testid="stElementContainer"]:has(style), .element-container:has(style) { display:none !important; }

/* ---------- Night-sky scene ---------- */
.stApp { isolation:isolate; background:linear-gradient(180deg,#1b1750 0%,#3a2f86 42%,#8a5fc7 74%,#f5a9b5 100%) !important; }
.stApp::before, .stApp::after { content:""; position:fixed; left:0; right:0; pointer-events:none; z-index:-1; }
.stApp::before {
  top:0; bottom:0;
  background:
    radial-gradient(circle at 92% 12%, #fff6d4 0 30px, rgba(255,246,212,.28) 31px 56px, rgba(255,246,212,.08) 57px 100px, transparent 101px),
    radial-gradient(1.7px 1.7px at 32px 46px, #fff, transparent) 0 0 / 290px 210px,
    radial-gradient(1.2px 1.2px at 118px 88px, rgba(255,255,255,.9), transparent) 0 0 / 290px 210px,
    radial-gradient(1.5px 1.5px at 214px 24px, #fff, transparent) 0 0 / 290px 210px,
    radial-gradient(1px 1px at 70px 160px, rgba(255,255,255,.85), transparent) 0 0 / 290px 210px;
  -webkit-mask-image:linear-gradient(180deg,#000 0%,#000 62%,transparent 100%);
  mask-image:linear-gradient(180deg,#000 0%,#000 62%,transparent 100%);
}
.stApp::after {
  bottom:0; height:26vh;
  background:
    radial-gradient(60% 75% at 16% 112%, #2a1f6b 0 98%, transparent 100%),
    radial-gradient(70% 85% at 68% 114%, #352a7c 0 98%, transparent 100%),
    radial-gradient(48% 62% at 100% 108%, #231a5c 0 98%, transparent 100%);
}
[data-testid="stHeader"] { background:transparent !important; }
[data-testid="stDecoration"] { display:none !important; }

/* ---------- Welcome card ---------- */
.block-container, [data-testid="stMainBlockContainer"] {
  width:min(520px, calc(100% - 2rem)) !important; max-width:none !important;
  margin:2.2rem auto 2.5rem !important; padding:1.6rem 1.8rem 1.9rem !important;
  background:rgba(255,253,248,.97); border:1px solid rgba(255,255,255,.8); border-radius:28px;
  box-shadow:0 26px 60px rgba(10,8,40,.38);
}
.auth-hero { text-align:center; padding:.2rem 0 1rem; }
.auth-owl {
  width:84px; height:84px; margin:0 auto .7rem; display:grid; place-items:center; font-size:2.8rem;
  background:linear-gradient(135deg,#3d3499,#8a63d8); border:4px solid #fff; border-radius:50%;
  box-shadow:0 10px 24px rgba(61,52,153,.35);
}
.auth-title { font-family:'Baloo 2', cursive; font-weight:800; font-size:clamp(1.7rem,5vw,2.25rem); line-height:1.1; color:var(--ink); }
.auth-sub { color:var(--muted); font-size:1rem; margin-top:.35rem; line-height:1.45; }
.auth-note { color:var(--muted); font-size:.85rem; text-align:center; margin-top:.9rem; line-height:1.4; }

/* ---------- Tabs ---------- */
:is([data-baseweb="tab-list"], [data-testid="stTabs"] [role="tablist"]) { gap:.35rem; background:var(--accent-soft); padding:.3rem; border-radius:999px; }
:is(button[data-baseweb="tab"], [data-testid="stTab"]) { flex:1; justify-content:center; height:2.6rem; border-radius:999px !important; background:transparent; }
:is(button[data-baseweb="tab"], [data-testid="stTab"]) p { font-weight:800 !important; color:var(--accent-dark) !important; }
:is(button[data-baseweb="tab"], [data-testid="stTab"])[aria-selected="true"] { background:#fff !important; box-shadow:0 3px 10px rgba(61,52,153,.18); }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"], [data-testid="stTab"] .react-aria-SelectionIndicator { display:none !important; }

/* ---------- Form ---------- */
[data-testid="stForm"] { border:none !important; background:transparent !important; padding:.5rem 0 0 !important; }
.stApp label p { font-weight:800 !important; color:var(--ink) !important; }
:is([data-baseweb="input"], [data-testid="stTextInputRootElement"]) { background:#fff !important; border:2px solid var(--line) !important; border-radius:14px !important; }
[data-baseweb="base-input"] { background:transparent !important; border-radius:14px !important; }
:is([data-baseweb="input"], [data-testid="stTextInputRootElement"]):focus-within { border-color:var(--accent) !important; box-shadow:0 0 0 3px rgba(107,99,217,.18); }
.stApp input { color:var(--ink) !important; font-weight:600; }
[data-testid="stFormSubmitButton"] button {
  height:3rem; border:none !important; border-radius:999px !important; color:#fff !important;
  background:linear-gradient(135deg,#6b63d9,#8a63d8) !important; box-shadow:0 8px 18px rgba(74,67,176,.35);
  transition:transform .15s ease, box-shadow .15s ease;
}
[data-testid="stFormSubmitButton"] button p { color:#fff !important; font-family:'Baloo 2', cursive; font-weight:700; font-size:1.1rem; }
[data-testid="stFormSubmitButton"] button:hover { transform:translateY(-2px); box-shadow:0 12px 22px rgba(74,67,176,.42); }
@media (max-width:520px) { .block-container, [data-testid="stMainBlockContainer"] { padding:1.2rem 1.1rem 1.5rem !important; margin-top:1.2rem !important; } }
</style>
"""

AUTH_HERO_HTML = (   # {otis} is filled in when the page is drawn
    '<div class="auth-hero">'
    '<div class="auth-owl">{otis}</div>'
    '<div class="auth-title">The Writing Adventure</div>'
    '<div class="auth-sub">Otis is ready to help you write. Sign in to keep your stars, titles and stories safe.</div>'
    '</div>'
)

AUTH_NOTE_HTML = (
    '<div class="auth-note">Ask a parent or teacher to help with your email if you are not sure. '
    'It is used to sign you in and to reset your PIN.</div>'
)

AUTH_ERROR_TEXT = "Could not reach the sign-in service: {kind}: {detail}"


def _auth_error(exc: Exception) -> str:
    detail = str(exc).strip(chr(39) + chr(34))[:300]
    return AUTH_ERROR_TEXT.format(kind=type(exc).__name__, detail=detail)


def _render_code_form() -> None:
    st.info(f"We sent a code to **{st.session_state['_signup']['email']}**. Type it here to finish.")
    with st.form("signup_code"):
        typed = st.text_input("The 6 numbers from the email", max_chars=10)
        if st.form_submit_button("Finish my account", use_container_width=True):
            details, msg = account_email.check_code(typed)
            if details:
                try:
                    ok, msg = sign_up_student(details["name"], details["email"], details["pin"], code_checked=True)
                except Exception as exc:
                    ok, msg = False, _auth_error(exc)
                if ok:
                    st.session_state.pop("_signup", None)
                    st.rerun()
            st.error(msg)
    if st.button("Start again", use_container_width=True):
        st.session_state.pop("_signup", None)
        st.rerun()


def _render_reset_form(token: str) -> None:
    if st.session_state.get("_pin_reset_done"):
        st.success(st.session_state["_pin_reset_done"])
    else:
        row = account_email.reset_account(get_supabase_client(), token)
        if row is None:
            st.error("This link has been used, has run out, or is not right. You can ask for a new one.")
        else:
            with st.form("new_pin"):
                st.markdown(f"**Choose a new PIN for {str(row.get('email') or '')}**")
                new_pin = st.text_input("New PIN (4 to 8 numbers)", type="password")
                again = st.text_input("Type it again", type="password")
                if st.form_submit_button("Save my new PIN", use_container_width=True):
                    if new_pin != again:
                        st.error("The two PINs do not match. Please try again.")
                    else:
                        try:
                            ok, msg = set_new_pin(row["student_id"], new_pin)
                        except Exception as exc:
                            ok, msg = False, _auth_error(exc)
                        if ok:
                            st.session_state["_pin_reset_done"] = msg
                            st.rerun()
                        st.error(msg)
    if st.button("Go to sign in", use_container_width=True):
        st.session_state.pop("_pin_reset_done", None)
        st.query_params.pop("reset", None)
        st.rerun()


def _render_forgot_pin() -> None:
    with st.expander("I forgot my PIN"):
        if not emailer.email_ready():
            st.write("Ask the grown-up who looks after this app to help you.")
            return
        with st.form("forgot_pin"):
            email = normalize_email(st.text_input("The email you sign in with"))
            if st.form_submit_button("Email me a link", use_container_width=True):
                if not EMAIL_PATTERN.match(email):
                    st.error("Please enter a real email address, like name@example.com.")
                    return
                try:
                    account_email.send_reset(get_supabase_client(), email)
                    st.success("If that email has an account, a link is on its way. It works for 30 minutes.")
                except Exception as exc:
                    print(f"[otis] PIN reset failed: {type(exc).__name__}")
                    st.error("The email could not be sent just now. Please try again in a few minutes.")


def render_auth_page() -> None:
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    from otis_mascot import otis_face
    st.markdown(AUTH_HERO_HTML.replace("{otis}", otis_face("76px")), unsafe_allow_html=True)

    reset_token = st.query_params.get("reset")
    if reset_token:
        _render_reset_form(str(reset_token))
        return
    if st.session_state.get("_signup"):
        _render_code_form()
        return

    tab_signin, tab_signup = st.tabs(["🔑 Sign in", "🌟 Create account"])

    with tab_signin:
        with st.form("signin_form", clear_on_submit=False):
            email_input = st.text_input("Email", placeholder="you@example.com")
            pin_input = st.text_input("Secret PIN", type="password", placeholder="••••")
            submitted = st.form_submit_button("Sign in", use_container_width=True)
            if submitted:
                try:
                    ok, msg = sign_in_student(email_input, pin_input)
                except Exception as exc:
                    ok, msg = False, _auth_error(exc)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
        _render_forgot_pin()

    with tab_signup:
        with st.form("signup_form", clear_on_submit=False):
            new_name = st.text_input("Your name", placeholder="e.g., Maya")
            new_email = st.text_input("Email", placeholder="you@example.com", key="signup_email")
            new_pin = st.text_input("Create a PIN (4 to 8 numbers)", type="password", placeholder="e.g., 2468")
            confirm_pin = st.text_input("Type your PIN again", type="password", placeholder="Same PIN again")
            created = st.form_submit_button("Create my account", use_container_width=True)
            if created:
                if new_pin != confirm_pin:
                    st.error("The two PINs do not match. Please try again.")
                else:
                    try:
                        ok, msg = sign_up_student(new_name, new_email, new_pin)
                    except Exception as exc:
                        ok, msg = False, _auth_error(exc)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    st.markdown(AUTH_NOTE_HTML, unsafe_allow_html=True)
