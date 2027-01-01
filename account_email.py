"""Emails that protect an account: the sign-up code and the 'forgot my PIN' link.

Nothing new is needed in the database:
* Sign-up: a 6-number code is emailed, and the account is only made once it is typed in. Until then the details
  are kept in this browser visit only.
* PIN reset: the link is signed (REPORT_LINK_SECRET), lasts RESET_MINUTES, and is tied to the current PIN, so it
  stops working as soon as the PIN changes.
"""
import base64
import hashlib
import hmac
import html
import secrets
import time

import streamlit as st

import emailer

CODE_MINUTES = 15
CODE_TRIES = 5
RESET_MINUTES = 30
EMAIL_GAP = 120        # seconds between emails to the same address


@st.cache_resource
def _last_sent():
    return {}          # shared by every visitor, so opening a new tab does not get round the wait


def _wait_over(kind, email):
    sent, now = _last_sent(), time.time()
    for key in [k for k, t in list(sent.items()) if now - t > EMAIL_GAP]:
        sent.pop(key, None)
    if (kind, email) in sent:
        return False
    sent[(kind, email)] = now
    return True


def _page(*paragraphs):
    return ("<div style='font-family:Arial,sans-serif;max-width:560px;line-height:1.5;color:#2b2a4a;'>"
            + "".join(f"<p>{p}</p>" for p in paragraphs) + "</div>")


# ---- sign-up code
def start_signup(details):
    """Email a code and remember the sign-up in this visit. details needs 'email'. Returns (ok, message)."""
    email = details["email"]
    if not _wait_over("signup", email):
        return False, "We just sent a code to that address. Please wait two minutes before asking for another."
    code = f"{secrets.randbelow(10 ** 6):06d}"
    try:
        emailer.send_email(
            email, "Your code for The Writing Adventure",
            _page("Someone is making an account on The Writing Adventure with this email address.",
                  f"The code is <b style='font-size:24px;letter-spacing:3px;'>{code}</b>",
                  f"It works for {CODE_MINUTES} minutes. If this was not you or your child, ignore this email and no account will be made."),
            f"Your code for The Writing Adventure is {code}. It works for {CODE_MINUTES} minutes.\n\n"
            "If this was not you or your child, ignore this email and no account will be made.")
    except Exception as exc:
        _last_sent().pop(("signup", email), None)
        print(f"[otis] sign-up code not sent: {type(exc).__name__}")
        return False, "We couldn't send an email to that address. Please check it and try again."
    st.session_state["_signup"] = {**details, "code": code, "until": time.time() + CODE_MINUTES * 60, "tries": 0}
    return True, ""


def check_code(typed):
    """Returns (details or None, message)."""
    pending = st.session_state.get("_signup")
    if not pending or time.time() > pending["until"] or pending["tries"] >= CODE_TRIES:
        st.session_state.pop("_signup", None)
        return None, "That code has run out. Please create your account again to get a new one."
    pending["tries"] += 1
    if not hmac.compare_digest("".join(str(typed or "").split()).encode(), pending["code"].encode()):
        return None, "That code is not right. Please check the email and try again."
    return pending, ""


# ---- PIN reset
def _sign(student_id, until, pin_now):
    text = f"reset:{student_id}:{until}:{hashlib.sha256(pin_now.encode()).hexdigest()}"
    return hmac.new(emailer.link_secret().encode(), text.encode(), hashlib.sha256).hexdigest()


def _pin_now(row):
    return str(row.get("pin_hash") or row.get("pin_code") or "")


def send_reset(db, email):
    """Email a reset link if the account exists. Says nothing about whether it does."""
    if not _wait_over("reset", email):
        return
    rows = db.table("student_profiles").select("*").eq("email", email).execute().data or []
    if not rows:
        return
    row, until = rows[0], int(time.time()) + RESET_MINUTES * 60
    who = base64.urlsafe_b64encode(str(row["student_id"]).encode()).decode().rstrip("=")
    url = f"{emailer.get_setting('APP_URL').rstrip('/')}/?reset={who}.{until}.{_sign(row['student_id'], until, _pin_now(row))}"
    try:
        emailer.send_email(
            email, "Choose a new PIN for The Writing Adventure",
            _page("Someone asked for a new PIN for The Writing Adventure.",
                  f"<a href='{html.escape(url)}'>Choose a new PIN</a>",
                  f"The link works once, for {RESET_MINUTES} minutes. If you did not ask for this, ignore this email. The PIN stays the same."),
            f"To choose a new PIN for The Writing Adventure, open: {url}\n\nThe link works once, for {RESET_MINUTES} minutes. "
            "If you did not ask for this, ignore this email.")
    except Exception as exc:
        _last_sent().pop(("reset", email), None)
        print(f"[otis] PIN reset email not sent: {type(exc).__name__}")
        raise RuntimeError("email not sent") from exc


def reset_account(db, token):
    """The account a reset link belongs to, or None if the link is wrong, used or too old."""
    try:
        who, until, sig = str(token).split(".")
        student_id = base64.urlsafe_b64decode(who + "=" * (-len(who) % 4)).decode()
        if int(until) < time.time() or not emailer.link_secret():
            return None
        rows = db.table("student_profiles").select("*").eq("student_id", student_id).execute().data or []
        if rows and hmac.compare_digest(sig.encode(), _sign(student_id, int(until), _pin_now(rows[0])).encode()):
            return rows[0]
    except Exception as exc:
        print(f"[otis] PIN reset link not accepted: {type(exc).__name__}")
    return None
