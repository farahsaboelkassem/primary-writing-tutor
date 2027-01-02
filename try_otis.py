"""The "Try Otis" teaser: the Marking Arena on its own for invited children, and a look at what is coming.

It is a separate Streamlit app with its own address, made from this same repository with teaser_app.py as its main file.
That app only ever shows the teaser, whatever is added to its address. The main app never shows it.

  Anyone           sees what Otis does, what is coming soon, and can ask for an email when the full app is live.
  Invited parents  type the invite code, agree, and confirm their email with a code. They are then emailed two links:
                     the child's own link (no PIN to remember), and
                     a parent link to change their choices or delete everything.
  Invited children get the Marking Arena only: typed writing, a few pieces a day, no photos and no microphone.

Invites stay shut until the safeguarding alerts can be sent and TEASER_INVITE_CODE is in the Streamlit secrets, so add
that code last, after a test alert has arrived. If the alert settings go missing, the children's page shuts too.

Settings (the teaser app's own Streamlit secrets, never in the repository). It also needs the same Supabase, OpenRouter,
SMTP_ and SAFEGUARDING_EMAIL settings as the main app:
    APP_URL               the TEASER's address, because its emailed links are made from it
    TEASER_INVITE_CODE    8 characters or more. Several codes can be separated by commas.
    TEASER_MAX_CHILDREN   places, 30 if not set
    TEASER_DAILY_MARKS    marked pieces per child per day, 3 if not set

Three separate choices for a parent: using the page (needed), letting Otis learn from the writing (training_permission,
the same switch as the Check marks page), and the launch email. Without the second, marked pieces are not kept.
The tables are in teaser_setup.sql.
"""
import hmac
import html
import os
import secrets
import threading
import time
from datetime import datetime, timezone

import streamlit as st

import account_email
import emailer
import report_delivery
import safeguarding
from check_marks import set_permission
from stages import AGE_BANDS, normalise_band

PAGE = "try-otis"                      # marks a sign-up in progress as belonging to this page
SWITCH = "OTIS_TEASER_ONLY"            # set by teaser_app.py before anything else runs
PREFIX = "try-"                        # every invited child's id starts with this. The main sign-in can never match it.
CONSENT_VERSION = "draft-1"            # change this whenever the wording in CONSENT_FACTS or the tick boxes changes
MIN_CODE = 8
MAX_WRONG, WRONG_WINDOW = 30, 15 * 60  # wrong invite codes, shared by every visitor
MAX_NOTIFY, NOTIFY_WINDOW = 60, 3600   # launch sign-ups an hour, so nobody can use the form to flood people with email

COMING_SOON = (
    ("🥋", "Writing Dojo", "Plan and build a story, report or letter one step at a time."),
    ("📖", "Reading", "Texts to enjoy, with questions that build understanding."),
    ("📚", "Vocabulary Vault", "Collect powerful words and practise using them."),
    ("✏️", "Grammar and language", "Short lessons, then quick practice."),
    ("🐝", "Spelling Arena", "Learn the rules, then train with your own words."),
    ("🎮", "Games Arena", "Games that practise real writing skills."),
)

CONSENT_FACTS = (
    "**What we ask for:** your email, a nickname for your child and their grades. Please don't use their real full name.",
    "**How marking works:** the writing is sent to outside AI services to be marked. We don't send the nickname or your email "
    "with it. Please ask your child to leave out surnames, addresses and school names.",
    "**Marks can be wrong.** They come from AI, so use them as a guide.",
    "**What we keep:** your email, the nickname, the grades, the marks and a note if a safety message was shown. We also keep what's in the writing box and its latest "
    "feedback, so a page refresh doesn't lose it. We only keep a copy of each marked piece if you say yes to the training choice below.",
    "**Safety:** if the writing suggests your child may not be safe, it isn't marked. They're asked to talk to an adult they "
    "trust, and the person who runs the app is told and may contact you.",
    "**Changing your mind:** we'll email you a private link. Use it to change your choices or delete everything at any time.",
)

_lock = threading.Lock()
_wrong, _notified = [], []


# ------------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------------
def stand_alone():
    """True in the teaser app, False in the main app. Nothing a visitor types can change it."""
    return os.environ.get(SWITCH) == "1"


