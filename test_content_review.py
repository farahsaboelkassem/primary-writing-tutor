"""Checks for the page where new content is approved. Run with: python -m pytest test_content_review.py"""
import copy
import types

import pandas as pd
import pytest

import content_review as cr
import peel_builder
import question_bank
import reading_data
import sentence_powerup
import spelling_arena
import spelling_ducks
import story_dice
import vocabulary_vault
import word_games_common
import writing_madlib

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
    "reading_texts": {'level': 'upper',
         'skill': 'inference',
         'genre': 'fiction',
         'text_type': 'Realistic story',
         'title': 'The Pencil Marks',
         'body': 'Priya ran her finger along the pencil marks on the kitchen door frame. The lowest one said “Priya, age 3”. The highest, from last month, '
                 'reached the top of her head.\n'
                 '\n'
                 'Behind her, the shelves were bare and every footstep echoed. Dad carried the last box out to the van. He came back, looked at the marks '
                 'for a long moment and took a photo of them.\n'
                 '\n'
                 '“Ready?” he asked softly.\n'
                 '\n'
                 '“Nearly,” said Priya. She picked up a pencil, wrote “Goodbye” under the lowest mark and hurried out without looking back.',
         'q1': "What is happening to Priya's family?",
         'q1_type': 'mcq',
         'q1_answer': 'They are moving to a new home.',
         'q1_wrong': ['They are going away for the weekend.', 'They are painting the kitchen.', 'They are having a new door fitted.'],
         'q1_keywords': [],
         'q1_marks': 1,
         'q2': 'Write two clues from the text that show they are leaving for good.',
         'q2_type': 'short',
         'q2_answer': 'The shelves are bare, and Dad carries the last box out to the van.',
         'q2_wrong': [],
         'q2_keywords': ['shelves', 'bare', 'box', 'van', 'goodbye', 'echoed'],
         'q2_marks': 2,
         'q3': 'Why does Dad take a photo of the pencil marks?',
         'q3_type': 'mcq',
         'q3_answer': 'He wants to remember Priya growing up there.',
         'q3_wrong': ['He wants to check that the door is straight.', 'He needs to show a builder what to mend.', 'He is trying out a new camera.'],
         'q3_keywords': [],
         'q3_marks': 1},
    "spelling_lessons": {'level': 'lower',
         'number': 25,
         'grades': 'G2-G3',
         'title': 'Silent Starters: KN and WR',
         'rule_name': 'Silent letters',
         'rule': 'At the start of some words, KN says /n/ and WR says /r/. The K and the W are silent.',
         'tip': "Say it the silly way in your head, like k-nee or w-rite. That helps you remember the letter you can't hear.",
         'examples': ['knee | knee | KN says /n/. The K is silent.', 'knock | knock | KN at the start and CK at the end.',
                      'knife | knife | Silent K at the start, silent E at the end.', 'wrist | wrist | WR says /r/. The W is silent.',
                      'wrong | wrong | WR says /r/. The W is silent.'],
         'exceptions': 'Most words that start with the /n/ or /r/ sound just use N or R, like nest and rabbit.',
         'uk_us': 'The same in the UK and the US.'},
    "spelling_questions": {'lesson_id': 'L2_01', 'word': 'pencil', 'sentence': 'Write your name with a sharp ___.'},
    "phonograms": {'level': 'lower',
         'letters': 'oa',
         'category': 'multi_letter',
         'sounds': ['/ō/'],
         'words': ['boat'],
         'tip': 'Usually found in the middle of a word. It hardly ever comes at the end.'},
    "vault_items": {'level': 'upper',
         'genre': 'Realistic Fiction',
         'type': 'word',
         'term': 'sheepishly',
         'meaning': 'in a shy way, because you know you did something silly',
         'example': 'Omar grinned sheepishly and handed back the wrong coat.'},
    "story_dice_vocab": {'level': 'lower',
         'genre': 'mythology',
         'category': 'setting_relic',
         'word': 'chariot',
         'meaning': 'A fast cart with two wheels, pulled by horses',
         'detail': 'rattling wheels and flying dust',
         'example': 'The golden chariot raced across the sky.'},
    "writing_madlibs": {'level': 'All',
         'genre': 'Fables',
         'title': 'The Parrot Who Took the Praise',
         'topic': "A parrot pretends a friend's song is its own",
         'focus': 'time transitions, strong verbs, a moral',
         'body': '{{Time opener|Long ago|In conclusion/For example}}, a {{Adjective|bright/noisy/proud/colourful/green||describe the parrot}} parrot lived '
                 'beside a small brown wren. Every morning the wren sang, and every morning the animals {{Strong verb|cheered/clapped/danced/gathered||what '
                 'the animals did when they heard the song}}.\n'
                 '\n'
                 '“What a lovely song!” said the monkey. “Who sang it?”\n'
                 '\n'
                 '“I did,” {{Strong verb|boasted/bragged/squawked/lied||a better word than said}} the parrot.\n'
                 '\n'
                 '{{Transition|The next day|Therefore/For instance}}, the animals asked the parrot to sing for them all. The parrot puffed out its chest and '
                 'opened its beak. {{Transition|However|Because/Firstly}}, only a loud squawk came out. Everyone stared. The parrot felt '
                 '{{Feeling|ashamed/embarrassed/foolish/silly||how you feel when a lie is found out}}.\n'
                 '\n'
                 '“The wren is the singer,” it said {{Adverb|quietly/softly/sadly/shyly||how the parrot spoke}}.\n'
                 '\n'
                 "Moral: {{Moral|Never take praise for someone else's work|Never sing in the morning/Never talk to monkeys}}."},
    "spelling_ducks": {'level': 'all',
         'category': 'Homophones',
         'sound': '',
         'sentence': 'Would you like a ___ of cake?',
         'answer': 'piece',
         'wrong': ['peace', 'peice'],
         'hint': "A piece is a part of something. There's a pie in piece. Peace means quiet or no fighting."},
    "game_words": {'level': 'both', 'category': 'Feelings', 'word': 'grateful', 'hint': 'Thankful for something kind', 'difficulty': 2},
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
            keys = key.split(",")
            self.db[self.name] = [r for r in rows if any(r[k] != row[k] for k in keys)] + [row]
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
    assert len(db.get("reading_questions", [])) == (3 if kind == "reading_texts" else 0)
    cr.take_out(db, d)
    assert not db.get("reading_questions") and db[kind] == [] and d["status"] == "rejected"


