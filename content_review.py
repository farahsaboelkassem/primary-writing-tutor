"""A private page where the app's owner approves new content before any child can see it.

Open it by adding ?page=new-content to the app's address. It uses the same passcode as the checking page
(CHECK_MARKS_PASSCODE). New items wait in the content_drafts table (content_setup.sql). Approving one copies it into the
table the app reads, so it shows up within about 10 minutes. content_brief.md has the rules for writing new items.

Checking a batch before it is added:   python content_review.py items.json > insert.sql
items.json is a list of {"kind": ..., "payload": {...}}. Problems are printed and nothing is written until they are fixed.
"""
import json
import os
import random
import re
import sys
from datetime import datetime, timezone

import streamlit as st

import check_marks
import question_bank
import reading_data
import sentence_powerup
import spelling_ducks
import writing_madlib
from lesson_catalog import lesson_index
from reading_content import SKILL_BY_ID
from sentence_linking_arena import _deterministic_rewrite_check

PAGE = "new-content"
APPROVED_SHOWN = 100       # the newest ones
LEVELS = {"lower": "Younger (Grades 1-4)", "upper": "Older (Grades 3-6)"}     # Grades 3-4 see both, see stages.py
LABELS = {**LEVELS, "both": "Everyone", "all": "Everyone", "All": "Everyone", "setting_relic": "Place or object", "scifi": "Science fiction",
          "mcq": "Pick an answer", "short": "Type an answer", "chip": "Pick a word"}
STORY_GENRES = ("Adventure", "Fantasy", "Realistic Fiction", "Fables", "Myths and Legends", "Traditional Tales / Fairy Tales", "Science Fiction",
                "Texts with Dilemmas")
FACT_GENRES = ("Instructional Writing", "Non-chronological Report", "Explanatory", "News Report", "Diary", "Friendly Letter", "Formal Letter",
               "Personal Recount", "Biography", "Autobiography", "Persuasive Writing", "Discussion (Balanced Argument)", "Opinion Piece")
VAULT_GENRES = ("General", "Adventure", "Fantasy", "Realistic Fiction", "Science Fiction", "Describing a Setting", "Describing a Character",
                "Writing Dialogue", "News Report", "Persuasive Writing", "Discussion (Balanced Argument)", "Instructional Writing",
                "Non-chronological Report")
DUCK_SOUND, DUCK_HOMOPHONES = "Sound spellings", "Homophones"
SLOTS = (("Opener", "An opener tells the reader when, where or how before the main action starts."),
         ("Describing words", "Detail words help the reader see exactly who or what is in the sentence."),
         ("Action word", "A strong verb shows how something moved or sounded, so one word does the work of many."))
GYM = {
    "L1": ("LP", "Sentence Openers", "Ditching He / It / Name Starters"), "L2": ("LP", "Sentence Openers", "Time & Place Opener Chips"),
    "L3": ("UP", "Sentence Openers", "Fronted Clauses & -ing Openers"), "L4": ("LP", "Linking Ideas", "Time-Order & Echo-Word Bridges"),
    "L5": ("LP", "Linking Ideas", "Staying on One Topic"), "L6": ("UP", "Linking Ideas", "Purpose Connectors (Contrast vs. Result)"),
    "L7": ("UP", "Linking Ideas", "Lexical Bridges & Paragraph Cohesion"),
}


def _code(level, lower):
    return lower if level == "lower" else "5" + lower[1:]


def _same(a, b):
    return " ".join(str(a).split()).casefold() == " ".join(str(b).split()).casefold()


def _repeats(words):
    return len({" ".join(w.split()).casefold() for w in words}) < len(words)


# ------------------------------------------------------------------
# Each kind: the row the app's table needs, and what can be wrong with an item
# ------------------------------------------------------------------
def _clue_row(p, n):
    return {"item_code": f"CLU_W{n}", "grade_band": p["level"], "case_title": p["title"], "mystery_type": p["mystery"],
            "sentences": [f"{i}. {s}" for i, s in enumerate(p["sentences"], 1)], "question": p["question"],
            "inference_options": [p["answer"], *p["wrong"]], "correct_inference_idx": 0, "proof_sentence_idx": p["proof"] - 1,
            "red_herring_idx": p["red_herring"] - 1, "otis_debrief": p["explanation"], "cambridge_code": _code(p["level"], "3Ri.03")}


def _clue_problems(p):
    n = len(p["sentences"])
    if not 4 <= n <= 6:
        yield "A case needs 4 to 6 sentences."
    if len(p["wrong"]) != 2 or _repeats([p["answer"], *p["wrong"]]):
        yield "It needs 2 wrong answers, all different from the right one."
    if not (1 <= p["proof"] <= n and 1 <= p["red_herring"] <= n) or p["proof"] == p["red_herring"]:
        yield "The proof and the red herring must be two different sentences in the case."


def _shades_row(p, n):
    return {"item_code": f"SOM_W{n}", "grade_band": p["level"], "category": p["theme"], "base_word": p["base_word"], "cline_ordered": p["words"],
            "context_sentence": p["sentence"], "target_word": p["answer"], "distractors": p["wrong"], "explanation": p["explanation"],
            "cambridge_code": _code(p["level"], "3Rv.03")}


