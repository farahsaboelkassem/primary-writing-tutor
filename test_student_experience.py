"""Checks for levels, badges and the Writing Dojo, with a stand-in database and AI. Run with: python -m pytest test_student_experience.py"""
import pytest
from streamlit.testing.v1 import AppTest

import auth_progress
import rewards
from landing_page import NAV_ARENA, NAV_DOJO, NAV_PROGRESS, NAV_VAULT
from test_try_otis import AI, DB, press, shown, world  # noqa: F401  (world is a fixture)

OLD_TIERS = [(0, "Novice Scribbler"), (100, "Word Explorer"), (250, "Paragraph Builder"), (450, "Story & Fact Crafter"),
             (700, "Master Pen-Wielder")]


def log(kind, section, title="x", day=1, **details):
    return {"student_id": "kid", "activity_type": kind, "section_name": section, "item_title": title,
            "created_at": f"2026-12-{day:02d}T10:00:00+00:00", "details": details}


def test_nobody_loses_a_rank_or_a_badge():
    for need, rank in OLD_TIERS:
        assert rewards.rank_for(need) == rank
    assert {"first_step", "marker_pro", "vocab_collector", "quiz_ace", "rising_star", "rising_author", "master_storyteller"} \
        <= set(rewards.BADGE_BY_ID)
    assert len({b.id for b in rewards.BADGES}) == len({b.name for b in rewards.BADGES}) == len(rewards.BADGES)
    needs = [n for n, _ in rewards.TITLE_TIERS]
    assert needs == sorted(set(needs)) and rewards.level_info(8000)[2] is None and rewards.level_info(0)[1] == 0


def test_counting():
    logs = [log("marked_item", "Marking Arena", "Diary", d, word_count=100) for d in (1, 2, 3, 9)]
    logs += [{**log("marked_item", "Marking Arena", "Fantasy", 9), "word_count": "50"}, log("wellbeing_flag", "Writing Dojo", day=4)]
    c = rewards.measure(logs, 7, 120)
    assert (c["activities"], c["marked"], c["words"], c["styles"], c["streak"], c["places"]) == (5, 5, 450, 2, 3, 1)
    assert not rewards.measure([log("wellbeing_flag", "Reading")], 0, 0)["reading"]
    assert {b["id"] for b in rewards.new_badges(c, {"first_step"}, "")} == {"marker_pro", "streak_3", "rising_author"}


@pytest.fixture
def kid(world, monkeypatch):  # noqa: F811
    db, _ = world
    monkeypatch.delenv("OTIS_TEASER_ONLY", raising=False)     # the full app, never the stand-alone teaser
    db.data["student_profiles"] = [{"student_id": "kid", "display_name": "Zebby", "xp_points": 90, "grade_level": "Grades 3-4",
                                    "badges": [{"id": "old_one", "name": "Old Badge"}], "current_title": "Novice Scribbler"}]
    return db


def app(db, nav, **state):
    at = AppTest.from_file("app.py", default_timeout=60)
    at.session_state["student_profile"] = auth_progress.public_profile(db.data["student_profiles"][0])
    at.session_state["stage_confirmed"] = True
    at.session_state["nav_choice"] = nav
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, at.exception
    return at


def box(at):
    return at.text_area[0]


def test_write_a_piece(kid):
    at = app(kid, NAV_DOJO, dojo_pick={"genre": "Fiction", "subgenre": "Fantasy", "gaps": False})
    assert len(at.text_area) == 1 and "Rulebook" not in shown(at)
    box(at).set_value("Mist curled around the old iron gate at midnight.")
    press(at, "Check this part")
    assert kid.data["student_profiles"][0]["xp_points"] == 100
    got = {b["id"] for b in kid.data["student_profiles"][0]["badges"]}
    assert {"old_one", "ev_block_builder", "rising_author"} <= got
    assert any("Level 3" in t.value for t in at.toast)
    press(at, "Next part")
    assert box(at).value == ""
    box(at).set_value("Leo turned the key and it began to hum.")
    press(at, "Back")
    assert box(at).value.startswith("Mist")
    press(at, "Mark my whole piece")
    assert at.session_state["arena_text"] == "Mist curled around the old iron gate at midnight.\n\nLeo turned the key and it began to hum."
    saved = kid.data["student_drafts"][0]["data"]
    assert saved["draft_Fiction_Fantasy_step_1"].startswith("Leo") and saved["dojo_pick"]["subgenre"] == "Fantasy"


