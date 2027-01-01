"""Checks for the Try Otis teaser page, with a stand-in database, AI and mail. Run with: python -m pytest test_try_otis.py"""
import json
import re
import time
import types
import uuid

import openai
import pytest
from streamlit.testing.v1 import AppTest

import account_email
import auth_progress
import emailer
import report_delivery
import try_otis as to

CASCADE = ("teaser_children", "training_permission", "student_writing", "student_activity_log")
STORY = ("Yesterday my dragon flew over the sea. We was very happy and the wind was nice. " * 8).strip()


class Query:
    def __init__(self, db, name):
        self.db, self.name, self.tests, self.job, self.row, self.key = db, name, [], "select", None, None

    def __getattr__(self, name):                    # select, order, limit and the rest change nothing here
        return lambda *a, **k: self

    def _set(self, job, row=None, key=None):
        self.job, self.row, self.key = job, row, key
        return self

    def insert(self, row):
        return self._set("insert", row)

    def update(self, row):
        return self._set("update", row)

    def delete(self):
        return self._set("delete")

    def upsert(self, row, on_conflict=""):
        return self._set("upsert", row, on_conflict.split(","))

    def eq(self, k, v):
        self.tests.append(lambda r: r.get(k) == v)
        return self

    def in_(self, k, vs):
        self.tests.append(lambda r: r.get(k) in vs)
        return self

    def execute(self):
        rows = self.db.data.setdefault(self.name, [])
        hit = [r for r in rows if all(t(r) for t in self.tests)]
        if self.job == "update":
            [r.update(self.row) for r in hit]
        elif self.job == "delete":
            self.db.data[self.name] = [r for r in rows if r not in hit]
            if self.name == "student_profiles":
                gone = {r["student_id"] for r in hit}
                for t in CASCADE:
                    self.db.data[t] = [r for r in self.db.data.get(t, []) if r["student_id"] not in gone]
        elif self.job != "select":
            if self.job == "upsert":
                rows[:] = [r for r in rows if any(r.get(k) != self.row.get(k) for k in self.key)]
            rows.append({"id": str(uuid.uuid4()), **self.row})
            hit = [rows[-1]]
        return types.SimpleNamespace(data=[dict(r) for r in hit])


class DB:
    def __init__(self):
        self.data = {}

    def table(self, name):
        return Query(self, name)

    def rpc(self, *a, **k):
        raise RuntimeError("not here")


class AI:
    """Gives every skill a middling mark."""
    asked = []
    judgement = {k: {"band": "middle", "shows": "all", "missing": ""} for k in ("Wc", "Wv", "Wg", "Ws", "Ww")}

    def __init__(self, **_):
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

    def create(self, model, messages, **_):
        AI.asked.append((model, messages[-1]["content"]))
        answer = {"is_writing": True, "inappropriate": False, "wellbeing_concern": False, "strengths": "Your dragon is fun.",
                  "improvements": "Check your verbs.", "wish": "Tell me more about the sea.", "fixes": [],
                  "judgement": self.judgement, "upgrades": []}
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=json.dumps(answer)), finish_reason="stop")])