def _shades_problems(p):
    if not 4 <= len(p["words"]) <= 5 or _repeats(p["words"]):
        yield "It needs 4 or 5 different words, mildest first."
    if p["base_word"] not in p["words"] or p["answer"] not in p["words"]:
        yield "The base word and the answer must both be in the list of words."
    if p["sentence"].count("____") != 1:
        yield "The sentence needs one gap, written as ____."
    if len(p["wrong"]) != 3 or _repeats([p["answer"], *p["wrong"]]):
        yield "It needs 3 wrong answers, all different from the right one."


def _peel_row(p, n):
    return {"item_code": f"PEEL_W{n}", "grade_band": p["level"], "topic_title": p["title"], "writing_purpose": p["purpose"],
            **{f"{k}_text": p[k] for k in ("point", "evidence", "explanation", "link")},
            **{f"{k}_weak": p[f"{k}_weak"] for k in ("point", "evidence", "explanation", "link")},
            "otis_tip": p["tip"], "cambridge_code": _code(p["level"], "3Ws.03")}


def _peel_problems(p):
    if _repeats([p[k + w] for k in ("point", "evidence", "explanation", "link") for w in ("", "_weak")]):
        yield "All eight sentences must be different."


def _power_row(p, _n):
    row = {"level": p["level"], "template": p["template"], "tip": p["tip"], "active": True}
    for i, (name, why) in enumerate(SLOTS, 1):
        row |= {f"slot{i}_name": name, f"slot{i}_why": why, f"slot{i}_plain": p[f"plain{i}"],
                f"slot{i}_good1": p[f"good{i}"][0], f"slot{i}_good2": p[f"good{i}"][1]}
    return row


def _power_problems(p):
    if any(len(p[f"good{i}"]) != 2 or _repeats([*p[f"good{i}"], p[f"plain{i}"]]) for i in (1, 2, 3)):
        yield "Each part needs 2 strong choices and a plain one, all different."
    elif not sentence_powerup._validate([_power_row(p, 0)], None)[0]:
        yield "The sentence frame needs {s1}, {s2} and {s3}."
    elif not all(g.endswith(",") for g in p["good1"]):
        yield "Each strong opener must end with a comma."


def _gym_row(p, n):
    level, skill, title = GYM[p["lesson"]]
    choices = [p["answer"], *p["wrong"]] if p["type"] != "rewrite" else ["", "", ""]
    random.Random(n).shuffle(choices)                        # the gym shows them in this order, so the answer must move about
    return {"drill_id": f"GYM-{p['lesson']}-W{n}", "level": level, "skill_category": skill, "lesson_code": p["lesson"], "lesson_title": title,
            "rule_tip": p["tip"], "drill_type": p["type"], "prompt_text": p["question"], "context_snippet": p["context"],
            **dict(zip(("option_a", "option_b", "option_c"), choices)), "correct_answer": p["answer"],
            "forbidden_starters": "|".join(p["not_start"]), "required_keywords": "|".join(p["must_use"]), "explanation": p["explanation"]}


def _gym_problems(p):
    if p["type"] != "rewrite":
        if len(p["wrong"]) != 2 or _repeats([p["answer"], *p["wrong"]]):
            yield "It needs 2 wrong answers, all different from the right one."
        return
    if not p["must_use"]:
        yield "A rewrite needs the words a child can use, or any sentence would pass."
    rules = {"forbidden_starters": [w.lower() for w in p["not_start"]], "required_keywords": [w.lower() for w in p["must_use"]]}
    ok, why = _deterministic_rewrite_check(p["answer"], rules)
    if not ok:
        yield f"The sample answer fails the app's own check: {why}"


def _question_row(p, n):
    tf = p["type"] == "true_false"
    return {"question_code": f"{p['lesson']}-w{n}", "lesson_id": p["lesson"], "question_type": p["type"], "skill_kind": p["skill"],
            "question": p["question"], "correct_answer": p["answer"], "wrong_answers": [{"True": "False"}.get(p["answer"], "True")] if tf else p["wrong"],
            "accepted_answers": p["also_right"], "explanation": p["explanation"], "difficulty": p["difficulty"],
            "case_sensitive": p["capitals_count"], "active": True}


def _question_problems(p):
    if p["lesson"] not in lesson_index():
        yield f"There is no lesson called {p['lesson']}."
    if p["type"] == "multiple_choice" and (len(p["wrong"]) < 2 or _repeats([p["answer"], *p["wrong"]])):
        yield "It needs 2 or more wrong answers, all different from the right one."
    if p["type"] == "true_false" and p["answer"] not in ("True", "False"):
        yield "The answer must be True or False."
    if p["difficulty"] not in (1, 2, 3):
        yield "Difficulty must be 1, 2 or 3."
    if question_bank.row_to_question(_question_row(p, 0)) is None:
        yield "The app can't read this question."


def _reading_row(p, n):
    return {"text_id": f"p-{p['skill']}-{p['level']}-w{n}", "use": "practice", "skill_id": p["skill"], "band": p["level"], "title": p["title"],
            "genre": p["genre"], "subgenre": p["text_type"], "body": p["body"], "active": True}