def test_games_can_read_the_rows():
    rows = {k: cr.KINDS[k]["row"](p, 7) for k, p in ITEMS.items()}
    case = rows["clue_hunter"]
    assert case["inference_options"][case["correct_inference_idx"]] == "The seagull took it." and "crust" in case["sentences"][case["proof_sentence_idx"]]
    assert peel_builder._validate([rows["peel_paragraphs"]], "lower")[1] == []
    assert sentence_powerup._validate([rows["sentence_powerup"]], "lower")[1] == []
    drill = rows["sentence_linking_drills"]
    assert sorted([drill["option_a"], drill["option_b"], drill["option_c"]]) == sorted(["Next,", "However,", "Because"])
    assert question_bank.row_to_question(rows["question_bank"])["correct"] == "coat"
    questions = [reading_data._build_question(q)[0] for q in cr._reading_questions(ITEMS["reading_texts"], 7)]
    assert [q["kind"] for q in questions] == ["mcq", "short", "mcq"] and questions[0]["ans"] in questions[0]["opts"]
    assert spelling_ducks._validate([rows["spelling_ducks"]], "lower")[1] == [] and word_games_common._from_bank_row(rows["game_words"])
    assert vocabulary_vault._row_to_item(rows["vault_items"]) and len(story_dice._clean(pd.DataFrame([rows["story_dice_vocab"]]))) == 1
    words = spelling_arena._practice_rounds(rows["spelling_lessons"], [rows["spelling_questions"]])
    assert [w["word"] for w in words] == ["knee", "knock", "knife", "wrist", "wrong", "pencil"] and "___" in words[-1]["cue"]
    assert len(writing_madlib.prepare(rows["writing_madlibs"]["template"])[1]) >= 6