@pytest.fixture
def world(monkeypatch):
    db, mail = DB(), []
    for k, v in {to.SWITCH: "1", "SMTP_HOST": "h", "SMTP_USER": "u", "SMTP_PASSWORD": "p", "SMTP_FROM": "f@example.com", "APP_URL": "https://app.example",
                 "REPORT_LINK_SECRET": "test-secret", "SAFEGUARDING_EMAIL": "owner@example.com", "TEASER_INVITE_CODE": "dragon-club",
                 "OPENROUTER_API_KEY": "k", "GROQ_API_KEY": "g"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(auth_progress, "get_supabase_client", lambda: db)
    monkeypatch.setattr(emailer, "send_email", lambda to, subject, html, text, attachments=None: mail.append((to, subject, text)))
    monkeypatch.setattr(openai, "OpenAI", AI)
    to._wrong.clear(), to._notified.clear(), account_email._last_sent().clear(), AI.asked.clear()
    return db, mail


def page(**params):
    at = AppTest.from_file("teaser_app.py", default_timeout=60)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, at.exception
    return at


def press(at, label):
    next(b for b in at.button if label in b.label).click()
    at.run()
    assert not at.exception, at.exception
    return at


def shown(at):
    return " ".join(str(e.value) for kind in (at.markdown, at.info, at.success, at.error, at.warning) for e in kind)


def child(db, training=True):
    sid = to.add_child(db, email="mum@example.com", nickname="Zebby", band="Grades 3-4", training=training, notify=False)
    return sid, report_delivery.sign("try-child", sid)


def test_whole_sign_up(world):
    db, mail = world
    at = page()
    assert "More coming soon" in shown(at)
    at.text_input[0].set_value("wrong-code")
    assert "isn't right" in shown(press(at, "Continue"))
    at.text_input[0].set_value("Dragon-Club")
    press(at, "Continue")
    at.text_input[0].set_value("Mum@Example.com")
    at.text_input[1].set_value("Star Writer")
    at.selectbox[0].set_value("Grades 1-2")
    assert not any(c.value for c in at.checkbox)                # nothing is agreed in advance
    assert "tick the first box" in shown(press(at, "Email me a code")) and not mail
    at.checkbox[0].check()
    press(at, "Email me a code")
    assert not db.data.get("student_profiles")                  # nothing is saved before the email is confirmed
    at.text_input[0].set_value(re.search(r"\d{6}", mail[0][2]).group())
    press(at, "Finish")
    [row] = db.data["teaser_children"]
    assert row["parent_email"] == "mum@example.com" and row["training_consent"] is False
    assert db.data["training_permission"][0]["allowed"] is False and not db.data.get("launch_notify")
    assert "child=try-" in mail[1][2] and "parent=try-" in mail[1][2]
    press(at, "Hand over")
    assert any("Mark My Writing" in b.label for b in at.button) and at.session_state["age_band"] == "Grades 1-2"


@pytest.mark.parametrize("training", [True, False])
def test_marking(world, monkeypatch, training):
    db, _ = world
    monkeypatch.setenv("TEASER_DAILY_MARKS", "1")
    sid, token = child(db, training)
    at = page(child=token)
    assert not at.sidebar.button and not any("Snap" in e.label for e in at.expander)
    at.text_area[0].set_value(STORY)
    press(at, "Mark My Writing")
    assert "Your dragon is fun." in shown(at) and "stronger" in shown(at)
    assert not any("look again" in b.label or "Add" in b.label for b in at.button)
    assert all(m != "openrouter/free" and m.endswith(":free") for m, _ in AI.asked)
    assert not any("Zebby" in text or "mum@" in text for _, text in AI.asked)
    assert len(db.data.get("student_writing", [])) == (1 if training else 0) and not db.data.get("student_writing_book")
    assert all(not r["details"].get("feedback") for r in db.data["student_activity_log"])
    asked = len(AI.asked)
    at.text_area[0].set_value(STORY + " The end.")
    assert "all Otis can mark for you today" in shown(press(at, "Mark My Writing")) and len(AI.asked) == asked
    assert "The end." in page(child=token).text_area[0].value      # a refresh keeps the writing


def test_worry_reaches_the_owner_with_the_parents_email(world, monkeypatch):
    db, mail = world
    monkeypatch.setenv("TEASER_DAILY_MARKS", "0")       # still checked when today's marks are used up
    _, token = child(db)
    at = page(child=token)
    at.text_area[0].set_value("I don't feel safe at home.")
    press(at, "Mark My Writing")
    for _ in range(50):                 # the alert is sent in the background
        if mail:
            break
        time.sleep(0.1)
    assert mail[0][0] == "owner@example.com" and "mum@example.com" in mail[0][2] and "feel safe at home" not in mail[0][2]
    assert not AI.asked and not db.data.get("student_writing")


def test_shut_without_alerts_or_code(world, monkeypatch):
    db, _ = world
    _, token = child(db)
    monkeypatch.setenv("TEASER_INVITE_CODE", "short")
    assert "aren't open yet" in shown(page())
    monkeypatch.setenv("TEASER_INVITE_CODE", "dragon-club")
    monkeypatch.delenv("SAFEGUARDING_EMAIL")
    assert "aren't open yet" in shown(page()) and not page(child=token).text_area


def test_places_run_out(world, monkeypatch):
    child(world[0])
    monkeypatch.setenv("TEASER_MAX_CHILDREN", "1")
    at = page()
    at.text_input[0].set_value("dragon-club")
    assert "places are taken" in shown(press(at, "Continue"))


def test_wrong_codes_lock():
    to._wrong.clear()
    assert [to.check_invite("x", now=1000) for _ in range(to.MAX_WRONG)][-1] == "wrong"
    assert to.check_invite("x", now=1001) == "locked" and to.check_invite("x", now=1001 + to.WRONG_WINDOW) == "wrong"


def test_parent_page(world):
    db, _ = world
    sid, token = child(db)
    db.data["student_writing"] = [{"student_id": sid, "body": "x"}]
    db.data["student_drafts"] = [{"student_id": sid, "data": {}}]
    at = page(parent=report_delivery.sign("try-parent", sid))
    at.checkbox[0].uncheck()
    at.checkbox[1].check()
    press(at, "Save my choices")
    assert not db.data["student_writing"] and not db.data["training_permission"][0]["allowed"]
    assert db.data["launch_notify"][0]["confirmed_at"]
    assert "isn't valid" in shown(page(parent=token))                # the child's link can't open it
    at.checkbox[2].check().run()
    press(at, "Delete")
    assert not any(db.data[t] for t in ("student_profiles", "teaser_children", "student_drafts", "launch_notify", "training_permission"))
    assert not page(child=token).text_area


def test_launch_list(world):
    db, mail = world
    at = page()
    for _ in range(2):
        at.text_input[-1].set_value("dad@example.com")
        assert "check your inbox" in shown(press(at, "Tell me when"))
    assert len(mail) == 1 and len(db.data["launch_notify"]) == 1 and not db.data["launch_notify"][0]["confirmed_at"]
    token = re.search(r"notify=(\S+)", mail[0][2]).group(1)
    page(notify=token)
    assert not db.data["launch_notify"][0]["confirmed_at"]            # opening the link isn't enough
    press(page(notify=token), "Yes, tell me")
    assert db.data["launch_notify"][0]["confirmed_at"]
    press(page(notify=token), "No, take me off")
    assert not db.data["launch_notify"]


def test_main_app_never_shows_the_teaser(world, monkeypatch):
    _, token = child(world[0])
    monkeypatch.delenv(to.SWITCH)
    at = AppTest.from_file("app.py", default_timeout=60)
    at.query_params.update({"page": "try-otis", "child": token})
    at.run()
    assert not at.exception and any(b.label == "Sign in" for b in at.button) and not at.text_area


@pytest.mark.parametrize("params", [{"page": "check-marks"}, {"reset": "x"}, {"confirm": "x"}, {"unsub": "x"}, {"s": "x"}])
def test_nothing_else_opens_from_the_teaser(world, monkeypatch, params):
    monkeypatch.setenv("CHECK_MARKS_PASSCODE", "correct-horse-battery")
    monkeypatch.setenv("DEV_SKIP_LOGIN", "1")
    at = page(**params)
    assert "More coming soon" in shown(at) and not at.sidebar.button
    assert not any(b.label in ("Sign in", "Open") for b in at.button)