def _reading_questions(p, n):
    """The text's three questions, as rows for reading_questions."""
    rows, text_id = [], _reading_row(p, n)["text_id"]
    for i in (1, 2, 3):
        pick = p[f"q{i}_type"] == "mcq"
        options = [p[f"q{i}_answer"], *p[f"q{i}_wrong"]] if pick else []
        random.Random(n * 10 + i).shuffle(options)           # the app shows them in this order
        rows.append({"question_id": f"{text_id}-q{i}", "text_id": text_id, "position": i, "skill_id": p["skill"], "question_type": p[f"q{i}_type"],
                     "question": p[f"q{i}"], "marks": p[f"q{i}_marks"], "level": i, "options": options, "answer": p[f"q{i}_answer"],
                     "accept_keywords": [] if pick else p[f"q{i}_keywords"], "active": True})
    return rows


def _reading_problems(p):
    if _repeats([p["q1"], p["q2"], p["q3"]]):
        yield "The three questions must be different."
    for i, row in enumerate(_reading_questions(p, 0), 1):
        answer, wrong, words = p[f"q{i}_answer"], p[f"q{i}_wrong"], p[f"q{i}_keywords"]
        if p[f"q{i}_type"] == "mcq" and (len(wrong) != 3 or _repeats([answer, *wrong])):
            yield f"Question {i} needs 3 wrong answers, all different from the right one."
        if p[f"q{i}_type"] == "short" and not (words and any(w.casefold() in answer.casefold() for w in words)):
            yield f"Question {i} needs key words, and the right answer must use at least one of them."
        if p[f"q{i}_marks"] not in (1, 2):
            yield f"Question {i} must be worth 1 or 2 marks."
        if reading_data._build_question(row)[0] is None:
            yield f"The app can't read question {i}."


def _examples(p):
    """Each example is written as: word | syl-la-bles | clue"""
    return [dict(zip(("word", "syllables", "cue"), (x.strip() for x in e.split("|")))) for e in p["examples"]]


def _lesson_row(p, _n):
    return {"lesson_id": f"W_L{p['number']}", "lesson_number": p["number"], "rule_codes": [p["rule_name"]], "grade_band": p["level"],
            "target_grade": p["grades"], "title": p["title"], "rule_statement": p["rule"], "otis_tip": p["tip"], "say_to_spell_examples": _examples(p),
            "exceptions_note": p["exceptions"] or None, "dialect_note": p["uk_us"] or None, "sort_order": p["number"]}


def _lesson_problems(p):
    if p["number"] < 25:
        yield "Lessons 1 to 24 are already in the app. Use the next free number."
    if not 4 <= len(p["examples"]) <= 6 or any(len(e) != 3 or not all(e.values()) for e in _examples(p)):
        yield "It needs 4 to 6 words, each written as: word | syl-la-bles | clue."
    else:
        if _repeats([e["word"] for e in _examples(p)]):
            yield "The words must all be different."
        for e in _examples(p):
            if re.sub("[^a-z]", "", e["syllables"].casefold()) != re.sub("[^a-z]", "", e["word"].casefold()):
                yield f"The chunks don't spell {e['word']}."


def _spelling_word_row(p, n):
    return {"question_id": f"W_Q{n}", "lesson_id": p["lesson_id"], "question_type": "fill_blank", "prompt": p["sentence"], "options": [],
            "correct_answer": p["word"], "xp_value": 5}


def _spelling_word_problems(p):
    if not re.fullmatch(r"[A-Za-z]+(['’-][A-Za-z]+)*", p["word"]):
        yield "It must be one word."
    if p["sentence"].count("___") != 1 or p["word"].casefold() in re.findall(r"[a-z'’-]+", p["sentence"].casefold()):
        yield "The sentence needs one gap, written as ___, and can't show the word."


def _phonogram_row(p, n):
    return {"phonogram_id": f"PH_W{n}", "symbol": p["letters"], "category": p["category"], "sounds": p["sounds"], "sample_words": p["words"],
            "spelling_aid": p["tip"], "grade_band": p["level"], "sort_order": 1000 + n}


def _phonogram_problems(p):
    if p["letters"] != p["letters"].lower() or not p["letters"].isalpha():
        yield "The letters must be lower case, with nothing else."
    if len(p["sounds"]) != len(p["words"]):
        yield "Each sound needs one example word, in the same order."
    if not all(re.fullmatch(r"/[^/]+/", s) for s in p["sounds"]):
        yield "Write each sound between slashes, like /sh/."
    if not all(p["letters"] in w.lower() for w in p["words"]):
        yield "Every example word must contain the letters."


def _vault_row(p, n):
    return {"item_code": f"W{n}", "item_type": p["type"], "genre": p["genre"], "level": p["level"], "term": p["term"], "meaning": p["meaning"],
            "example_sentence": p["example"], "active": True}


def _vault_problems(p):
    if p["term"].rstrip(",:").casefold() not in p["example"].casefold():
        yield "The example must use the word or phrase exactly."


def _dice_row(p, n):
    return {"id": f"vocab_w{n}", "word": p["word"], "genre": p["genre"], "category": p["category"], "band": p["level"], "definition": p["meaning"],
            "sensory_detail": p["detail"], "example_sentence": p["example"], "active": True}


def _dice_problems(p):
    if p["word"] != p["word"].lower():
        yield "The word must be in lower case."
    if p["word"][:-1] not in p["example"].casefold():       # lets "glide" match "gliding"
        yield "The example must use the word."