def is_guest(profile):
    return str((profile or {}).get("student_id") or "").startswith(PREFIX)


def _number(name, default):
    try:
        return max(0, int(emailer.get_setting(name) or default))
    except ValueError:
        return default


def _now():
    return datetime.now(timezone.utc)


def _room(times, limit, window, now=None):
    """Count one more in a shared list. False when the limit for the window is used up."""
    now = now or time.time()
    with _lock:
        times[:] = [t for t in times if now - t < window]
        if len(times) >= limit:
            return False
        times.append(now)
        return True


def safe_to_open():
    """Children may only write here when a worry would reach an adult and parents can be emailed."""
    return safeguarding.alerts_ready() and emailer.email_ready()


def _codes():
    return [c.strip() for c in emailer.get_setting("TEASER_INVITE_CODE").split(",") if len(c.strip()) >= MIN_CODE]


def invites_open():
    return safe_to_open() and bool(_codes())


def check_invite(typed, now=None):
    """Returns "ok", "wrong" or "locked"."""
    now = now or time.time()
    with _lock:
        _wrong[:] = [t for t in _wrong if now - t < WRONG_WINDOW]
        if len(_wrong) >= MAX_WRONG:
            return "locked"
        typed = str(typed or "").strip().lower().encode("utf-8")
        if any([hmac.compare_digest(typed, c.lower().encode("utf-8")) for c in _codes()]):
            return "ok"
        _wrong.append(now)
        return "wrong"


def _link(kind, token_for):
    """kind: "child", "parent" or "notify". The links are signed, like the ones in report emails."""
    return f"{emailer.get_setting('APP_URL').rstrip('/')}/?{kind}={report_delivery.sign('try-' + kind, token_for)}"


def _email(to, subject, paragraphs, button=None, after=()):
    """paragraphs and after are plain text. button: (words, address)."""
    line = lambda p: f"<p>{html.escape(p)}</p>"
    body = "".join(map(line, paragraphs))
    text = list(paragraphs)
    if button:
        body += (f"<p><a href='{html.escape(button[1])}' style='background:#4a43b0;color:#fff;padding:10px 18px;border-radius:999px;"
                 f"text-decoration:none;font-weight:bold;'>{html.escape(button[0])}</a></p>")
        text.append(f"{button[0]}: {button[1]}")
    for p in after:
        words, _, url = p.partition("||")
        body += f"<p>{html.escape(words)}" + (f" <a href='{html.escape(url)}'>Open my parent page</a>" if url else "") + "</p>"
        text.append(f"{words} {url}".strip())
    emailer.send_email(to, subject, f"<div style='font-family:Arial,sans-serif;max-width:560px;line-height:1.5;color:#2b2a4a;'>{body}</div>",
                       "\n\n".join(text))


# ------------------------------------------------------------------
# Invited children
# ------------------------------------------------------------------
def places_left(db):
    used = len(db.table("teaser_children").select("student_id").execute().data or [])
    return max(0, _number("TEASER_MAX_CHILDREN", 30) - used)


def add_child(db, *, email, nickname, band, training, notify):
    """Make the child's place, only after the parent's email is confirmed. Returns the child's id."""
    sid = PREFIX + secrets.token_hex(8)
    now = _now().isoformat()
    db.table("student_profiles").insert({
        "student_id": sid, "display_name": nickname, "pin_code": "", "grade_level": band, "xp_points": 0, "badges": [],
        "created_at": now, "last_active": now,      # no email here, so the parent can still make a normal account later
    }).execute()
    try:
        db.table("teaser_children").insert({
            "student_id": sid, "parent_email": email, "consent_version": CONSENT_VERSION, "consented_at": now,
            "training_consent": bool(training),
        }).execute()
        set_permission(db, sid, bool(training))
    except Exception:
        db.table("student_profiles").delete().eq("student_id", sid).execute()     # never half a sign-up
        raise
    if notify:
        try:
            save_notify(db, email, confirmed=True)
        except Exception as exc:            # the place matters more. They can switch this on from their parent page.
            print(f"[otis] try otis: launch email not saved: {type(exc).__name__}")
    return sid


