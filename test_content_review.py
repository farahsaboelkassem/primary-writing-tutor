"""Checks for the page where new content is approved. Run with: python -m pytest test_content_review.py"""
import copy
import types

import pytest

import content_review as cr
import peel_builder
import question_bank
import sentence_powerup

ITEMS = {
    "clue_hunter": {
        "level": "lower", "title": "The Missing Sandwich", "mystery": "character_action",
        "sentences": ["Amina left her cheese sandwich on the garden table.", "Her brother Yusuf was kicking a ball by the gate.",
                      "When she came back, the plate was empty.", "A seagull sat on the fence with a crust in its beak."],
        "question": "Who took the sandwich?", "answer": "The seagull took it.", "wrong": ["Yusuf ate it.", "Amina forgot to make it."],
        "proof": 4, "red_herring": 2, "explanation": "The crust in the seagull's beak gives it away. Yusuf was nearby, but nothing links him to the sandwich."},
    "shades_of_meaning": {
        "level": "lower", "theme": "size", "base_word": "big", "words": ["big", "large", "huge", "gigantic"],
        "sentence": "The ____ whale was longer than three buses.", "answer": "gigantic", "wrong": ["small", "tiny", "little"],
        "explanation": "Longer than three buses is as big as it gets, so we need the strongest word."},
    "peel_paragraphs": {
        "level": "lower", "title": "Why We Should Plant Trees", "purpose": "opinion_paragraph", "point": "Every school should plant trees.",
        "evidence": "For example, a leafy tree can shade a whole bench on a hot day.", "explanation": "Shade keeps children cool, so they can play outside for longer.",
        "link": "That is why trees make a school a better place to be.", "point_weak": "Trees are nice.", "evidence_weak": "I like trees a lot.",
        "explanation_weak": "A tree is a tall plant.", "link_weak": "My bike is red.", "tip": "Ask yourself: does my explanation say why it matters?"},
    "sentence_powerup": {
        "level": "lower", "template": "{s1} {s2} {s3} over the garden wall.", "good1": ["Without a sound,", "Early that morning,"], "plain1": "Then",
        "good2": ["the sleek black cat", "the nervous little squirrel"], "plain2": "the animal", "good3": ["leapt", "scrambled"], "plain3": "went",
        "tip": "Leapt shows a big jump in just one word."},
    "sentence_linking_drills": {
        "lesson": "L4", "type": "chip", "tip": "Time words show the order things happen.", "question": "Choose the best bridge word:",
        "context": "First, wash the rice. ______ put it in the pot.", "answer": "Next,", "wrong": ["However,", "Because"], "must_use": [], "not_start": [],
        "explanation": "Next tells us what to do after washing the rice."},
    "question_bank": {
        "lesson": "k1_rhyme", "type": "multiple_choice", "skill": "spot", "question": "Which word rhymes with **boat**?", "answer": "coat", "wrong": ["boot", "bat"],
        "also_right": [], "explanation": "Boat and coat end with the same sound.", "difficulty": 1, "capitals_count": False},
}


class Query:
    def __init__(self, db, name):
        self.db, self.name, self.tests, self.act = db, name, [], ("select", None, None)

    def select(self, *_): return self
    def order(self, *_, **__): return self
    def range(self, *_): return self
    def update(self, row): self.act = ("update", row, None); return self
    def upsert(self, row, on_conflict): self.act = ("upsert", row, on_conflict); return self
    def delete(self): self.act = ("delete", None, None); return self
    def eq(self, k, v): self.tests.append(lambda r: r.get(k) == v); return self

    def execute(self):
        rows, (act, row, key) = self.db.setdefault(self.name, []), self.act
        hit = [r for r in rows if all(t(r) for t in self.tests)]
        if act == "update":
            [r.update(row) for r in hit]
        elif act == "delete":
            self.db[self.name] = [r for r in rows if r not in hit]
        elif act == "upsert":
            self.db[self.name] = [r for r in rows if r[key] != row[key]] + [row]
        return types.SimpleNamespace(data=copy.deepcopy(hit))