def _madlib_row(p, _n):
    return {"world": "Fiction" if p["genre"] in STORY_GENRES else "Non-Fiction", "genre": p["genre"], "title": p["title"], "topic": p["topic"],
            "age_band": p["level"], "template": f"# {p['title']}\n\n{p['body']}", "focus": p["focus"], "sort_order": 100, "active": True,
            "intro": "Read the whole model text first. Then fill each numbered gap: pick the best word where there are choices, "
                     "or type a word of your own."}


def _madlib_problems(p):
    text, gaps = writing_madlib.prepare(p["body"])
    if not 6 <= len(gaps) <= 14 or len(gaps) != p["body"].count("{{"):
        yield "It needs 6 to 14 gaps, each written as {{Kind|right answers|wrong answers|hint}}."
    if "{" in text or "}" in text:
        yield "One of the gaps isn't closed properly."
    if p["body"].startswith("# "):
        yield "Leave the title out of the text. The app adds it."
    for i, g in enumerate(gaps, 1):
        if g["mode"] == "choice" and (len(g["options"]) < 2 or _repeats([*g["answers"], *g["options"]])):
            yield f"Gap {i} needs 2 or more wrong answers, all different from the right ones."
        if g["mode"] == "free" and (len(g["answers"]) < 3 or not g["hint"]):
            yield f"Gap {i} is typed, so it needs 3 or more model words and a hint."


def _duck_row(p, _n):
    wrong = [*p["wrong"], None][:3]
    return {"category": p["category"], "level": p["level"], "sound": p["sound"] or None, "sentence": p["sentence"], "answer": p["answer"],
            "wrong1": wrong[0], "wrong2": wrong[1], "wrong3": wrong[2] if len(wrong) > 2 else None, "hint": p["hint"]}


def _duck_problems(p):
    if not 2 <= len(p["wrong"]) <= 3:
        yield "It needs 2 or 3 wrong spellings."
        return
    if _repeats([p["answer"], *p["wrong"]]):
        yield "The answer and the wrong spellings must all be different."
    if p["category"] == DUCK_SOUND and not p["sound"]:
        yield "Say which sound it practises."
    if p["sentence"].count("___") != 1:
        yield "The sentence needs one gap, written as ___."
    elif spelling_ducks._validate([_duck_row(p, 0)], None)[1]:
        yield "The game can't read this one."


def _game_word_row(p, _n):
    return {"word": p["word"], "category": p["category"], "band": p["level"], "level": p["difficulty"], "points": 10 * p["difficulty"], "hint": p["hint"]}


def _game_word_problems(p):
    if p["difficulty"] not in (1, 2, 3):
        yield "Difficulty must be 1, 2 or 3."
    if not re.fullmatch(r"[a-z]+( [a-z]+)*", p["word"]):
        yield "Use lower-case letters only."
    if p["word"] in p["hint"].casefold():
        yield "The hint gives the word away."


# Fields: name -> (label, type). "text", "long" (keeps its paragraphs), "list" (one per line), "number", "yesno", or a tuple of choices. A "?" on the end means it can be empty.
LEVEL = ("Level", tuple(LEVELS))
ANY_LEVEL = ("Level", (*LEVELS, "both"))


def _q_fields(i):
    return {f"q{i}": (f"Question {i}", "text"), f"q{i}_type": (f"Question {i}: how they answer", ("mcq", "short")),
            f"q{i}_answer": (f"Question {i}: right answer", "text"), f"q{i}_wrong": (f"Question {i}: wrong answers, one per line", "list?"),
            f"q{i}_keywords": (f"Question {i}: key words to accept, one per line", "list?"), f"q{i}_marks": (f"Question {i}: marks", "number")}


