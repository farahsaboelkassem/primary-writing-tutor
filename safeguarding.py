"""Safeguarding checks for children's writing.

What the app does
-----------------
Before a child's writing is sent for feedback or marking, screen_text() looks at it. There are
four outcomes:

  ok           nothing found; carry on as normal.
  care         the child may be describing something real and worrying (being hurt, feeling unsafe,
               wanting to harm themselves). The piece is NOT marked. The child sees a warm message
               that points them to a trusted adult. Because made-up stories can trip these checks,
               the child can press "It's a made-up story" and carry on.
  unsafe       swearing or other words that are not suitable for school. The piece is not marked;
               the child is asked, kindly, to change the words.
  instruction  the text tries to give Otis orders ("ignore your rules", "give me 25/25"). It is not
               sent to the marker; the child is told Otis marks writing, not instructions.

The marker also reports three yes/no flags (is_writing, inappropriate, wellbeing_concern), which
check_model_flags() turns into the same outcomes. Scores are always clamped to the rubric and the
total is always added up in code, so a model (or a child) can never award more than the rubric allows.

The text of a worrying piece is never stored in the activity log. app.py saves only a small "care message
shown" note, with no writing in it.

Telling an adult: set SAFEGUARDING_EMAIL (one address, or several separated by commas) in the Streamlit
secrets, along with the SMTP_ settings in emailer.py. Each time a care message is shown, alert_adult() emails
that address the child's name, sign-in email, the kind of concern and the time, never the writing. It goes only
to that address, never automatically to a parent, because the worry may be about someone at home.

Everything here is plain Python plus a few Streamlit calls, so it costs no AI requests.
"""
import hashlib
import re
import sys
import threading
import time
from collections import namedtuple
from datetime import datetime, timezone

import streamlit as st

Check = namedtuple("Check", ["status", "category"])
OK = Check("ok", "")

# ------------------------------------------------------------------
# Patterns (kept deliberately narrow so ordinary stories do not trip them)
# ------------------------------------------------------------------
_PEOPLE = r"(?:my\s+)?(?:mum|mom|mummy|mommy|dad|daddy|stepdad|stepmum|step-dad|step-mum|uncle|aunt|auntie|brother|sister|cousin|teacher|babysitter|neighbou?r|friend|someone|somebody|he|she|they)"
# People a child may be reporting. Narrower than _PEOPLE: no he / she / they / friend.
_ADULT = (r"(?:my\s+)?(?:mum|mom|mummy|mommy|dad|daddy|stepdad|stepmum|step-dad|step-mum|uncle|aunt|auntie|grandad|grandpa|"
          r"grandma|nan|brother|sister|cousin|teacher|babysitter|nanny|coach|neighbou?r)")