def load_child(db, sid):
    """The child's profile for this page, or None if their place has gone."""
    rows = db.table("teaser_children").select("*").eq("student_id", sid).execute().data or []
    people = db.table("student_profiles").select("student_id,display_name,grade_level,xp_points,badges").eq("student_id", sid).execute().data or []
    if not rows or not people:
        return None
    # "email" is the parent's, so a safeguarding alert tells the app's owner who to contact.
    return {**people[0], "email": rows[0]["parent_email"], "keeps_writing": rows[0]["training_consent"] is True,
            "marks_day": str(rows[0].get("marks_day") or ""), "marks_count": int(rows[0].get("marks_count") or 0)}


def marks_left(profile):
    used = profile["marks_count"] if profile["marks_day"] == _now().date().isoformat() else 0
    return max(0, _number("TEASER_DAILY_MARKS", 3) - used)


def count_mark(db, profile):
    """One more piece marked today. Never raises: the child still gets their feedback."""
    today = _now().date().isoformat()
    used = profile["marks_count"] if profile["marks_day"] == today else 0
    profile.update(marks_day=today, marks_count=used + 1)
    try:
        db.table("teaser_children").update({"marks_day": today, "marks_count": used + 1}).eq("student_id", profile["student_id"]).execute()
    except Exception as exc:
        print(f"[otis] try otis: daily count not saved: {type(exc).__name__}")


def set_training(db, sid, on):
    """The parent's choice. Turning it off also deletes the pieces kept so far."""
    if not on:
        set_permission(db, sid, False)
    db.table("teaser_children").update({"training_consent": bool(on)}).eq("student_id", sid).execute()
    if on:
        set_permission(db, sid, True)
    else:
        db.table("student_writing").delete().eq("student_id", sid).execute()


def delete_child(db, sid):
    """Everything about this child. Removing the profile removes their marks, writing, checks and consent with it."""
    db.table("student_drafts").delete().eq("student_id", sid).execute()
    db.table("student_profiles").delete().eq("student_id", sid).execute()
    db.table("student_drafts").delete().eq("student_id", sid).execute()     # again, in case an open page saved in between


# ------------------------------------------------------------------
# The launch list
# ------------------------------------------------------------------
def on_list(db, email):
    rows = db.table("launch_notify").select("id,confirmed_at").eq("email", email).execute().data or []
    return rows[0] if rows else None


def save_notify(db, email, confirmed=False):
    """Returns the row. An address is only ever on the list once."""
    row = on_list(db, email)
    when = _now().isoformat() if confirmed else None
    if row is None:
        return db.table("launch_notify").insert({"email": email, "confirmed_at": when}).execute().data[0]
    if confirmed and not row.get("confirmed_at"):
        db.table("launch_notify").update({"confirmed_at": when}).eq("id", row["id"]).execute()
    return row


def ask_notify(db, email):
    """The public form. Says the same thing whether or not the address was already there. Returns (ok, message)."""
    email = str(email or "").strip().lower()
    if len(email) > 120 or not report_delivery.EMAIL_RE.match(email):
        return False, "That email address doesn't look right. Please check it."
    if not _room(_notified, MAX_NOTIFY, NOTIFY_WINDOW):
        return False, "Lots of people are signing up right now. Please try again in an hour."
    row = save_notify(db, email)
    if not emailer.email_ready():
        return True, "Thank you! Your email is saved."
    if not row.get("confirmed_at") and account_email._wait_over("notify", email):
        try:
            _email(email, "Shall we tell you when The Writing Adventure is live?",
                   ["Someone asked us to email this address when The Writing Adventure, a writing app for primary children, is live."],
                   ("Yes, tell me when it's live", _link("notify", row["id"])),
                   ["If this wasn't you, ignore this email and we won't write again."])
        except Exception as exc:
            account_email._last_sent().pop(("notify", email), None)
            print(f"[otis] try otis: launch confirmation not sent: {type(exc).__name__}")
            return False, "We couldn't send an email to that address. Please check it and try again."
    return True, "Thank you! Please check your inbox and press the button in our email to confirm. If you've already confirmed, you're all set."