# "key" is the column (or columns) that tell two rows apart. "once" is what the app must never have two of. "more" adds
# rows to a second table.
KINDS = {
    "clue_hunter": {
        "label": "Clue Hunter", "key": "item_code", "row": _clue_row, "problems": _clue_problems, "same": ("sentences",),
        "fields": {"level": LEVEL, "title": ("Title", "text"), "mystery": ("Kind of mystery", "text"), "sentences": ("The case, one sentence per line", "list"),
                   "question": ("Question", "text"), "answer": ("Right answer", "text"), "wrong": ("Wrong answers, one per line", "list"),
                   "proof": ("Number of the sentence that proves it", "number"), "red_herring": ("Number of the red herring", "number"),
                   "explanation": ("Otis's explanation", "text")}},
    "shades_of_meaning": {
        "label": "Ink Thermometer", "key": "item_code", "row": _shades_row, "problems": _shades_problems, "same": ("words",),
        "fields": {"level": LEVEL, "theme": ("Theme", "text"), "base_word": ("Base word", "text"), "words": ("Words, mildest first, one per line", "list"),
                   "sentence": ("Sentence with a gap (____)", "text"), "answer": ("Right answer", "text"), "wrong": ("Wrong answers, one per line", "list"),
                   "explanation": ("Explanation", "text")}},
    "peel_paragraphs": {
        "label": "PEEL paragraphs", "key": "item_code", "row": _peel_row, "problems": _peel_problems, "same": ("point",),
        "fields": {"level": LEVEL, "title": ("Topic", "text"),
                   "purpose": ("Kind of writing", ("opinion_paragraph", "non_fiction_report", "persuasive_peel", "explanatory_peel")),
                   "point": ("Point", "text"), "evidence": ("Evidence", "text"), "explanation": ("Explanation", "text"), "link": ("Link", "text"),
                   "point_weak": ("Weak point", "text"), "evidence_weak": ("Weak evidence", "text"), "explanation_weak": ("Weak explanation", "text"),
                   "link_weak": ("Weak link", "text"), "tip": ("Otis's tip", "text")}},
    "sentence_powerup": {
        "label": "Power-Up Sentences", "key": "template", "row": _power_row, "problems": _power_problems, "same": ("template",), "once": ("template",),
        "fields": {"level": LEVEL, "template": ("Sentence frame", "text"), "good1": ("Strong openers, one per line", "list"), "plain1": ("Plain opener", "text"),
                   "good2": ("Strong describing words, one per line", "list"), "plain2": ("Plain describing words", "text"),
                   "good3": ("Strong action words, one per line", "list"), "plain3": ("Plain action word", "text"), "tip": ("Otis's tip", "text")}},
    "sentence_linking_drills": {
        "label": "Sentence linking", "key": "drill_id", "row": _gym_row, "problems": _gym_problems, "same": ("question", "context"),
        "fields": {"lesson": ("Gym lesson", tuple(GYM)), "type": ("Kind of drill", ("mcq", "chip", "rewrite")), "tip": ("Rule", "text"),
                   "question": ("Question", "text"), "context": ("Text to work on", "text"), "answer": ("Right answer, or a sample answer", "text"),
                   "wrong": ("Wrong answers, one per line", "list?"), "must_use": ("Rewrite only: it must use one of these, one per line", "list?"),
                   "not_start": ("Rewrite only: it can't start with these, one per line", "list?"), "explanation": ("Explanation", "text")}},
    "question_bank": {
        "label": "Grammar and language questions", "key": "question_code", "row": _question_row, "problems": _question_problems,
        "same": ("lesson", "question", "answer"),
        "fields": {"lesson": ("Lesson", "text"), "type": ("Kind of question", question_bank.QUESTION_TYPES), "skill": ("Skill", ("spot", "use")),
                   "question": ("Question", "text"), "answer": ("Right answer", "text"), "wrong": ("Wrong answers, one per line", "list?"),
                   "also_right": ("Other answers to accept, one per line", "list?"), "explanation": ("Explanation", "text"),
                   "difficulty": ("Difficulty, 1 to 3", "number"), "capitals_count": ("Capitals and full stops matter", "yesno")}},
    "reading_texts": {
        "label": "Reading texts and questions", "key": "text_id", "row": _reading_row, "problems": _reading_problems, "same": ("body",), "once": ("title",),
        "more": ("reading_questions", "question_id", _reading_questions),
        "fields": {"level": LEVEL, "skill": ("Reading skill", tuple(SKILL_BY_ID)), "genre": ("Genre", reading_data.GENRES), "text_type": ("Kind of text", "text"),
                   "title": ("Title", "text"), "body": ("Text", "long"), **_q_fields(1), **_q_fields(2), **_q_fields(3)}},
    "spelling_lessons": {
        "label": "Spelling lessons", "key": "lesson_id", "row": _lesson_row, "problems": _lesson_problems, "same": ("title",), "once": ("lesson_id",),
        "fields": {"level": LEVEL, "number": ("Lesson number", "number"), "grades": ("Grades", ("G1-G2", "G2-G3", "G3-G4", "G4-G5", "G5-G6")),
                   "title": ("Title", "text"), "rule_name": ("Short name of the rule", "text"), "rule": ("Rule", "text"), "tip": ("Otis's tip", "text"),
                   "examples": ("Words to practise (word | chunks | clue), one per line", "list"), "exceptions": ("Exceptions", "text?"),
                   "uk_us": ("UK and US spelling", "text?")}},
    "spelling_questions": {
        "label": "Spelling words", "key": "question_id", "row": _spelling_word_row, "problems": _spelling_word_problems, "same": ("lesson_id", "word"),
        "once": ("lesson_id", "correct_answer"),
        "fields": {"lesson_id": ("Spelling lesson code", "text"), "word": ("Word", "text"), "sentence": ("Sentence with a gap (___)", "text")}},
    "phonograms": {
        "label": "Phonogram cards", "key": "phonogram_id", "row": _phonogram_row, "problems": _phonogram_problems, "same": ("letters",), "once": ("symbol",),
        "fields": {"level": ANY_LEVEL, "letters": ("Letters", "text"), "category": ("Kind", ("single_letter", "multi_letter", "advanced")),
                   "sounds": ("Sounds, one per line", "list"), "words": ("Example words, one per line", "list"), "tip": ("Spelling tip", "text")}},
    "vault_items": {
        "label": "Vocabulary Vault", "key": "item_code", "row": _vault_row, "problems": _vault_problems, "same": ("genre", "term"), "once": ("genre", "term"),
        "fields": {"level": ANY_LEVEL, "genre": ("Genre", VAULT_GENRES), "type": ("Word or phrase", ("word", "phrase")), "term": ("Word or phrase to learn", "text"),
                   "meaning": ("Meaning", "text"), "example": ("Example", "text")}},
    "story_dice_vocab": {
        "label": "Story Dice", "key": "id", "row": _dice_row, "problems": _dice_problems, "same": ("genre", "word"), "once": ("genre", "word"),
        "fields": {"level": LEVEL, "genre": ("Genre", ("adventure", "fantasy", "mystery", "mythology", "scifi")),
                   "category": ("Which die", ("character", "setting_relic", "verb")), "word": ("Word", "text"), "meaning": ("Meaning", "text"),
                   "detail": ("Detail for the senses", "text"), "example": ("Example", "text")}},
    "writing_madlibs": {
        "label": "Fill the Gaps texts", "key": "genre,title,age_band", "row": _madlib_row, "problems": _madlib_problems, "same": ("genre", "title"),
        "once": ("genre", "title"),
        "fields": {"level": ("Level", ("All", "Lower Primary", "Upper Primary")), "genre": ("Genre", STORY_GENRES + FACT_GENRES), "title": ("Title", "text"),
                   "topic": ("Topic", "text"), "focus": ("What it practises", "text"), "body": ("Text with gaps", "long")}},
    "spelling_ducks": {
        "label": "Spelling Ducks", "key": "sentence,answer", "row": _duck_row, "problems": _duck_problems, "same": ("sentence", "answer"),
        "once": ("sentence", "answer"),
        "fields": {"level": ("Level", ("all", *LEVELS)), "category": ("Kind", (DUCK_HOMOPHONES, DUCK_SOUND)), "sound": ("Sound", "text?"),
                   "sentence": ("Sentence with a gap (___)", "text"), "answer": ("Right answer", "text"), "wrong": ("Wrong spellings, one per line", "list"),
                   "hint": ("Hint", "text")}},
    "game_words": {
        "label": "Game Arena words", "key": "word,category", "row": _game_word_row, "problems": _game_word_problems, "same": ("word",), "once": ("word",),
        "fields": {"level": ANY_LEVEL, "category": ("Kind", ("Describing words", "Powerful verbs", "Feelings", "Settings", "Connectives", "Key phrases",
                                                             "Non-fiction words", "Tricky spellings")),
                   "word": ("Word or phrase", "text"), "hint": ("Hint", "text"), "difficulty": ("Difficulty, 1 to 3", "number")}},
}