@pytest.mark.parametrize("kind,change", [
    ("clue_hunter", {"proof": 9}), ("clue_hunter", {"proof": 2}), ("clue_hunter", {"wrong": ["the seagull took it.", "x"]}),
    ("shades_of_meaning", {"sentence": "No gap."}), ("shades_of_meaning", {"answer": "vast"}), ("peel_paragraphs", {"link_weak": ""}),
    ("sentence_powerup", {"template": "{s1} {s2} ran."}), ("sentence_powerup", {"good1": ["Quietly", "Soon,"]}),
    ("sentence_linking_drills", {"type": "rewrite"}), ("sentence_linking_drills", {"lesson": "L9"}), ("question_bank", {"lesson": "nope"}),
    ("reading_texts", {"body": ""}), ("reading_texts", {"q1_wrong": ["one"]}), ("reading_texts", {"q2_keywords": []}), ("reading_texts", {"q3": ""}),
    ("spelling_lessons", {"number": 12}), ("spelling_lessons", {"examples": ["knee", "knock", "knife", "wrist"]}),
    ("spelling_lessons", {"examples": ["knee | ne | a", "b | b | b", "c | c | c", "d | d | d"]}), ("spelling_questions", {"sentence": "My pencil is ___."}),
    ("phonograms", {"words": ["cat"]}), ("vault_items", {"example": "Nothing here."}), ("story_dice_vocab", {"word": "Chariot"}),
    ("writing_madlibs", {"body": "No gaps."}), ("writing_madlibs", {"level": "upper"}), ("spelling_ducks", {"wrong": ["piece", "peice"]}),
    ("game_words", {"hint": "So grateful"}), ("question_bank", {"type": "true_false"}), ("question_bank", {"extra": 1}),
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


@pytest.mark.parametrize("kind", [k for k in cr.KINDS if cr.KINDS[k].get("once")])
def test_never_repeats_or_overwrites_what_is_already_there(kind):
    db = drafts()
    d = next(r for r in db["content_drafts"] if r["kind"] == kind)
    row = cr.KINDS[kind]["row"](cr.tidy(kind, d["payload"])[0], 999)            # the same item, but from somewhere else
    old = {**row, "hint": "the old one", "focus": "the old one", "tip": "the old one", "title": row.get("title", "")}
    if kind == "spelling_lessons":
        old["title"] = "Another lesson with this number"
    db[kind] = [copy.deepcopy(old)]
    assert cr.approve(db, d) and db[kind] == [old] and d["status"] == "pending"


def test_approve_all_takes_what_was_on_the_screen_and_nothing_else():
    db = drafts()
    seen = copy.deepcopy(db["content_drafts"])
    rows = {r["kind"]: r for r in db["content_drafts"]}
    cr.reject(db, rows["clue_hunter"])                                                                # rejected in another window
    assert cr.save_change(db, rows["game_words"], {**rows["game_words"]["payload"], "hint": "New"}) == []   # and changed in another
    rows["phonograms"]["payload"]["words"] = ["cat"]                                                  # one with a problem
    next(r for r in seen if r["kind"] == "phonograms")["payload"]["words"] = ["cat"]
    db["content_drafts"].append({"id": 99, "kind": "phonograms", "payload": {}, "status": "pending"})  # arrived after the page loaded
    done, left = cr.approve_all(db, seen)
    assert done == len(ITEMS) - 3 and [d["kind"] for d, _ in left] == ["phonograms"]
    assert "clue_hunter" not in db and "game_words" not in db and "phonograms" not in db
    assert cr.save_change(db, rows["game_words"], {"word": ""}) and rows["game_words"]["payload"]["hint"] == "New"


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