# ------------------------------------------------------------------
# The page
# ------------------------------------------------------------------
STYLE = """<style>
.to-hero{display:flex;align-items:center;gap:1.4rem;flex-wrap:wrap;padding:1.6rem 1.8rem;border-radius:24px;color:#fff;
 background:linear-gradient(120deg,#3d3499,#8a63d8);margin-bottom:1.2rem}
.to-hero .to-text{flex:1 1 16rem;min-width:0}
.to-hero h1{color:#fff!important;margin:0;padding:0;line-height:1.15}
.to-hero p{color:#fff;margin:.5rem 0 0;font-size:1.1rem}
.to-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.9rem;margin:.4rem 0 1.2rem}
.to-card{background:#fff;border:1px solid #e8e4f3;border-radius:18px;padding:1rem 1.1rem}
.to-card b{display:block;font-size:1.08rem}
.to-card span.i{font-size:1.7rem}
.to-soon{background:#f7f5ff;border-style:dashed;border-color:#b9b2e8}
</style>"""


def _cards(items, soon=False):
    cards = "".join(f'<div class="to-card{" to-soon" if soon else ""}"><span class="i">{i}</span><b>{html.escape(t)}</b>{html.escape(d)}</div>'
                    for i, t, d in items)
    st.markdown(f'<div class="to-grid">{cards}</div>', unsafe_allow_html=True)


def _hero():
    from otis_mascot import otis_face   # imported here: it loads the whole menu
    st.markdown(f'<div class="to-hero">{otis_face("6rem")}<div class="to-text"><h1>Try Otis, the writing coach</h1>'
                "<p>An early look at The Writing Adventure, a writing app for Grades 1 to 6.</p></div></div>", unsafe_allow_html=True)


def _message():
    msg = st.session_state.pop("_try_msg", None)
    if msg:
        (st.success if msg[0] else st.error)(msg[1])


def _failed(where, exc):
    print(f"[otis] try otis: {where}: {type(exc).__name__} {getattr(exc, 'code', '') or ''}")
    return False, "Something went wrong, so nothing was saved. Please try again in a few minutes."


def _notify_form(db, key):
    with st.form(f"try_notify_{key}", clear_on_submit=True):
        email = st.text_input("Parent's email", placeholder="you@example.com")
        st.caption("We'll only use it to tell you when the full app is live. Children, please ask a grown-up to fill this in.")
        sent = st.form_submit_button("🔔 Tell me when it's live", type="primary", use_container_width=True)
    if sent:
        try:
            ok, text = ask_notify(db, email)
        except Exception as exc:
            ok, text = _failed("launch list", exc)
        (st.success if ok else st.error)(text)


def coming_soon(db, in_arena=False):
    """More coming soon, and the launch email. Also drawn under the Marking Arena."""
    if in_arena:
        st.markdown("---")
    st.markdown("### 🚀 More coming soon")
    st.write("The Marking Arena is just one part of The Writing Adventure. Here's what else is on the way.")
    _cards(COMING_SOON, soon=True)
    if in_arena:
        with st.expander("👪 Parents: hear when the full app is live"):
            _notify_form(db, "arena")
    else:
        st.markdown("### 🔔 Be the first to know")
        _notify_form(db, "public")