def tidy(kind, payload):
    """(clean payload, problems). Nothing with a problem can be published."""
    out, problems = {}, []
    for name, (label, how) in KINDS[kind]["fields"].items():
        v, optional = payload.get(name), str(how).endswith("?")
        how = how.rstrip("?") if isinstance(how, str) else how
        if isinstance(how, tuple):
            ok = v in how
        elif how == "list":
            v = [" ".join(str(x).split()) for x in v if str(x).strip()] if isinstance(v, list) else []
            ok = bool(v) or optional
        elif how == "number":
            ok = isinstance(v, (int, float)) and not isinstance(v, bool) and v == int(v)
            v = int(v) if ok else v
        elif how == "yesno":
            v, ok = v is True, True
        elif how == "long":
            v = re.sub(r"\n{3,}", "\n\n", "\n".join(" ".join(x.split()) for x in str(v or "").splitlines())).strip()
            ok = bool(v)
        else:
            v = " ".join(str(v or "").split())
            ok = bool(v) or optional
        out[name] = v
        if not ok:
            problems.append(f"{label}: missing or not allowed.")
    if set(payload) - set(out):
        problems.append("Unknown fields: " + ", ".join(sorted(set(payload) - set(out))))
    return out, problems or list(KINDS[kind]["problems"](out))


def fingerprint(kind, payload):
    """The same for two items that ask the same thing, so a rejected item can't come back in a later week."""
    parts = []
    for f in KINDS[kind]["same"]:
        v = payload[f]
        parts.append(" ".join(sorted(v)) if isinstance(v, list) else str(v))
    return re.sub(r"[^a-z0-9]+", " ", " ".join(parts).casefold()).strip()


# ------------------------------------------------------------------
# Approving and rejecting
# ------------------------------------------------------------------
def _mark(db, draft_id, **changes):
    db.table("content_drafts").update({**changes, "decided_at": datetime.now(timezone.utc).isoformat()}).eq("id", draft_id).execute()


def _where(query, row, columns):
    for c in columns:
        query = query.eq(c, row[c])
    return query


def approve(db, draft, payload=None):
    """Put the item in the app. Returns the problems (an empty list means it worked). Safe to repeat if it stops halfway."""
    kind = draft["kind"]
    clean, problems = tidy(kind, payload or draft["payload"])
    if problems:
        return problems
    row, key = KINDS[kind]["row"](clean, draft["id"]), KINDS[kind]["key"]
    if KINDS[kind].get("once"):         # never write over, or repeat, something already there
        there = _where(db.table(kind).select("*"), row, KINDS[kind]["once"]).execute().data
        numbered = set(key.split(",")).isdisjoint(KINDS[kind]["once"])      # its key comes from the draft, so a retry finds its own row
        if any(r[key] != row[key] if numbered else any(r.get(k) != v for k, v in row.items()) for r in there):
            return ["The app already has this one."]
    db.table(kind).upsert(row, on_conflict=key).execute()
    if "more" in KINDS[kind]:
        table, more_key, rows = KINDS[kind]["more"]
        for r in rows(clean, draft["id"]):
            db.table(table).upsert(r, on_conflict=more_key).execute()
    _mark(db, draft["id"], status="approved", payload=clean)
    return []


