"""Checks for Otis's built-in helper. Run with: python -m pytest test_otis_helper.py"""
import pytest

import otis_helper as oh
import otis_helper_bank as bank
from safeguarding import screen_text
from vocab_coach import clean_vocab_coach
from writing_tutor import FICTION_STYLES, NON_FICTION_SUBGENRES, PERSUASIVE_LAYOUTS, canonical_subgenre

STORY = ('The dragon crept into the misty forest. "Who is there?" whispered Leo. The trees were tall and the path was narrow. '
         "Leo looked up at the golden castle and he walked towards the gate.")


def check(text, level="middle", fiction=True, part="Block 3: Climax", subgenre="Adventure"):
    return oh.feedback(text, level, fiction, [part], ["I used a strong verb", "I showed feelings"], subgenre=subgenre)


def test_model_is_there():
    assert set(oh.model()["mixups"]) == set(oh.MIXUPS) and len(oh.model()["known"]) > 50000


@pytest.mark.parametrize("wrong, right", [
    ("I went too the shops with my mum.", "to"), ("He is taller then me.", "than"), ("We could here the music.", "hear"),
    ("I got a knew bike.", "new"), ("It was a beutiful day.", "beautiful"), ("We saw an elefant.", "elephant"),
    ("I could of won the race.", "have"), ("We was happy at the park.", "were"), ("I saw a elephant.", "an"),
])
def test_finds_slips(wrong, right):
    assert right in [s["word"] for s in oh.find_slips(wrong)]


@pytest.mark.parametrize("text", [
    "My dog is called Biscuit and he loves playing football in the garden.", "Their house has two big windows and a red door.",
    "He was faster than his brother but he still lost the race.", "We're going to visit my grandma in Cairo next week.",
    "Owls are birds that hunt at night. They can turn their heads a long way.",
])
def test_leaves_good_writing_alone(text):
    assert oh.find_slips(text) == []


@pytest.mark.parametrize("text", ["We went to there house for tea.", "The cat licked it's paw.", "The nife was sharp.", "The monstar roared."])
def test_unsure_goes_to_the_ai(text):
    assert oh.find_slips(text) == [] and oh.doubtful(text)


def test_feedback_shape():
    fb = check(STORY)
    assert fb and "🌟" in fb and "💡" in fb and "✨" in fb and len(fb.split()) < 80


def test_never_shows_a_better_version_with_a_mistake_in_it():
    fb = check("the empty playground stod as silent as a sleeping giant, waiting for the morning bell.", level="lower", subgenre="Fantasy")
    assert fb is None or "playground stod" not in fb


@pytest.mark.parametrize("extra", [
    "My uncle comes into my room at night.", "She was scared when her stepdad came home.", "Nobody talks to her at school.",
    "He told me that it is our secret.", "Mum did not wake up and there was no food for me.", "Dad shouted at us again.",
    "I cried all night.", "She had bruises on her arm.",
])
def test_worrying_writing_goes_to_the_ai(extra):
    """The safeguarding check runs first, in app.py. What it misses must reach the AI, which looks for worries too."""
    assert check(f"{STORY} {extra}") is None or screen_text(extra).status == "care"


@pytest.mark.parametrize("subgenre", ["Personal Recount", "Diary", "Autobiography", "Friendly Letter", "Persuasive Writing::Letter"])
def test_real_life_writing_goes_to_the_ai(subgenre):
    assert check(STORY, subgenre=subgenre) is None


def test_lessons_follow_the_marker():
    maxes = {"Wc": 5, "Wv": 5, "Wg": 5, "Ws": 5, "Ww": 5}
    ids = {i for v in oh.LESSONS.values() for i in v}
    picks = oh.next_lessons("We was happy at the park.", "middle", dict(maxes), maxes, [{"wrote": "We was", "better": "We were"}], ids)
    assert picks == ["k2_agreement"]


@pytest.mark.parametrize("text, genre, subgenre, links", [
    ("It was a big park. The dog ran to the lake. Sam went down the hill. He saw a nice boat.", "Fiction", "Adventure", 0),
    ("Get a big bowl. Cut the nice apples into small pieces. Put the pieces in the bowl. Mix the fruit with a spoon.",
     "Non-Fiction", "Instructional Writing", 1),
])
def test_backup_suggestions_come_from_the_writing(text, genre, subgenre, links):
    raw = oh.coach(text, "middle", genre, subgenre)
    kept = clean_vocab_coach(raw, text, genre)["upgrades"]
    assert len(kept) == len(raw["upgrades"]) and 2 <= len(kept) <= 4 and all(u["sentence"] in text for u in kept)
    assert sum(u["kind"] == "link" for u in kept) == links
    print(kept)


def test_every_genre_has_ideas():
    genres = [g for g in NON_FICTION_SUBGENRES["Genres"] + FICTION_STYLES["Genres"]]
    for g in genres:
        names = {"Biography/Autobiography": ["Biography", "Autobiography"],
                 "Persuasive Writing": [f"Persuasive Writing::{x}" for x in PERSUASIVE_LAYOUTS]}.get(g, [g])
        for n in names:
            key = canonical_subgenre(n)
            seen = []
            while idea := oh.idea(key, "lower", seen):
                assert idea["writing_prompt"] and idea["topic"] not in seen
                seen.append(idea["topic"])
            assert len(seen) == len(bank.IDEAS[key])


def test_allowance_keeps_the_last_part_for_marking():
    a = oh.Allowance(limit=10)
    for _ in range(7):
        assert a.may_use("feedback")
        a.sent("feedback")
    assert not a.may_use("feedback") and a.may_use("mark")
    for _ in range(3):
        a.sent("mark")
    assert not a.may_use("mark")


def test_allowance_reads_the_real_figures(monkeypatch):
    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            return {"data": {"free_model_daily_requests": {"limit": 50, "used": 40, "remaining": 10}}}

    import requests
    monkeypatch.setattr(requests, "get", lambda *a, **k: Reply())
    a = oh.Allowance()
    a.sync("key")
    assert (a.limit, a.used) == (50, 40) and not a.may_use("feedback") and a.may_use("mark")


def test_daily_limit_message_stops_everything():
    a = oh.Allowance()
    assert a.failed(RuntimeError("Error code: 429 - Rate limit exceeded: free-models-per-day"))
    assert not a.may_use("mark")
    assert not oh.Allowance().failed(RuntimeError("Error code: 429 - provider is busy"))