def _invite_form(db):
    st.markdown("### 🎟️ Got an invite?")
    if not invites_open():
        st.info("Invites aren't open yet. Leave your email below and we'll tell you when the full app is live.")
        return
    if st.session_state.get("_signup", {}).get("for") == PAGE:
        _code_form(db)
        return
    if not st.session_state.get("_try_invited"):
        st.write("This is a small test with a limited number of places. A parent needs to fill this part in.")
        with st.form("try_invite"):
            typed = st.text_input("Invite code", autocomplete="off")
            sent = st.form_submit_button("Continue", type="primary")
        if sent:
            answer = check_invite(typed)
            if answer == "ok":
                st.session_state["_try_invited"] = True
                st.rerun()
            st.error("Too many tries. Please wait 15 minutes." if answer == "locked" else "That code isn't right. Please check it and try again.")
        return
    if places_left(db) < 1:
        st.info("All the test places are taken. Leave your email below and we'll tell you when the full app is live.")
        return
    st.markdown("**For parents and carers.** Please read this first.")
    st.markdown("\n".join(f"- {fact}" for fact in CONSENT_FACTS))
    with st.form("try_consent"):
        email = st.text_input("Your email", placeholder="you@example.com")
        nickname = st.text_input("A nickname for your child", max_chars=30, placeholder="e.g., Star Writer")
        band = st.selectbox("Their grades", AGE_BANDS, index=None, placeholder="Choose one")
        agree = st.checkbox("I'm this child's parent or carer, and I agree to them using this test page as described above. (Needed)")
        training = st.checkbox("Otis can learn from my child's writing. Marked pieces are kept, checked by the person who runs the app, "
                               "and used with names taken out. (Your choice)")
        notify = st.checkbox("Email me when the full app is live. (Your choice)")
        sent = st.form_submit_button("Email me a code", type="primary", use_container_width=True)
    if not sent:
        return
    email, nickname = email.strip().lower(), " ".join(nickname.split())
    if len(email) > 120 or not report_delivery.EMAIL_RE.match(email):
        st.error("That email address doesn't look right. Please check it.")
    elif len(nickname) < 2 or "@" in nickname:
        st.error("Please choose a nickname with at least 2 letters.")
    elif safeguarding.screen_text(nickname).status != "ok":
        st.error("Please choose a different nickname.")
    elif band is None:
        st.error("Please choose your child's grades.")
    elif not agree:
        st.error("Your child can only use this page if you tick the first box.")
    else:
        ok, text = account_email.start_signup({"email": email, "nickname": nickname, "band": band, "training": training,
                                               "notify": notify, "for": PAGE})
        if ok:
            st.rerun()
        st.error(text)


def _code_form(db):
    st.write(f"We've emailed a 6-number code to **{html.escape(st.session_state['_signup']['email'])}**. Type it here to finish.")
    with st.form("try_code"):
        typed = st.text_input("Code", autocomplete="one-time-code")
        sent = st.form_submit_button("Finish", type="primary")
    if st.button("Start again"):
        st.session_state.pop("_signup", None)
        st.rerun()
    if not sent:
        return
    details, text = account_email.check_code(typed)
    if not details:
        st.error(text)
        return
    if places_left(db) < 1:
        st.session_state.pop("_signup", None)
        st.error("Sorry, the last place has just been taken.")
        return
    try:
        sid = add_child(db, **{k: details[k] for k in ("email", "nickname", "band", "training", "notify")})
    except Exception as exc:
        st.error(_failed("sign-up", exc)[1])
        return
    st.session_state.pop("_signup", None)
    try:
        _email(details["email"], "Your links for The Writing Adventure",
               [f"Thank you for letting {details['nickname']} try Otis. This link opens their own page. There is no PIN, so please only share it with them."],
               ("Open the Marking Arena", _link("child", sid)),
               ["Your own page, to change your choices or delete everything:||" + _link("parent", sid), "Please keep this email."])
        mailed = True
    except Exception as exc:
        print(f"[otis] try otis: links not emailed: {type(exc).__name__}")
        mailed = False
    st.session_state["_try_new"] = (sid, mailed)
    st.rerun()


def _welcome():
    sid, mailed = st.session_state["_try_new"]
    st.success("All done! Your child's page is ready.")
    if mailed:
        st.write("We've emailed you two links: one for your child, and a private one for you to change your choices or delete everything.")
    else:
        st.warning("We couldn't email your links, so please save both of these now.")
        st.code(_link("child", sid), language=None)
        st.caption("Your private parent page:")
        st.code(_link("parent", sid), language=None)
    if st.button("✏️ Hand over to my child", type="primary", use_container_width=True):
        st.session_state.pop("_try_new", None)
        st.query_params["child"] = report_delivery.sign("try-child", sid)    # a refresh keeps their place
        st.rerun()