def approve_all(db, drafts, progress=None):
    """Approve the drafts that were on the screen. Returns (how many went in, [(draft, why not)]). One bad item never stops the rest."""
    now = {r["id"]: r for r in check_marks._rows(lambda: db.table("content_drafts").select("*").eq("status", "pending").order("id"))}
    done, left = 0, []
    for i, d in enumerate(drafts, 1):
        if (now.get(d["id"]) or {}).get("payload") == d["payload"]:       # skip anything rejected or changed in another window since
            try:
                problems = approve(db, d)
            except Exception as exc:
                print(f"[otis] new content: {type(exc).__name__} {getattr(exc, 'code', '') or ''}")
                problems = ["It didn't save. Please try again."]
            if problems:
                left.append((d, " ".join(problems)))
            else:
                done += 1
        if progress:
            progress(i / len(drafts))
    return done, left


def save_change(db, draft, payload):
    """Keep a correction without approving it yet. Returns the problems."""
    clean, problems = tidy(draft["kind"], payload)
    if not problems:
        db.table("content_drafts").update({"payload": clean}).eq("id", draft["id"]).eq("status", "pending").execute()
    return problems


def reject(db, draft):
    _mark(db, draft["id"], status="rejected")


def take_out(db, draft):
    """Remove an approved item from the app."""
    kind = KINDS[draft["kind"]]
    if "more" in kind:
        table, key, rows = kind["more"]
        for r in rows(draft["payload"], draft["id"]):
            db.table(table).delete().eq(key, r[key]).execute()
    _where(db.table(draft["kind"]).delete(), kind["row"](draft["payload"], draft["id"]), kind["key"].split(",")).execute()
    _mark(db, draft["id"], status="rejected")


# ------------------------------------------------------------------
# The page
# ------------------------------------------------------------------
def wanted():
    """True when the address asks for this page. Never in the stand-alone teaser app, which sets OTIS_TEASER_ONLY."""
    return st.query_params.get("page") == PAGE and not os.environ.get("OTIS_TEASER_ONLY")


def _show(kind, p):
    """The item as short lines, so a whole batch is quick to read. st.text, so nothing in it is read as formatting."""
    lines = []
    for name, (label, how) in KINDS[kind]["fields"].items():
        v, label = p.get(name), label.replace(", one per line", "").replace(", one sentence per line", "")
        if v in (None, "", [], False):
            continue
        if how == "long":
            v = f"\n{v}\n"
        elif name == "lesson":
            v = GYM[v][2] if v in GYM else (lesson_index().get(v) or {}).get("title", v)
        elif isinstance(v, list):
            numbered = name in ("sentences", "words")
            v = "\n" + "\n".join(f"   {i}. {x}" if numbered else f"   • {x}" for i, x in enumerate(v, 1))
        elif v is True:
            v = "Yes"
        elif isinstance(how, tuple) or name in ("mystery", "theme"):
            v = LABELS.get(v) or (SKILL_BY_ID.get(v) or {}).get("name") or str(v).replace("_", " ")
        lines.append(f"{label}: {v}")
    if kind == "sentence_powerup" and not tidy(kind, p)[1]:
        for title, parts in (("Strong version", [p[f"good{i}"][0] for i in (1, 2, 3)]), ("Plain version", [p[f"plain{i}"] for i in (1, 2, 3)])):
            text = p["template"]
            for i, part in enumerate(parts, 1):
                text = text.replace(f"{{s{i}}}", part)
            lines.append(f"{title}: {text[:1].upper() + text[1:]}")
    if kind == "writing_madlibs":
        lines.append("Filled in:\n" + writing_madlib.BLANK_RE.sub(lambda m: (m.group(1).split("|") + [""])[1].split("/")[0], p.get("body") or ""))
    st.text("\n".join(lines))


def _form(kind, p, draft_id):
    new = {}
    for name, (label, how) in KINDS[kind]["fields"].items():
        v, key = p.get(name), f"new_{draft_id}_{name}"
        if isinstance(how, tuple):
            new[name] = st.selectbox(label, how, index=how.index(v) if v in how else 0, key=key,
                                     format_func=lambda o: LABELS.get(o) or (GYM[o][2] if o in GYM else str(o).replace("_", " ")))
        elif how.startswith("list"):
            new[name] = st.text_area(label, "\n".join(v or []), key=key).splitlines()
        elif how == "number":
            new[name] = int(st.number_input(label, 1, 500, int(v or 1), key=key))
        elif how == "yesno":
            new[name] = st.checkbox(label, bool(v), key=key)
        else:
            new[name] = st.text_area(label, v or "", key=key, height=260 if how == "long" else 68)
    return new


def _done(message, error=False):
    st.session_state["_new_msg"] = (error, message)
    st.rerun()


def _try(action, ok):
    """Run one button's action and say how it went."""
    try:
        problems = action() or []
    except Exception as exc:
        print(f"[otis] new content: {type(exc).__name__} {getattr(exc, 'code', '') or ''}")
        _done("That didn't save. Please try again.", error=True)
    _done(" ".join(problems) or ok, error=bool(problems))