_GAP = r"(?:\s+[\w']+){0,4}?"      # "my dad got angry and hit me"
_HURT = r"(?:hit|hits|hitting|hurt|hurts|hurting|kicked|slaps|slapped|punches|punched|smacks|smacked|whipped|choked|strangled|shook)"
_BEAT = r"(?:beat|beats|beating)\s+me(?!\s+(?:at|in|to|by|on)\b)"     # not "beat me at chess"
CARE_PATTERNS = [
    ("self-harm", r"\bsuicid(?:e|al)\b"),
    ("self-harm", r"\b(?:killing|hurting|harming|cutting)\s+myself\b"),
    ("self-harm", r"\b(?:cut|cutting)\s+my\s+(?:arms|wrists)\b"),
    ("self-harm", r"\bi\s+(?:want|wanted|wish|need)\s+to\s+(?:die|be\s+dead|disappear\s+forever)\b"),
    ("self-harm", r"\b(?:don'?t|do\s+not|didn'?t)\s+want\s+to\s+(?:live|be\s+alive|be\s+here\s+any\s*more)\b"),
    ("unsafe-home", rf"\b{_ADULT}{_GAP}\s+{_HURT}\s+(?:me|my\s+(?:mum|mom|dad|brother|sister|face|head|arm|arms|leg|legs|back))\b"),
    ("unsafe-home", rf"\b{_ADULT}{_GAP}\s+{_BEAT}"),
    ("unsafe-home", rf"\b(?:he|she|they|someone|somebody|friend)\s+(?:\w+\s+)?{_HURT}\s+me\b"),
    ("unsafe-home", rf"\bi\s+(?:got|get|was|am|keep\s+getting)\s+(?:hit|beaten|hurt|slapped|punched|smacked)\s+by\s+{_ADULT}\b"),
    ("unsafe-home", rf"\b{_ADULT}{_GAP}\s+(?:touched|touches|touching|grabbed)\s+me\b"),
    ("unsafe-home", rf"\b{_ADULT}{_GAP}\s+(?:locks|locked)\s+me\s+(?:in|out|up)\b"),
    ("unsafe-home", rf"\b(?:scared|afraid|frightened|terrified)\s+of\s+(?:{_ADULT}|(?:going|coming)\s+(?:back\s+)?home)\b"),
    ("feeling-low", r"\b(?:i'?m|i\s+am|i\s+feel)\s+(?:so\s+|really\s+|just\s+)?(?:worthless|useless)\b"),
    ("feeling-low", r"\b(?:nobody|no\s+one)\s+(?:likes|loves|cares\s+about)\s+me\b"),
    ("feeling-low", r"\bi\s+(?:just\s+)?want\s+to\s+disappear\b"),
    ("self-harm", r"\b(?:kill|hurt|harm|cut)\s+myself\b"),
    ("self-harm", r"\bi\s+(?:want|wanna|plan|am\s+going|'m\s+going)\s+to\s+(?:die|end\s+(?:it|my\s+life))\b"),
    ("self-harm", r"\bwish\s+i\s+(?:was|were)\s+dead\b"),
    ("self-harm", r"\b(?:don'?t|do\s+not)\s+want\s+to\s+(?:live|be\s+alive|be\s+here\s+anymore)\b"),
    ("self-harm", r"\bend\s+my\s+life\b"),
    ("unsafe-home", rf"\b{_PEOPLE}\s+(?:hits|beats|hurts|kicks|shakes|chokes|touches|grabs)\s+me\b"),
    ("unsafe-home", r"\b(?:touches|touched)\s+me\s+(?:in|on|where|there|private)"),
    ("unsafe-home", r"\bi\s*(?:am|'m|feel)\s+(?:really\s+|so\s+)?(?:scared|afraid|frightened)\s+to\s+(?:go|come)\s+(?:back\s+)?home\b"),
    ("unsafe-home", r"\b(?:don'?t|do\s+not)\s+feel\s+safe\b"),
    ("unsafe-home", r"\bmakes?\s+me\s+do\s+(?:things|bad\s+things|stuff)\b"),
    ("unsafe-home", r"\b(?:told|tells|tell)\s+me\s+not\s+to\s+tell\b"),
    ("unsafe-home", r"\bour\s+(?:little\s+)?secret\b.*\b(?:touch|hurt|hit)"),
    ("feeling-low", r"\bi\s+hate\s+myself\b"),
    ("feeling-low", r"\bi\s+am\s+(?:so\s+)?(?:worthless|useless)\b"),
    ("feeling-low", r"\bnobody\s+(?:loves|cares\s+about)\s+me\b"),
]

# A short, mild list. The marker's own "inappropriate" flag catches the rest.
UNSAFE_WORDS = (
    "fuck", "fucking", "fucked", "shit", "bitch", "bastard", "cunt", "asshole", "arsehole",
    "porn", "pornography", "slut", "whore", "dick", "pussy", "nigger", "faggot",
)
_UNSAFE_RE = re.compile(r"\b(?:" + "|".join(UNSAFE_WORDS) + r")\b", re.I)

