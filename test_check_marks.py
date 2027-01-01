"""Checks for the page where the owner checks Otis's marks. Run with: python -m pytest test_check_marks.py"""
import types

import pytest

import check_marks as cm

BODY = "Yesterday Sara and Omar went to the park. we was happy."


class Query:
    def __init__(self, db, name):
        self.db, self.name, self.tests, self.row, self.span = db, name, [], None, None

    def select(self, *_):
        return self

    def order(self, *_):
        return self

    def eq(self, k, v):
        self.tests.append(lambda r: r.get(k) == v)
        return self

    def in_(self, k, vs):
        self.tests.append(lambda r: r.get(k) in vs)
        return self

    def range(self, a, b):
        self.span = (a, b)
        return self

    def upsert(self, row, on_conflict):
        self.row, self.key = row, on_conflict
        return self

    def execute(self):
        if self.row is not None:
            kept = [r for r in self.db.data.get(self.name, []) if r[self.key] != self.row[self.key]]
            self.db.data[self.name] = kept + [self.row]
            return types.SimpleNamespace(data=[self.row])
        rows = self.db.pieces() if self.name == "training_pieces" else self.db.data.get(self.name, [])
        rows = [r for r in rows if all(t(r) for t in self.tests)]
        return types.SimpleNamespace(data=rows[self.span[0]:self.span[1] + 1] if self.span else rows)


class DB:
    def __init__(self):
        marks = {"content_score": 3, "vocabulary_score": 2, "grammar_score": 4, "structure_score": 4, "spelling_score": 2}
        self.data = {
            "student_profiles": [{"student_id": "a", "display_name": "Sara", "grade_level": ""}, {"student_id": "b", "display_name": "Adam", "grade_level": ""}],
            "student_writing": [{"id": n, "student_id": sid, "source": "marking_arena", "title": "Park", "genre": "Fiction", "subgenre": "Adventure",
                                 "age_band": "Grades 3-4", "word_count": 11, "body": BODY, "feedback": {"wish": "w"}, **marks,
                                 "mistakes": [{"type": "subject-verb agreement", "wrote": "we was", "better": "we were", "why": "x"}]}
                                for n, sid in ((1, "a"), (2, "b"))],
        }

    def table(self, name):
        return Query(self, name)

    def pieces(self):                     # the same rule as the training_pieces view
        ok = {r["student_id"] for r in self.data.get("training_permission", []) if r["allowed"]}
        checks = {c["writing_id"]: c for c in self.data.get("writing_checks", []) if c["verdict"] != "not used"}
        return [{**w, **checks[w["id"]], "display_name": "Sara"} for w in self.data["student_writing"] if w["id"] in checks and w["student_id"] in ok]


@pytest.fixture(autouse=True)
def passcode(monkeypatch):
    cm._tries.clear()
    monkeypatch.setenv("CHECK_MARKS_PASSCODE", "correct-horse-battery")


def test_passcode_locks_after_five_wrong_tries():
    assert [cm.try_passcode("nope", now=100) for _ in range(5)] == ["wrong"] * 5
    assert cm.try_passcode("correct-horse-battery", now=101) == "locked"
    assert cm.try_passcode("correct-horse-battery", now=101 + cm.LOCK_SECONDS) == "ok"


@pytest.mark.parametrize("code", ["", "short"])
def test_no_page_without_a_long_passcode(monkeypatch, code):
    monkeypatch.setenv("CHECK_MARKS_PASSCODE", code)
    assert cm.try_passcode(code) == "off"


def test_nothing_shows_without_permission():
    db = DB()
    assert cm.waiting(db) == []
    cm.set_permission(db, "a", True)
    assert [p["id"] for p in cm.waiting(db)] == [1]


def test_checks_and_examples():
    db = DB()
    cm.set_permission(db, "a", True)
    piece = cm.waiting(db)[0]
    marks = {"Wc": 3, "Wv": 2, "Wg": 4, "Ws": 4, "Ww": 2}
    fixes, missing = cm.clean_rows(piece["mistakes"] + [{"wrote": "not there", "better": "x"}], BODY)
    assert missing == ["not there"] and len(fixes) == 1
    assert cm.save_check(db, piece, marks, fixes, "Omar") == "agreed"
    assert cm.save_check(db, piece, {**marks, "Wg": 3}, fixes, "Omar") == "corrected"
    assert cm.waiting(db) == []
    [ex] = cm.training_examples(db)
    assert ex["text"].startswith("Yesterday [name] and [name] went") and "student_id" not in ex and ex["marks"]["Wg"] == 3
    assert cm.agreement([ex])["Wg"] == 0 and cm.agreement([ex])["Wc"] == 100
    cm.set_permission(db, "a", False)
    assert cm.training_examples(db) == []
    cm.set_permission(db, "a", True)
    assert cm.save_check(db, piece, marks, fixes, use=False) == "not used" and cm.training_examples(db) == []