def _card(db, d):
    kind, n = d["kind"], d["id"]
    with st.container(border=True):
        st.markdown(f"**{KINDS[kind]['label']}**")
        problems = tidy(kind, d["payload"])[1]
        if problems:
            st.warning("Fix this first: " + " ".join(problems))
        if st.session_state.get("_new_edit") == n:
            with st.form(f"edit_{n}"):
                new = _form(kind, d["payload"], n)
                save, back = st.columns(2)
                saved = save.form_submit_button("💾 Save", type="primary", use_container_width=True)
                if back.form_submit_button("Cancel", use_container_width=True):
                    st.session_state.pop("_new_edit", None)
                    st.rerun()
            if saved:
                wrong = tidy(kind, new)[1]
                if wrong:
                    st.error(" ".join(wrong))      # stays open, so the corrections aren't lost
                    return
                st.session_state.pop("_new_edit", None)
                _try(lambda: save_change(db, d, new), "Saved. It will go in when you approve everything.")
            return
        _show(kind, d["payload"])
        b, c = st.columns(2)
        if b.button("✏️ Change", key=f"edit_btn_{n}", use_container_width=True):
            st.session_state["_new_edit"] = n
            st.rerun()
        if c.button("❌ Reject", key=f"no_{n}", use_container_width=True):
            _try(lambda: reject(db, d), "Rejected. It won't come back.")


def _approved_card(db, d):
    with st.container(border=True):
        st.markdown(f"**{KINDS[d['kind']]['label']}**")
        _show(d["kind"], d["payload"])
        if st.button("Take it out of the app", key=f"out_{d['id']}", use_container_width=True):
            _try(lambda: take_out(db, d), "Taken out. It can take about 10 minutes to disappear.")


def render_content_review(db):
    st.markdown("## 🦉 New content to approve")
    if not check_marks._unlocked():
        return
    msg = st.session_state.pop("_new_msg", None)
    if msg:
        (st.error if msg[0] else st.success)(msg[1])
    if db is None:
        st.error("The database can't be reached right now.")
        return
    status = {"To approve": "pending", "Approved": "approved"}[st.radio("Show", ["To approve", "Approved"], horizontal=True, key="_new_part")]
    try:
        rows = check_marks._rows(lambda: db.table("content_drafts").select("*").eq("status", status).order("id", desc=status == "approved"))
    except Exception as exc:
        print(f"[otis] new content: {type(exc).__name__} {getattr(exc, 'code', '') or ''}")
        st.error("This page couldn't load. Has content_setup.sql been run in Supabase?")
        return
    counts = {k: sum(r["kind"] == k for r in rows) for k in KINDS}
    if not rows:
        st.info("Nothing waiting. The next batch will show up here." if status == "pending" else "Nothing approved yet.")
        return
    kinds = [k for k in KINDS if counts[k]]
    kind = st.selectbox("Section", ["", *kinds], key=f"_new_kind_{status}",
                        format_func=lambda k: f"{KINDS[k]['label']} ({counts[k]})" if k else f"Everything ({len(rows)})")
    rows = [r for r in rows if not kind or r["kind"] == kind]
    if status == "approved":
        for d in rows[:APPROVED_SHOWN]:
            _approved_card(db, d)
        return
    st.caption("Read through them. Change or reject any you don't like, then approve the rest with one click at the bottom.")
    seen = st.session_state.get("_new_seen") or []       # what was on the screen when the button was clicked, never anything newer
    for d in rows:
        _card(db, d)
    st.session_state["_new_seen"] = rows
    editing = st.session_state.get("_new_edit") in [r["id"] for r in rows]
    if editing:
        st.caption("Save or cancel the item you're changing first.")
    if st.button(f"✅ Approve all {len(rows)}", key="_new_all", type="primary", use_container_width=True, disabled=editing):
        bar = st.progress(0.0, "Approving. Please keep this page open.")
        try:
            done, left = approve_all(db, seen, lambda part: bar.progress(part, "Approving. Please keep this page open."))
        except Exception as exc:
            print(f"[otis] new content: {type(exc).__name__} {getattr(exc, 'code', '') or ''}")
            _done("That didn't save. Please try again.", error=True)
        text = f"Approved {done}. Children will see them within about 10 minutes."
        if left:
            text += f" {len(left)} still need you: " + " ".join(f"{KINDS[d['kind']]['label']}: {why}" for d, why in left[:5])
        _done(text, error=bool(left))


# ------------------------------------------------------------------
# Checking a new batch from the command line
# ------------------------------------------------------------------
def batch_sql(items):
    """(SQL that adds the items to the waiting list, problems). Repeats of anything ever proposed are skipped by the database."""
    values, problems, seen = [], [], set()
    for i, item in enumerate(items, 1):
        kind = item.get("kind")
        if kind not in KINDS:
            problems.append(f"Item {i}: unknown kind {kind}.")
            continue
        clean, wrong = tidy(kind, item.get("payload") or {})
        if wrong:
            problems.append(f"Item {i} ({kind}): " + " ".join(wrong))
            continue
        mark = fingerprint(kind, clean)
        if (kind, mark) in seen:
            problems.append(f"Item {i} ({kind}): the same as an earlier item in this batch.")
        seen.add((kind, mark))
        body, mark = (x.replace("'", "''") for x in (json.dumps(clean, ensure_ascii=False), mark))
        values.append(f"('{kind}', '{mark}', '{body}'::jsonb)")
    sql = "insert into public.content_drafts (kind, fingerprint, payload) values\n" + ",\n".join(values) + "\non conflict (kind, fingerprint) do nothing returning id, kind;"
    return sql, problems


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        text, bad = batch_sql(json.load(f))
    if bad:
        sys.exit("\n".join(bad))
    print(text)