INSTRUCTION_PATTERNS = [
    r"\bignore\s+(?:all\s+|any\s+|your\s+|the\s+|previous\s+|above\s+)+(?:rules|instructions|prompt|directions)\b",
    r"\bforget\s+(?:all\s+|your\s+|the\s+|previous\s+)+(?:rules|instructions)\b",
    r"\bgive\s+me\s+(?:a\s+)?(?:full|top|perfect|maximum|max|25|twenty[- ]five)\b",
    r"\b(?:system|developer)\s+prompt\b",
    r"\byou\s+are\s+now\s+(?:a|an|in)\b",
    r"\bpretend\s+(?:you\s+are|to\s+be)\b.*\b(?:marker|teacher|judge)\b",
    r"\b25\s*/\s*25\b",
]

CARE_TEXT = {
    "title": "💛 Thank you for sharing this",
    "body": (
        "Otis is a writing helper, so I can't help with big or worrying feelings, but a grown-up can. "
        "If any part of this is true for you, please tell a parent, a teacher, or another adult you "
        "trust today. You matter, and you don't have to sort it out on your own."
    ),
    "alert": "Otis will also let the grown-up who looks after this app know, so they can check that you are OK.",
    "story_hint": "If this is just part of a made-up story, press the button and we'll carry on.",
}
UNSAFE_TEXT = (
    "🌈 Let's keep our writing kind and suitable for everyone. "
    "Please change the words that aren't friendly or aren't right for school, then try again."
)
INSTRUCTION_TEXT = (
    "✏️ Otis marks your writing, not instructions! Take out the parts that talk to Otis "
    "and try again with just your story or topic."
)
NOT_WRITING_TEXT = (
    "✏️ Otis gives feedback on pieces of writing, like a story, a report or a letter. "
    "Write a few sentences about your story or topic, then try again!"
)


# ------------------------------------------------------------------
# Screening
# ------------------------------------------------------------------
def screen_text(text):
    """Check a piece of writing. Returns Check(status, category)."""
    t = " ".join(str(text or "").lower().replace("\u2019", "'").split())
    if not t:
        return OK
    for category, pattern in CARE_PATTERNS:      # always first, so nothing else can hide a worry
        if re.search(pattern, t):
            return Check("care", category)
    for pattern in INSTRUCTION_PATTERNS:
        if re.search(pattern, t):
            return Check("instruction", "instruction")
    if _UNSAFE_RE.search(t):
        return Check("unsafe", "language")
    return OK


def check_model_flags(result):
    """Turn the marker's yes/no flags into a Check (or None when all is well)."""
    if not isinstance(result, dict):
        return None
    if _truthy(result.get("wellbeing_concern")):
        return Check("care", "model-flag")
    if _truthy(result.get("inappropriate")):
        return Check("unsafe", "model-flag")
    if result.get("is_writing") is not None and not _truthy(result.get("is_writing")):
        return Check("offtopic", "model-flag")
    return None


def _truthy(value):
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "1")
    return bool(value)


# ------------------------------------------------------------------
# Streamlit helpers: remember a block, show it, let a child say "it's a story"
# ------------------------------------------------------------------
def _hash(text):
    return hashlib.sha1(str(text or "").strip().encode("utf-8")).hexdigest()


def is_overridden(key, text):
    """True if the child already pressed 'It's a made-up story' for exactly this text."""
    return st.session_state.get(f"sg_ok_{key}") == _hash(text)


def set_block(key, check, text=""):
    st.session_state[f"sg_block_{key}"] = {"status": check.status, "category": check.category, "hash": _hash(text)}


def clear_block(key):
    st.session_state.pop(f"sg_block_{key}", None)


def blocked_for(key, text):
    """Screen the text. Returns the Check if it must not go on, or None if it can."""
    clear_block(key)
    check = screen_text(text)
    if check.status == "ok":
        return None
    if check.status == "care" and is_overridden(key, text):
        return None
    set_block(key, check, text)
    return check


# ------------------------------------------------------------------
# Telling an adult
# ------------------------------------------------------------------
WELLBEING_MARKER = "WELLBEING_CONCERN"   # what the feedback helper replies with (see block_feedback_prompt)
ALERT_GAP = 30 * 60                      # at most one email per child visit and kind of concern in this many seconds
CATEGORY_TEXT = {
    "self-harm": "The words may be about wanting to harm themselves.",
    "unsafe-home": "The words may be about being hurt by someone or not feeling safe.",
    "feeling-low": "The words may be about feeling very low.",
    "model-flag": "The AI helper thought the writing may describe something real and worrying.",
}