def test_worrying_writing_is_stopped_before_it_is_sent(kid):
    at = app(kid, NAV_DOJO, dojo_pick={"genre": "Non-Fiction", "subgenre": "Diary", "gaps": False})
    box(at).set_value("I want to kill myself and nobody knows about it.")
    press(at, "Check this part")
    assert not AI.asked and not kid.data.get("student_writing")
    assert any(r["activity_type"] == "wellbeing_flag" for r in kid.data["student_activity_log"])


def test_a_piece_from_the_old_menus_is_still_there(kid):
    at = app(kid, NAV_DOJO, dojo_genre="Non-Fiction", dojo_nf_cat="Genres", dojo_nf_type_Genres="Persuasive Writing",
             dojo_layout="Speech", **{"draft_Non_Fiction_Persuasive_Writing__Speech_step_0": "Friends, listen to me!"})
    assert box(at).value == "Friends, listen to me!"


def test_every_kind_of_writing_opens(kid):
    import dojo_picker
    at = app(kid, NAV_DOJO, dojo_pick={"genre": "Fiction", "subgenre": "Fantasy", "gaps": False})
    kinds = list(dojo_picker._all_kinds())
    assert len(kinds) == 39
    for genre, sub in kinds:
        at.session_state["dojo_pick"] = {"genre": genre, "subgenre": sub, "gaps": False}
        at.run()
        assert not at.exception and len(at.text_area) == 1 and box(at).label, sub


def test_no_ai_wording_for_children(kid):
    for nav in (NAV_DOJO, NAV_PROGRESS, NAV_VAULT):
        at = app(kid, nav)
        assert any("Map" in b.label for b in at.button), nav      # really on that section
        words = shown(at).split() + " ".join(b.label for b in at.button).split() + " ".join(str(c.value) for c in at.caption).split()
        assert not {"AI", "tokens", "token"} & set(words), nav


def test_cambridge_names_are_kept(kid):
    import dojo_picker
    at = app(kid, NAV_DOJO)
    assert [t.label for t in at.tabs][:2] == ["📖 Fiction", "📰 Non-Fiction"]
    assert dojo_picker.name_for("Non-chronological Report") == "Non-chronological Report"
    assert app(kid, NAV_ARENA).radio(key="arena_genre").options == ["📖 Fiction", "📰 Non-Fiction"]


def test_news_report_steps_and_cheat_code(kid):
    import writing_tutor as wt
    from otis_tips import cheat_code
    for band in ("Grades 3-4", "Grades 5-6"):
        band = next(b for b in wt.AGE_BANDS if b.startswith(band))
        lead, body, end = (wt.get_step_help("News Report", f"Block {n}", band)[0]
                           for n in ("4: Lead Paragraph", "5: Main Body", "6: Conclusion"))
        assert "5Ws" in lead and "P.E.E.L." in body and "**E**ffect" in body and "community" in end
        ticks = " ".join(wt.get_checklist("News Report", wt.age_key_for_band(band), "Block 5: Main Body"))
        assert "number fact" in ticks and "quot" in ticks and "effect" in ticks
    tips = " ".join(cheat_code("News Report", "Main Body"))
    assert "number fact" in tips and "eyewitness or bystander" in tips
    assert "community" in cheat_code("News Report", "Conclusion")[0]
    at = app(kid, NAV_DOJO, dojo_pick={"genre": "Non-Fiction", "subgenre": "News Report", "gaps": False})
    press(at, "Lead Paragraph")
    assert "5Ws" in shown(at) and "Tick off the 5Ws" in shown(at)
    press(at, "Main Body")
    assert "**P**oint, **E**vidence, **E**ffect, **L**ink" in shown(at) and "eyewitness or bystander" in shown(at)


def test_every_part_has_its_own_steps(kid):
    import dojo_picker
    at = app(kid, NAV_DOJO)
    for genre, sub in dojo_picker._all_kinds():
        at.session_state["dojo_pick"] = {"genre": genre, "subgenre": sub, "gaps": False}
        at.run()
        for key in [b.key for b in at.button if str(b.key).startswith("part_")]:
            at.button(key=key).click().run()
            assert "**P.E.E.**" not in shown(at), (sub, key)        # the filler used when a part has no steps


def test_cheat_codes_match_their_text_type():
    from otis_tips import CHEAT_CODES, cheat_code
    for kind, code in (("News Report", "News"), ("Non-chronological Report", "Report"), ("Explanatory", "Explanatory"),
                       ("Autobiography", "Autobiography"), ("Persuasive Writing::Letter", "Persuasive"), ("Opinion Piece", "Opinion")):
        assert cheat_code(kind, "Title") == CHEAT_CODES[code]