def _parent_page(db, token):
    st.markdown("### 👪 Your parent page")
    sid = report_delivery.verify("try-parent", token)
    child = load_child(db, sid) if sid else None
    if child is None:
        st.info("This link isn't valid, or everything has already been deleted.")
        return
    st.write(f"Choices for **{html.escape(child['display_name'])}**.")
    with st.form("try_choices"):
        training = st.checkbox("Otis can learn from my child's writing", value=child["keeps_writing"],
                               help="If you turn this off, the pieces we kept are deleted.")
        was = bool((on_list(db, child["email"]) or {}).get("confirmed_at"))
        notify = st.checkbox("Email me when the full app is live", value=was)
        save = st.form_submit_button("Save my choices", type="primary")
    if save:
        try:
            if training != child["keeps_writing"]:
                set_training(db, sid, training)
            if notify and not was:
                save_notify(db, child["email"], confirmed=True)
            elif was and not notify:
                db.table("launch_notify").delete().eq("email", child["email"]).execute()
            st.session_state["_try_msg"] = (True, "Your choices are saved.")
        except Exception as exc:
            st.session_state["_try_msg"] = (False, _failed("choices", exc)[1])
        st.rerun()
    st.markdown("**Delete everything**")
    st.write("This removes your child's page, marks, writing and your email. It can't be undone.")
    sure = st.checkbox("Yes, delete everything")
    if st.button("Delete", disabled=not sure):
        try:
            delete_child(db, sid)
            others = db.table("teaser_children").select("student_id").eq("parent_email", child["email"]).execute().data
            if not others:          # a brother or sister may still be using the page
                db.table("launch_notify").delete().eq("email", child["email"]).execute()
            st.session_state["_try_msg"] = (True, "Everything has been deleted.")
        except Exception as exc:
            print(f"[otis] try otis: delete failed: {type(exc).__name__}")
            st.session_state["_try_msg"] = (False, "We couldn't delete everything just now. Please try again in a few minutes.")
        st.rerun()


def _notify_page(db, token):
    rid = report_delivery.verify("try-notify", token)
    st.markdown("### 🔔 Launch email")
    if not rid:
        st.info("This link isn't valid.")
        return
    st.write("Shall we email you once, when the full app is live?")     # buttons, because mail scanners open links by themselves
    a, b = st.columns(2)
    yes = a.button("Yes, tell me", type="primary", use_container_width=True)
    no = b.button("No, take me off the list", use_container_width=True)
    if yes:
        done = db.table("launch_notify").update({"confirmed_at": _now().isoformat()}).eq("id", rid).execute().data
        (st.success if done else st.info)("You're on the list!" if done else "This address isn't on the list any more.")
    if no:
        db.table("launch_notify").delete().eq("id", rid).execute()
        st.success("Done. We won't email you.")


def enter(db):
    """Draw the page for whoever is here. Returns the child's profile when they may use the Marking Arena, else None."""
    st.markdown(STYLE, unsafe_allow_html=True)
    st.session_state.pop("student_profile", None)
    params = st.query_params
    child = params.get("child")
    if child and db is not None:
        try:
            sid = report_delivery.verify("try-child", child)
            profile = load_child(db, sid) if sid else None
            problem = None if profile else "This link isn't working any more. Please ask your grown-up to check it."
        except Exception as exc:
            _failed("open child page", exc)
            profile, problem = st.session_state.get("_try_child"), "Otis can't open your page just now. Please try again in a few minutes."
        if profile and not safe_to_open():
            profile, problem = None, "Otis is having a rest. Please come back later."
        if profile:
            st.session_state["_try_child"] = st.session_state["student_profile"] = profile
            return profile
        st.session_state.pop("_try_child", None)
        _hero()
        st.info(problem)
        return None
    _hero()
    _message()
    if db is None:
        st.info("This page is having a rest. Please come back in a few minutes.")
        return None
    try:
        if params.get("parent"):
            _parent_page(db, params["parent"])
        elif params.get("notify"):
            _notify_page(db, params["notify"])
        elif st.session_state.get("_try_new"):
            _welcome()
        else:
            _cards((("✍️", "Write or paste", "A story, a report, a letter. Anything your child has written."),
                    ("🦉", "Otis reads it", "He says what works, what to try next and how each skill is growing."),
                    ("✨", "Make it better", "He picks words from your child's own writing and suggests stronger ones.")))
            _invite_form(db)
            coming_soon(db)
    except Exception as exc:
        if type(exc).__name__ in ("RerunException", "StopException"):
            raise
        st.error(_failed("page", exc)[1])
    return None