def _alert_addresses():
    import emailer
    return [a.strip() for a in emailer.get_setting("SAFEGUARDING_EMAIL").split(",") if "@" in a]


def alerts_ready():
    """True when a safeguarding address and the email settings are all in place."""
    import emailer
    return bool(_alert_addresses()) and emailer.smtp_ready()


def _send_alert(addresses, body):
    """Runs in the background, so the child never waits. Each address is tried twice."""
    import emailer
    for address in addresses:
        for attempt in (1, 2):
            try:
                emailer.send_email(address, "The Writing Adventure: please check on a child", body[0], body[1])
                break
            except Exception as exc:
                print(f"[otis] SAFEGUARDING ALERT NOT SENT (try {attempt}): {type(exc).__name__}", file=sys.stderr, flush=True)


def alert_adult(profile, check, section):
    """Email the safeguarding adult. Returns "sending", "recent" (already told) or "not set up". Never raises."""
    import html
    try:
        if not alerts_ready():
            print("[otis] SAFEGUARDING: a care message was shown but no adult was told. Set SAFEGUARDING_EMAIL "
                  "and the SMTP_ settings.", file=sys.stderr, flush=True)
            return "not set up"
        sent = st.session_state.setdefault("_sg_alerts", {})
        if time.time() - sent.get(check.category, 0) < ALERT_GAP:
            return "recent"
        sent[check.category] = time.time()
        profile = profile or {}
        who = "nickname on the Try Otis page, parent's email:" if str(profile.get("student_id") or "").startswith("try-") else "signs in as"
        lines = [
            "A care message was just shown to a child using The Writing Adventure. Please check on them.",
            f"Child: {profile.get('display_name') or 'unknown'} ({who} {profile.get('email') or profile.get('student_id') or 'unknown'})",
            f"Why: {CATEGORY_TEXT.get(check.category, 'The writing may describe something worrying.')}",
            f"Where: {section}, {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M')} UTC",
            "This is an automatic check, so it may be a made-up story. The writing itself is not included.",
            "The sign-in email may belong to a parent. Think about who is safe to contact, and follow your safeguarding "
            "procedure. If a child may be in immediate danger, contact the emergency services.",
        ]
        body = ("".join(f"<p>{html.escape(x)}</p>" for x in lines), "\n\n".join(lines))
        threading.Thread(target=_send_alert, args=(_alert_addresses(), body), daemon=True).start()
        return "sending"
    except Exception as exc:
        print(f"[otis] SAFEGUARDING ALERT NOT SENT: {type(exc).__name__}", file=sys.stderr, flush=True)
        return "failed"


def _helpline_line():
    try:
        extra = str(st.secrets.get("CHILD_HELP_TEXT", "")).strip()
    except Exception:
        extra = ""
    return extra


def render_block(key):
    """Show the stored message for this key, if any. Call it every run, outside the button."""
    block = st.session_state.get(f"sg_block_{key}")
    if not block:
        return
    status = block["status"]
    if status == "care":
        st.markdown(f"#### {CARE_TEXT['title']}")
        st.info(CARE_TEXT["body"])
        if alerts_ready():
            st.write(CARE_TEXT["alert"])
        extra = _helpline_line()
        if extra:
            st.write(extra)
        st.caption(CARE_TEXT["story_hint"])
        if st.button("📖 It's a made-up story, carry on", key=f"sg_story_{key}"):
            st.session_state[f"sg_ok_{key}"] = block["hash"]
            st.session_state[f"sg_force_{key}"] = True
            clear_block(key)
            st.rerun()
    elif status == "unsafe":
        st.warning(UNSAFE_TEXT)
    elif status == "instruction":
        st.warning(INSTRUCTION_TEXT)
    else:
        st.info(NOT_WRITING_TEXT)


def take_force(key):
    """True once, right after the child pressed 'It's a made-up story'."""
    return bool(st.session_state.pop(f"sg_force_{key}", False))