class DB(dict):
    def table(self, name): return Query(self, name)


def drafts():
    return DB(content_drafts=[{"id": n, "kind": k, "payload": copy.deepcopy(p), "status": "pending"} for n, (k, p) in enumerate(ITEMS.items(), 1)])


@pytest.mark.parametrize("kind", list(cr.KINDS))
def test_approve_then_take_out(kind):
    db = drafts()
    d = next(r for r in db["content_drafts"] if r["kind"] == kind)
    assert cr.approve(db, d) == [] and cr.approve(db, d) == []          # twice: a retry must not add a second copy
    assert len(db[kind]) == 1 and d["status"] == "approved"
    cr.take_out(db, d)
    assert db[kind] == [] and d["status"] == "rejected"


def test_games_can_read_the_rows():
    rows = {k: cr.KINDS[k]["row"](p, 7) for k, p in ITEMS.items()}
    case = rows["clue_hunter"]
    assert case["inference_options"][case["correct_inference_idx"]] == "The seagull took it." and "crust" in case["sentences"][case["proof_sentence_idx"]]
    assert peel_builder._validate([rows["peel_paragraphs"]], "lower")[1] == []
    assert sentence_powerup._validate([rows["sentence_powerup"]], "lower")[1] == []
    drill = rows["sentence_linking_drills"]
    assert sorted([drill["option_a"], drill["option_b"], drill["option_c"]]) == sorted(["Next,", "However,", "Because"])
    assert question_bank.row_to_question(rows["question_bank"])["correct"] == "coat"


@pytest.mark.parametrize("kind,change", [
    ("clue_hunter", {"proof": 9}), ("clue_hunter", {"proof": 2}), ("clue_hunter", {"wrong": ["the seagull took it.", "x"]}),
    ("shades_of_meaning", {"sentence": "No gap."}), ("shades_of_meaning", {"answer": "vast"}), ("peel_paragraphs", {"link_weak": ""}),
    ("sentence_powerup", {"template": "{s1} {s2} ran."}), ("sentence_powerup", {"good1": ["Quietly", "Soon,"]}),
    ("sentence_linking_drills", {"type": "rewrite"}), ("sentence_linking_drills", {"lesson": "L9"}), ("question_bank", {"lesson": "nope"}),
    ("question_bank", {"type": "true_false"}), ("question_bank", {"extra": 1}),
])
def test_bad_items_are_never_published(kind, change):
    db = drafts()
    d = next(r for r in db["content_drafts"] if r["kind"] == kind)
    assert cr.approve(db, d, {**d["payload"], **change}) and kind not in db and d["status"] == "pending"


def test_power_up_never_overwrites_a_sentence_already_there():
    db = drafts()
    d = next(r for r in db["content_drafts"] if r["kind"] == "sentence_powerup")
    db["sentence_powerup"] = [{"template": d["payload"]["template"], "tip": "the old one"}]
    assert cr.approve(db, d) and db["sentence_powerup"][0]["tip"] == "the old one"


def test_batch():
    batch = [{"kind": k, "payload": p} for k, p in ITEMS.items()]
    sql, problems = cr.batch_sql(batch)
    assert problems == [] and "seagull''s beak" in sql and "on conflict" in sql
    assert cr.batch_sql(batch + batch[:1])[1] and cr.batch_sql([{"kind": "nope"}])[1]


def test_never_opens_from_the_teaser_app(monkeypatch):
    monkeypatch.setattr(cr.st, "query_params", {"page": cr.PAGE})
    monkeypatch.delenv("OTIS_TEASER_ONLY", raising=False)
    assert cr.wanted()
    monkeypatch.setenv("OTIS_TEASER_ONLY", "1")
    assert not cr.wanted()
