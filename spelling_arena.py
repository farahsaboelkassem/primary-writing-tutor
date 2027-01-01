import json
import random
import streamlit as st

from lesson_catalog import spelling_fits
from stages import LEVEL_LABELS, content_level, levels_in

import game_common as gc
from session_store import drop_invalid_choice

# ============================================================================
# THEME: "The Honey Hive" atmosphere (same job as the other UNIVERSE_CSS scenes)
# ============================================================================
# The shared look (paper panel, Baloo/Nunito type, chunky buttons, cards,
# metrics, radios, inputs) comes from the app's CUSTOM_CSS. This block only
# sets the section colours and the background scene.
_HEX_TILE = (
    "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='100' "
    "viewBox='0 0 56 100'%3E%3Cpath d='M28 66L0 50L0 16L28 0L56 16L56 50L28 66L28 100' fill='none' "
    "stroke='rgba(255,220,120,0.16)' stroke-width='2'/%3E%3Cpath d='M28 0L28 34L0 50L0 84L28 100L56 84"
    "L56 50L28 34' fill='none' stroke='rgba(255,220,120,0.16)' stroke-width='2'/%3E%3C/svg%3E\")"
)

SPELLING_UNIVERSE_CSS = (
    """
:root { --accent:#b0500a; --accent-light:#c25f10; --accent-dark:#8a3f05; --accent-soft:#fff3dc; --hero-a:#6b3a00; --hero-b:#e08a12; }
.stApp { background: linear-gradient(180deg, #2e1a05 0%, #6e3f0a 38%, #d58a14 74%, #ffd466 100%) !important; }
.stApp::before {
  background:
    radial-gradient(circle at 96% 12%, #fff2c2 0 32px, rgba(255,242,194,.30) 33px 60px, rgba(255,242,194,.08) 61px 108px, transparent 111px),
    radial-gradient(2.5px 2.5px at 18% 72%, #ffe58a 0 60%, transparent 100%),
    radial-gradient(2.5px 2.5px at 38% 82%, #ffe58a 0 60%, transparent 100%),
    radial-gradient(2.5px 2.5px at 63% 76%, #ffe58a 0 60%, transparent 100%),
    radial-gradient(2.5px 2.5px at 80% 86%, #ffe58a 0 60%, transparent 100%),
    """
    + _HEX_TILE
    + """ 0 0 / 56px 100px;
  -webkit-mask-image: linear-gradient(180deg, #000 0%, #000 60%, transparent 100%);
  mask-image: linear-gradient(180deg, #000 0%, #000 60%, transparent 100%);
}
.stApp::after {
  height: 30vh;
  background:
    radial-gradient(60% 70% at 15% 108%, #f6b21f 0 98%, transparent 100%),
    radial-gradient(70% 60% at 60% 110%, #e29a0d 0 98%, transparent 100%),
    radial-gradient(50% 75% at 100% 108%, #c9800a 0 98%, transparent 100%);
}
"""
)

# Components that belong to this arena only. They reuse the app's colour variables,
# so they follow the honey palette automatically.
_ARENA_CSS = """
<style>
/* Tabs (the app's global CSS does not style these) */
:is([data-baseweb="tab-list"], [data-testid="stTabs"] [role="tablist"]) { gap: .4rem; border-bottom: 2px solid var(--line); }
:is(button[data-baseweb="tab"], [data-testid="stTab"]) {
  border-radius: 14px 14px 0 0; padding: .55rem 1rem; background: transparent;
}
:is(button[data-baseweb="tab"], [data-testid="stTab"]) p {
  font-family: 'Baloo 2', cursive !important; font-weight: 700; font-size: 1.05rem !important; color: var(--muted);
}
:is(button[data-baseweb="tab"], [data-testid="stTab"]):hover { background: var(--accent-soft); }
:is(button[data-baseweb="tab"], [data-testid="stTab"])[aria-selected="true"] { background: var(--accent-soft); }
:is(button[data-baseweb="tab"], [data-testid="stTab"])[aria-selected="true"] p { color: var(--accent-dark); }
[data-baseweb="tab-highlight"], [data-testid="stTab"] .react-aria-SelectionIndicator { background: var(--accent) !important; height: 4px !important; border-radius: 4px; }
[data-baseweb="tab-border"] { background: transparent !important; }

/* Spelling answers are typed in the same handwriting face as the writing pad */
.stTextInput input { font-family: 'Patrick Hand', cursive !important; font-size: 1.3rem !important; letter-spacing: .02em; }

/* Lesson header */
.sp-title { font-family: 'Baloo 2', cursive; font-weight: 800; font-size: 1.5rem; color: var(--ink); line-height: 1.15; margin: .1rem 0 .4rem; }
.sp-meta { color: var(--muted); font-size: .94rem; margin-bottom: .6rem; }
.sp-rule-chip {
  display: inline-block; background: var(--accent-soft); color: var(--accent-dark); border: 1.5px solid var(--line);
  border-radius: 999px; font-weight: 800; font-size: .82rem; padding: .1rem .65rem; margin: 0 .3rem .25rem 0;
}
.sp-tip {
  display: flex; gap: .8rem; align-items: flex-start; background: #fffdf7; border: 1.5px solid var(--line);
  border-radius: 16px; padding: .8rem 1rem; margin: .7rem 0;
}
.sp-tip .sp-tip-icon { font-size: 2rem; line-height: 1; }
.sp-tip .sp-tip-name { font-weight: 800; color: var(--accent-dark); font-size: .9rem; }

/* Say-to-spell tiles */
.sp-say-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: .8rem; margin: .4rem 0 .9rem; }
.sp-say {
  background: #fff; border: 1.5px solid var(--line); border-bottom: 5px solid var(--accent);
  border-radius: 16px; padding: .8rem 1rem; box-shadow: 0 4px 12px rgba(40,34,90,.06);
}
.sp-say-word { font-family: 'Baloo 2', cursive; font-weight: 800; font-size: 1.5rem; color: var(--ink); line-height: 1.1; }
.sp-say-syl { font-family: 'Patrick Hand', cursive; font-size: 1.35rem; color: var(--accent-dark); margin: .15rem 0 .3rem; letter-spacing: .04em; }
.sp-say-cue { color: var(--muted); font-size: .92rem; line-height: 1.4; }

/* Phonogram sound cards */
.sp-ph-sym {
  display: inline-block; min-width: 68px; text-align: center; font-family: 'Baloo 2', cursive; font-weight: 800;
  font-size: 2.6rem; line-height: 1; color: var(--accent-dark); background: var(--accent-soft);
  border: 2px solid var(--line); border-radius: 18px; padding: .4rem .9rem .5rem;
}
.sp-chip {
  display: inline-block; background: var(--accent); color: #fff; font-weight: 800; font-size: .92rem;
  border-radius: 999px; padding: .12rem .65rem; margin: .45rem .25rem 0 0;
}
.sp-examples { color: var(--muted); font-size: .92rem; margin-top: .45rem; line-height: 1.4; }

/* Practice results */
.sp-result { border: 1.5px solid; border-left-width: 6px; border-radius: 16px; padding: .7rem 1rem; margin: .5rem 0; line-height: 1.5; }
.sp-result.ok  { background: #e3f7ec; border-color: #b9e6cf; border-left-color: #2f9e68; color: #1f6b47; }
.sp-result.bad { background: #fff0ee; border-color: #f3c9c2; border-left-color: #d6523c; color: #8f2b1b; }
.sp-result b { color: inherit; }
.sp-result code { background: rgba(255,255,255,.7); border-radius: 8px; padding: .05rem .4rem; font-weight: 800; }
.sp-stars { font-size: 1.7rem; letter-spacing: .1em; }

/* Lesson picture / clip slots */
.sp-media-soon {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: .3rem;
  min-height: 190px; text-align: center; background: var(--accent-soft); color: var(--accent-dark);
  border: 2px dashed var(--line); border-radius: 16px; padding: 1rem; font-weight: 800;
}
.sp-media-soon .sp-media-soon-icon { font-size: 2.2rem; line-height: 1; }
.sp-media-soon .sp-media-soon-sub { font-weight: 600; font-size: .85rem; color: var(--muted); }

/* Suffix flowchart */
.sp-flow { display: flex; gap: .9rem; align-items: flex-start; background: #fff; border: 1.5px solid var(--line); border-radius: 16px; padding: .85rem 1rem; margin: .1rem 0 .55rem; }
.sp-flow-num {
  flex: 0 0 auto; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; color: #fff;
  font-family: 'Baloo 2', cursive; font-weight: 800; font-size: 1.2rem;
  background: linear-gradient(135deg, var(--accent-light), var(--accent)); box-shadow: 0 3px 0 var(--accent-dark);
}
.sp-flow-text { padding-top: .1rem; }
</style>
"""

FALLBACK_LESSONS = [
    {
        "lesson_id": "L2_01",
        "lesson_number": 1,
        "rule_codes": ["Rule 1"],
        "grade_band": "lower",
        "target_grade": "G1-G2",
        "title": "Soft vs. Hard C (and Adding K)",
        "rule_statement": "C always softens to /s/ when followed by E, I, or Y. Otherwise, C says /k/.",
        "otis_tip": "Check the letter right after C: E, I, or Y makes C say /s/; A, O, U, a consonant, or the end of a word makes C say /k/. Add K before -ing, -ed, or -y after a single C when /k/ must stay hard (picnicking).",
        "say_to_spell_examples": [
            {"word": "circus", "syllables": "cir-cus", "cue": "C before I = /s/, C before U = /k/"},
            {"word": "picnicking", "syllables": "pic-nick-ing", "cue": "Add K to keep /k/ before I"},
        ],
        "exceptions_note": "True exceptions: arcing, soccer, Celtic (cultural), and Italian words like cello and ciao.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 1,
    },
    {
        "lesson_id": "L2_02",
        "lesson_number": 2,
        "rule_codes": ["Rule 2"],
        "grade_band": "lower",
        "target_grade": "G1-G2",
        "title": "Soft vs. Hard G",
        "rule_statement": "G may soften to /j/ only when followed by E, I, or Y. Otherwise, G says /g/.",
        "otis_tip": "G never says /j/ before A, O, U, a consonant, or at the end of a word. Before E, I, or Y it may say /j/ (giant, gem, gym) or stay hard /g/ (get, gift, girl).",
        "say_to_spell_examples": [
            {"word": "giant", "syllables": "gi-ant", "cue": "G before I = /j/"},
            {"word": "gift", "syllables": "gift", "cue": "G before I keeps hard /g/"},
        ],
        "exceptions_note": "Italian words use gh (ghetto, spaghetti) and French/Spanish words use gu (guide, guitar) to keep /g/ before E or I.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 2,
    },
    {
        "lesson_id": "L2_03",
        "lesson_number": 3,
        "rule_codes": ["Rule 3"],
        "grade_band": "lower",
        "target_grade": "G1-G2",
        "title": "No Endings in I, U, V, or J",
        "rule_statement": "English words do not end in I, U, V, or J.",
        "otis_tip": "Use Y instead of I at the end of English words, and pick endings with Y or W (ay, ey, oy, aw, ow, ew) instead of I or U at the end of a word.",
        "say_to_spell_examples": [
            {"word": "tray", "syllables": "tray", "cue": "AY at end of word instead of AI"},
            {"word": "saw", "syllables": "saw", "cue": "AW at end of word instead of AU"},
        ],
        "exceptions_note": "Exceptions are mostly foreign words (sushi, tofu, ski), slang/abbreviations (hi, taxi, flu), and the words I, you, and thou.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 3,
    },
    {
        "lesson_id": "L2_04",
        "lesson_number": 4,
        "rule_codes": ["Rule 4"],
        "grade_band": "lower",
        "target_grade": "G1-G2",
        "title": "A, E, O, U at the End of a Syllable",
        "rule_statement": "A, E, O, U usually say their names at the end of a syllable.",
        "otis_tip": "When a vowel sits at the end of an open syllable, it usually says its long name (go, me, ro-bot). Dividing between double consonants puts the vowel in the middle of a syllable so it stays short (din-ner).",
        "say_to_spell_examples": [
            {"word": "robot", "syllables": "ro-bot", "cue": "O at end of first syllable says /ō/"},
            {"word": "dinner", "syllables": "din-ner", "cue": "Split between NN so I is in the middle (/ĭ/)"},
        ],
        "exceptions_note": "Short vowels usually appear in the middle of syllables or before double consonants.",
        "dialect_note": "US /prŏs-ĕs/ vs. UK /prō-sĕs/ in 'process'; US /bĕn/ vs. UK /bēn/ in 'been'.",
        "sort_order": 4,
    },
    {
        "lesson_id": "L2_05",
        "lesson_number": 5,
        "rule_codes": ["Rule 6"],
        "grade_band": "lower",
        "target_grade": "G1-G2",
        "title": "One-Syllable Words Ending in Single Vowel Y",
        "rule_statement": "When a one-syllable word ends in a single vowel Y, it says /ī/.",
        "otis_tip": "In short one-syllable words like by, my, cry, fly, and try, a solo Y at the end says long /ī/.",
        "say_to_spell_examples": [
            {"word": "try", "syllables": "try", "cue": "Single vowel Y at end of 1-syllable word = /ī/"},
            {"word": "fly", "syllables": "fly", "cue": "Single vowel Y at end of 1-syllable word = /ī/"},
        ],
        "exceptions_note": "Applies to single vowel Y in one-syllable words (not multi-letter ay, ey, oy).",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 5,
    },
    {
        "lesson_id": "L2_06",
        "lesson_number": 6,
        "rule_codes": ["Rule 9"],
        "grade_band": "lower",
        "target_grade": "G2",
        "title": "Spelling /ā/ at the End of a Base Word (AY vs. EY)",
        "rule_statement": "AY usually spells the sound /ā/ at the end of a base word.",
        "otis_tip": "When you hear /ā/ at the end of a base word, spell it AY most of the time (play, stay, dismay), and learn the small group of EY words (they, obey, survey, hey, prey, convey).",
        "say_to_spell_examples": [
            {"word": "dismay", "syllables": "dis-may", "cue": "AY spells /ā/ at end of base word"},
            {"word": "they", "syllables": "they", "cue": "EY spells /ā/ in this common word"},
        ],
        "exceptions_note": "Ten common words spell /ā/ at the end with EY (they, convey, obey, hey, ley, osprey, prey, purvey, survey, whey).",
        "dialect_note": "UK spells 'grey'; US usually spells 'gray'.",
        "sort_order": 6,
    },
    {
        "lesson_id": "L2_07",
        "lesson_number": 7,
        "rule_codes": ["Rule 10"],
        "grade_band": "lower",
        "target_grade": "G2",
        "title": "Single A at the End of a Word",
        "rule_statement": "When a word ends with the phonogram A, it says /ä/.",
        "otis_tip": "When a word ends in a single A, say its broad /ä/ sound (like in father) rather than a short vowel.",
        "say_to_spell_examples": [
            {"word": "zebra", "syllables": "ze-bra", "cue": "Final A says /ä/"},
            {"word": "panda", "syllables": "pan-da", "cue": "Final A says /ä/"},
        ],
        "exceptions_note": "Follows the single-A word-ending pattern across thousands of words.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 7,
    },
    {
        "lesson_id": "L2_08",
        "lesson_number": 8,
        "rule_codes": ["Rule 11"],
        "grade_band": "lower",
        "target_grade": "G1-G2",
        "title": "Q Always Needs U (QU)",
        "rule_statement": "Q always needs a U; therefore, U is not a vowel here.",
        "otis_tip": "Q and U team up as the phonogram QU (/kw/). Because U is part of QU, it does not act as a separate vowel sound.",
        "say_to_spell_examples": [
            {"word": "queen", "syllables": "queen", "cue": "QU says /kw/; EE is the vowel"},
            {"word": "quit", "syllables": "quit", "cue": "QU says /kw/; I is the short vowel"},
        ],
        "exceptions_note": "Foreign spellings usually follow QU, with rare exceptions like Iraq.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 8,
    },
    {
        "lesson_id": "L2_09",
        "lesson_number": 9,
        "rule_codes": ["Rule 12.1"],
        "grade_band": "lower",
        "target_grade": "G1-G2",
        "title": "Silent Final E — Job 1: Long Vowel",
        "rule_statement": "The vowel says its name because of the E.",
        "otis_tip": "Silent Final E can jump back over a consonant (or two) so the vowel says its long name (cape, bike, home, cute).",
        "say_to_spell_examples": [
            {"word": "cape", "syllables": "cape", "cue": "Silent E makes A say /ā/"},
            {"word": "home", "syllables": "home", "cue": "Silent E makes O say /ō/"},
        ],
        "exceptions_note": "Not every silent E makes a long vowel—check the other silent E jobs when the vowel is short.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 9,
    },
    {
        "lesson_id": "L2_10",
        "lesson_number": 10,
        "rule_codes": ["Rule 12.2"],
        "grade_band": "lower",
        "target_grade": "G1-G2",
        "title": "Silent Final E — Job 2: No V or U at the End",
        "rule_statement": "English words do not end in V or U.",
        "otis_tip": "When a word ends in /v/ (have, give, love) or /oo/ or /ū/ (blue, true, glue), add a silent final E so the word does not end in V or U.",
        "say_to_spell_examples": [
            {"word": "give", "syllables": "give", "cue": "Silent E prevents ending in V"},
            {"word": "blue", "syllables": "blue", "cue": "Silent E prevents ending in U"},
        ],
        "exceptions_note": "Applies whenever a native/standard word would otherwise end in V or U.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 10,
    },
    {
        "lesson_id": "L2_11",
        "lesson_number": 11,
        "rule_codes": ["Rule 12.3"],
        "grade_band": "lower",
        "target_grade": "G2-G3",
        "title": "Silent Final E — Job 3: Soft C and Soft G",
        "rule_statement": "The C says /s/ and the G says /j/ because of the E.",
        "otis_tip": "A silent E at the end keeps C saying /s/ (voice, dance) or G saying /j/ (cage, large, orange) instead of /k/ or /g/.",
        "say_to_spell_examples": [
            {"word": "voice", "syllables": "voice", "cue": "Silent E keeps C soft /s/"},
            {"word": "cage", "syllables": "cage", "cue": "Silent E makes G say /j/"},
        ],
        "exceptions_note": "Works alongside Rules 1 and 2 whenever C or G needs E at the end.",
        "dialect_note": "US 'defense/offense' vs. UK 'defence/offence'.",
        "sort_order": 11,
    },
    {
        "lesson_id": "L2_12",
        "lesson_number": 12,
        "rule_codes": ["Rule 12.4"],
        "grade_band": "lower",
        "target_grade": "G2-G3",
        "title": "Silent Final E — Job 4: Every Syllable Needs a Vowel",
        "rule_statement": "Every syllable must have a written vowel.",
        "otis_tip": "When L or R forms a final syllable without a clear vowel sound (ta-ble, pud-dle, a-cre), silent E supplies the written vowel for that syllable.",
        "say_to_spell_examples": [
            {"word": "table", "syllables": "ta-ble", "cue": "Silent E gives the -ble syllable a written vowel"},
            {"word": "puddle", "syllables": "pud-dle", "cue": "Silent E gives the -dle syllable a written vowel"},
        ],
        "exceptions_note": "Acre keeps silent E in both US and UK; other -re/-er words vary by dialect.",
        "dialect_note": "US often uses -er (center, meter) while UK uses -re (centre, metre).",
        "sort_order": 12,
    },
    {
        "lesson_id": "L2_13",
        "lesson_number": 13,
        "rule_codes": ["Rule 19", "Rule 20"],
        "grade_band": "lower",
        "target_grade": "G2-G3",
        "title": "Past Tense -ED Sounds (/ĕd-d-t/) & Irregulars",
        "rule_statement": "To make a verb past tense, add -ED unless it is irregular. -ED forms another syllable when the base ends in /d/ or /t/; otherwise it says /d/ or /t/.",
        "otis_tip": "If a verb ends in /t/ or /d/ (planted, landed), -ED adds a whole extra syllable /ĕd/. Otherwise it says /d/ after voiced sounds (played) or /t/ after unvoiced sounds (jumped).",
        "say_to_spell_examples": [
            {"word": "planted", "syllables": "plant-ed", "cue": "Base ends in /t/ -> -ED adds syllable /ĕd/"},
            {"word": "jumped", "syllables": "jumped", "cue": "Base ends in unvoiced /p/ -> -ED says /t/"},
        ],
        "exceptions_note": "Irregular verbs change pattern instead of adding -ED (go -> went, sing -> sang/sung, put -> put).",
        "dialect_note": "US often uses -ed (dreamed, learned); UK often uses -t (dreamt, learnt).",
        "sort_order": 13,
    },
    {
        "lesson_id": "L2_14",
        "lesson_number": 14,
        "rule_codes": ["Rule 21", "Rule 22"],
        "grade_band": "lower",
        "target_grade": "G2-G3",
        "title": "Plurals & 3rd-Person Verbs (-S vs. -ES)",
        "rule_statement": "Add -S unless the word hisses or changes, then add -ES (with occasional no-change/irregular nouns and 4 irregular 3rd-person verbs).",
        "otis_tip": "If a word ends in a hissing sound (/ch, s, sh, x, z/) or changes (Y to I, F to V), add -ES (boxes, wishes, babies, wolves). Otherwise add -S.",
        "say_to_spell_examples": [
            {"word": "boxes", "syllables": "box-es", "cue": "Ends in hissing /ks/ -> add -ES"},
            {"word": "babies", "syllables": "ba-bies", "cue": "Y changes to I before -ES"},
        ],
        "exceptions_note": "No-change nouns (deer, sheep), irregular plurals (child -> children, foot -> feet), and 4 irregular 3rd-person verbs (has, does, goes, is).",
        "dialect_note": "Same core rule across US and UK English.",
        "sort_order": 14,
    },
    {
        "lesson_id": "L2_15",
        "lesson_number": 15,
        "rule_codes": ["Rule 25", "Rule 26", "Rule 27", "Rule 29", "Rule 30"],
        "grade_band": "lower",
        "target_grade": "G2-G3",
        "title": "Short-Vowel Endings (DGE, CK, TCH), Z & F/L/S Doubling",
        "rule_statement": "DGE and CK follow a single short vowel; TCH follows a single non-long vowel; Z (never S) starts /z/; F, L, S often double after a single vowel at word end.",
        "otis_tip": "After a single short vowel, use DGE for /j/ (badge) and CK for /k/ (back); TCH follows a single non-long vowel (match, watch). Start /z/ words with Z, and often double F, L, S at the end of short words (off, ball, miss).",
        "say_to_spell_examples": [
            {"word": "badge", "syllables": "badge", "cue": "Single short vowel /ă/ -> DGE"},
            {"word": "zipper", "syllables": "zip-per", "cue": "Z (never S) spells /z/ at start of base word"},
        ],
        "exceptions_note": "Rule 30 says we 'often' double F, L, S (and sometimes BB, DD, GG, NN, RR, TT, ZZ) after a single vowel at word end.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 15,
    },
    {
        "lesson_id": "L2_16",
        "lesson_number": 16,
        "rule_codes": ["Rule 5"],
        "grade_band": "upper",
        "target_grade": "G4",
        "title": "I and Y at the End of a Syllable",
        "rule_statement": "I and Y may say /ĭ/ or /ī/ at the end of a syllable.",
        "otis_tip": "When I or Y sits at the end of a syllable, test both /ĭ/ and /ī/ (cli-nic, vi-o-lin, cy-nic, ty-po) and check nearby double consonants when syllables split.",
        "say_to_spell_examples": [
            {"word": "clinic", "syllables": "clin-ic", "cue": "I at end of first syllable = /ĭ/"},
            {"word": "violin", "syllables": "vi-o-lin", "cue": "I at end of first syllable = /ī/"},
        ],
        "exceptions_note": "Rule 5 states 'may' say /ĭ/ or /ī/—always check word meaning and pronunciation.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 16,
    },
    {
        "lesson_id": "L2_17",
        "lesson_number": 17,
        "rule_codes": ["Rule 7"],
        "grade_band": "upper",
        "target_grade": "G4",
        "title": "Y vs. I Saying /ē/ in Multisyllable Words",
        "rule_statement": "Y says /ē/ only at the end of a multisyllable base word. I says /ē/ at the end of a syllable followed by a vowel and at the end of foreign words.",
        "otis_tip": "At the end of a multisyllable base word, /ē/ is usually Y (happy, ability). When I sits at the end of a syllable right before another vowel (ra-di-us, sta-di-um) or in foreign words (spaghetti), I says /ē/.",
        "say_to_spell_examples": [
            {"word": "radius", "syllables": "ra-di-us", "cue": "I at syllable end before vowel U = /ē/"},
            {"word": "ability", "syllables": "a-bil-i-ty", "cue": "Y at end of multisyllable base = /ē/"},
        ],
        "exceptions_note": "A small set of words end in single E saying /ē/ (recipe, coyote, simile, karate).",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 17,
    },
    {
        "lesson_id": "L2_18",
        "lesson_number": 18,
        "rule_codes": ["Rule 8"],
        "grade_band": "upper",
        "target_grade": "G4",
        "title": "I and O Before Two Consonants",
        "rule_statement": "I and O may say /ī/ and /ō/ when followed by two consonants.",
        "otis_tip": "Before two consonants, I and O sometimes stay long (bold, post, pint, wild) instead of turning short (bond, print). Test both sounds when decoding.",
        "say_to_spell_examples": [
            {"word": "bold", "syllables": "bold", "cue": "O before LD says /ō/"},
            {"word": "pint", "syllables": "pint", "cue": "I before NT says /ī/"},
        ],
        "exceptions_note": "Rule 8 says 'may'—many words before two consonants still use short vowels (bond, print).",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 18,
    },
    {
        "lesson_id": "L2_19",
        "lesson_number": 19,
        "rule_codes": ["Rule 12.5", "Rule 12.6", "Rule 12.7", "Rule 12.8", "Rule 12.9"],
        "grade_band": "upper",
        "target_grade": "G4",
        "title": "Silent Final E — Jobs 5–9 (Plurals, Length, Voiced TH, Meaning & Unseen)",
        "rule_statement": "Silent E can prevent singular S words from looking plural (12.5), lengthen tiny words (12.6), voice TH to /TH/ (12.7), clarify meaning/homophones (12.8), or appear for an unseen reason (12.9).",
        "otis_tip": "Not every silent E makes a long vowel! It keeps singular S words like house or goose from looking plural, turns TH into voiced /TH/ (breathe, bathe), or separates homophones like ore vs. or.",
        "say_to_spell_examples": [
            {"word": "breathe", "syllables": "breathe", "cue": "Silent E makes TH voiced /TH/ (vs. noun breath)"},
            {"word": "house", "syllables": "house", "cue": "Silent E keeps singular S word from looking plural"},
        ],
        "exceptions_note": "Job 12.9 covers a small set with unseen historical reasons (come, some, done, were, where, giraffe).",
        "dialect_note": "Same core jobs across US and UK English.",
        "sort_order": 19,
    },
    {
        "lesson_id": "L2_20",
        "lesson_number": 20,
        "rule_codes": ["Rule 13"],
        "grade_band": "upper",
        "target_grade": "G4-G5",
        "title": "Adding Suffixes to Silent Final E Words",
        "rule_statement": "Drop the silent final E when adding a vowel suffix only if it is allowed by other spelling rules.",
        "otis_tip": "Ask two questions: (1) Does the suffix start with a vowel? (2) Does dropping E keep C soft (/s/) or G soft (/j/)? If BOTH are YES, drop E; if either is NO (courageous, noticeable), keep E.",
        "say_to_spell_examples": [
            {"word": "noticing", "syllables": "no-tic-ing", "cue": "Vowel suffix -ing keeps C before I -> drop E"},
            {"word": "courageous", "syllables": "cour-a-geous", "cue": "Keep E before -ous so G stays /j/"},
        ],
        "exceptions_note": "Exceptions include truly, duly, argument, awful, ninth, wholly, mileage, dyeing, singeing.",
        "dialect_note": "US drops E in judgment/acknowledgment; UK retains E in judgement/acknowledgement.",
        "sort_order": 20,
    },
    {
        "lesson_id": "L2_21",
        "lesson_number": 21,
        "rule_codes": ["Rule 14"],
        "grade_band": "upper",
        "target_grade": "G5-G6",
        "title": "Doubling Consonants & Accented Syllables (1V + 1C)",
        "rule_statement": "Double the last consonant when adding a vowel suffix to words ending in one vowel followed by one consonant, only if the syllable before the suffix is accented.",
        "otis_tip": "Put your hand under your chin to feel where the word's stress falls. Double the final consonant before a vowel suffix ONLY when the base ends in 1 vowel + 1 consonant AND the syllable right before the suffix is accented (be-GIN-ning vs. O-pen-ing).",
        "say_to_spell_examples": [
            {"word": "beginning", "syllables": "be-gin-ning", "cue": "Stress on GIN before -ing -> double N"},
            {"word": "opening", "syllables": "o-pen-ing", "cue": "Stress on O (not pen) -> single N"},
        ],
        "exceptions_note": "Do not double X (/ks/) or W/Y vowel teams, or before -ic, -ify, -ity (magnetic, normality). Exception: excellent.",
        "dialect_note": "UK often doubles final L even in unaccented syllables (travelled, signalling); US uses single L (traveled, signaling).",
        "sort_order": 21,
    },
    {
        "lesson_id": "L2_22",
        "lesson_number": 22,
        "rule_codes": ["Rule 15", "Rule 16"],
        "grade_band": "upper",
        "target_grade": "G4-G5",
        "title": "Single Vowel Y + Suffixes & No Double I",
        "rule_statement": "Single vowel Y changes to I when adding any ending, unless the ending begins with I. Two I's cannot be next to one another in English words.",
        "otis_tip": "Change single vowel Y to I before any ending (business, happiness, tried) EXCEPT when the ending starts with I (studying, crying), because two I's cannot sit together. Multi-letter ay/ey/oy keep Y.",
        "say_to_spell_examples": [
            {"word": "business", "syllables": "busi-ness", "cue": "Single Y -> I before -ness"},
            {"word": "studying", "syllables": "stud-y-ing", "cue": "Keep Y because -ing starts with I"},
        ],
        "exceptions_note": "A few 1-syllable words retain Y (shyly, dryness, buyer); rare foreign/loan words have double I (skiing, radii, Hawaii).",
        "dialect_note": "Some words allow variant Y/I forms (drier/dryer, flier/flyer).",
        "sort_order": 22,
    },
    {
        "lesson_id": "L2_23",
        "lesson_number": 23,
        "rule_codes": ["Rule 17", "Rule 18"],
        "grade_band": "upper",
        "target_grade": "G5-G6",
        "title": "Latin Spellings of /sh/ (TI, CI, SI vs. SH & CH)",
        "rule_statement": "TI, CI, and SI are used only at the beginning of any syllable after the first one. SH spells /sh/ at the beginning of a base word, at the end of a syllable, and in -ship (never after syllable 1 except -ship).",
        "otis_tip": "Use SH at the start of a base word or end of a syllable (finish, friendship). Use TI, CI, or SI (also /zh/ in SI) only at the start of a syllable AFTER the first—matching roots ending in T (TI), C (CI), or S/D (SI).",
        "say_to_spell_examples": [
            {"word": "confidential", "syllables": "con-fi-den-tial", "cue": "Root confident ends in T -> TI"},
            {"word": "physician", "syllables": "phy-si-cian", "cue": "Root physic ends in C -> CI"},
        ],
        "exceptions_note": "Exceptions with SH after syllable 1: marshal, banshee. French CH can also spell /sh/ (chef, machine).",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 23,
    },
    {
        "lesson_id": "L2_24",
        "lesson_number": 24,
        "rule_codes": ["Rule 23", "Rule 24", "Rule 28"],
        "grade_band": "upper",
        "target_grade": "G4-G5",
        "title": "AL- and -FUL (One L) & GH Phonograms",
        "rule_statement": "Al- is a prefix and -ful is a suffix written with one L when added to another syllable. Phonograms ending in GH (AUGH, EIGH, IGH, OUGH) appear only at the end of a base word or before T, and are silent or /f/.",
        "otis_tip": "Prefix al- (almost, always) and suffix -ful (beautiful, helpful) use one L—unlike full compound words (allspice, fullback). GH phonograms sit at the end of a base word or before T and are usually silent (night, weigh) or /f/ (rough, cough).",
        "say_to_spell_examples": [
            {"word": "beautiful", "syllables": "beau-ti-ful", "cue": "Suffix -ful uses one L; beauty Y -> I"},
            {"word": "rough", "syllables": "rough", "cue": "OUGH at end of base word says /ŭf/"},
        ],
        "exceptions_note": "Four two-word phrases stay separate in formal writing: all right, all wrong, all day, all clear.",
        "dialect_note": "Same across US and UK English.",
        "sort_order": 24,
    },
]

FALLBACK_QUESTIONS = [
    {
        "question_id": "Q2_0001",
        "lesson_id": "L2_01",
        "question_type": "mcq",
        "prompt": "[Soft vs. Hard C (and Adding K)] Which one is spelled correctly?",
        "options": ["circus", "sircus", "kircus", "cirkus"],
        "correct_answer": "circus",
        "explanation": "C always softens to /s/ when followed by E, I, or Y. Otherwise, C says /k/. Example: 'circus' (C before I = /s/, C before U = /k/).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0002",
        "lesson_id": "L2_01",
        "question_type": "true_false",
        "prompt": "True or False: 'picnicking' illustrates Soft vs. Hard C (and Adding K).",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'picnicking' — Add K to keep /k/ before I.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0003",
        "lesson_id": "L2_01",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'circus'",
        "options": [],
        "correct_answer": "circus",
        "explanation": "Spell 'circus' using the rule: C always softens to /s/ when followed by E, I, or Y. Otherwise, C says /k/.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0004",
        "lesson_id": "L2_02",
        "question_type": "mcq",
        "prompt": "[Soft vs. Hard G] Which one is spelled correctly?",
        "options": ["giant", "jiant", "gyant", "gient"],
        "correct_answer": "giant",
        "explanation": "G may soften to /j/ only when followed by E, I, or Y. Otherwise, G says /g/. Example: 'giant' (G before I = /j/).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0005",
        "lesson_id": "L2_02",
        "question_type": "true_false",
        "prompt": "True or False: 'gift' illustrates Soft vs. Hard G.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'gift' — G before I keeps hard /g/.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0006",
        "lesson_id": "L2_02",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'giant'",
        "options": [],
        "correct_answer": "giant",
        "explanation": "Spell 'giant' using the rule: G may soften to /j/ only when followed by E, I, or Y. Otherwise, G says /g/.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0007",
        "lesson_id": "L2_03",
        "question_type": "mcq",
        "prompt": "[No Endings in I, U, V, or J] Which one is spelled correctly?",
        "options": ["tray", "trai", "trau", "trae"],
        "correct_answer": "tray",
        "explanation": "English words do not end in I, U, V, or J. Example: 'tray' (AY at end of word instead of AI).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0008",
        "lesson_id": "L2_03",
        "question_type": "true_false",
        "prompt": "True or False: 'saw' illustrates No Endings in I, U, V, or J.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'saw' — AW at end of word instead of AU.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0009",
        "lesson_id": "L2_03",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'tray'",
        "options": [],
        "correct_answer": "tray",
        "explanation": "Spell 'tray' using the rule: English words do not end in I, U, V, or J.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0010",
        "lesson_id": "L2_04",
        "question_type": "mcq",
        "prompt": "[A, E, O, U at the End of a Syllable] Which one is spelled correctly?",
        "options": ["robot", "robbot", "rowbot", "robbit"],
        "correct_answer": "robot",
        "explanation": "A, E, O, U usually say their names at the end of a syllable. Example: 'robot' (O at end of first syllable says /ō/).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0011",
        "lesson_id": "L2_04",
        "question_type": "true_false",
        "prompt": "True or False: 'dinner' illustrates A, E, O, U at the End of a Syllable.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'dinner' — Split between NN so I is in the middle (/ĭ/).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0012",
        "lesson_id": "L2_04",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'robot'",
        "options": [],
        "correct_answer": "robot",
        "explanation": "Spell 'robot' using the rule: A, E, O, U usually say their names at the end of a syllable.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0013",
        "lesson_id": "L2_05",
        "question_type": "mcq",
        "prompt": "[One-Syllable Words Ending in Single Vowel Y] Which one is spelled correctly?",
        "options": ["try", "tri", "trie", "trye"],
        "correct_answer": "try",
        "explanation": "When a one-syllable word ends in a single vowel Y, it says /ī/. Example: 'try' (Single vowel Y at end of 1-syllable word = /ī/).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0014",
        "lesson_id": "L2_05",
        "question_type": "true_false",
        "prompt": "True or False: 'fly' illustrates One-Syllable Words Ending in Single Vowel Y.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'fly' — Single vowel Y at end of 1-syllable word = /ī/.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0015",
        "lesson_id": "L2_05",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'try'",
        "options": [],
        "correct_answer": "try",
        "explanation": "Spell 'try' using the rule: When a one-syllable word ends in a single vowel Y, it says /ī/.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0016",
        "lesson_id": "L2_06",
        "question_type": "mcq",
        "prompt": "[Spelling /ā/ at the End of a Base Word (AY vs. EY)] Which one is spelled correctly?",
        "options": ["dismay", "dismai", "dismey", "dismae"],
        "correct_answer": "dismay",
        "explanation": "AY usually spells the sound /ā/ at the end of a base word. Example: 'dismay' (AY spells /ā/ at end of base word).",
        "rule_note": "G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0017",
        "lesson_id": "L2_06",
        "question_type": "true_false",
        "prompt": "True or False: 'they' illustrates Spelling /ā/ at the End of a Base Word (AY vs. EY).",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'they' — EY spells /ā/ in this common word.",
        "rule_note": "G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0018",
        "lesson_id": "L2_06",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'dismay'",
        "options": [],
        "correct_answer": "dismay",
        "explanation": "Spell 'dismay' using the rule: AY usually spells the sound /ā/ at the end of a base word.",
        "rule_note": "G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0019",
        "lesson_id": "L2_07",
        "question_type": "mcq",
        "prompt": "[Single A at the End of a Word] Which one is spelled correctly?",
        "options": ["zebra", "zeebra", "zebbra", "zebrah"],
        "correct_answer": "zebra",
        "explanation": "When a word ends with the phonogram A, it says /ä/. Example: 'zebra' (Final A says /ä/).",
        "rule_note": "G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0020",
        "lesson_id": "L2_07",
        "question_type": "true_false",
        "prompt": "True or False: 'panda' illustrates Single A at the End of a Word.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'panda' — Final A says /ä/.",
        "rule_note": "G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0021",
        "lesson_id": "L2_07",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'zebra'",
        "options": [],
        "correct_answer": "zebra",
        "explanation": "Spell 'zebra' using the rule: When a word ends with the phonogram A, it says /ä/.",
        "rule_note": "G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0022",
        "lesson_id": "L2_08",
        "question_type": "mcq",
        "prompt": "[Q Always Needs U (QU)] Which one is spelled correctly?",
        "options": ["queen", "kween", "cween", "qween"],
        "correct_answer": "queen",
        "explanation": "Q always needs a U; therefore, U is not a vowel here. Example: 'queen' (QU says /kw/; EE is the vowel).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0023",
        "lesson_id": "L2_08",
        "question_type": "true_false",
        "prompt": "True or False: 'quit' illustrates Q Always Needs U (QU).",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'quit' — QU says /kw/; I is the short vowel.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0024",
        "lesson_id": "L2_08",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'queen'",
        "options": [],
        "correct_answer": "queen",
        "explanation": "Spell 'queen' using the rule: Q always needs a U; therefore, U is not a vowel here.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0025",
        "lesson_id": "L2_09",
        "question_type": "mcq",
        "prompt": "[Silent Final E — Job 1: Long Vowel] Which one is spelled correctly?",
        "options": ["cape", "kape", "caip", "cayp"],
        "correct_answer": "cape",
        "explanation": "The vowel says its name because of the E. Example: 'cape' (Silent E makes A say /ā/).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0026",
        "lesson_id": "L2_09",
        "question_type": "true_false",
        "prompt": "True or False: 'home' illustrates Silent Final E — Job 1: Long Vowel.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'home' — Silent E makes O say /ō/.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0027",
        "lesson_id": "L2_09",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'cape'",
        "options": [],
        "correct_answer": "cape",
        "explanation": "Spell 'cape' using the rule: The vowel says its name because of the E.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0028",
        "lesson_id": "L2_10",
        "question_type": "mcq",
        "prompt": "[Silent Final E — Job 2: No V or U at the End] Which one is spelled correctly?",
        "options": ["give", "giv", "givv", "giff"],
        "correct_answer": "give",
        "explanation": "English words do not end in V or U. Example: 'give' (Silent E prevents ending in V).",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0029",
        "lesson_id": "L2_10",
        "question_type": "true_false",
        "prompt": "True or False: 'blue' illustrates Silent Final E — Job 2: No V or U at the End.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'blue' — Silent E prevents ending in U.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0030",
        "lesson_id": "L2_10",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'give'",
        "options": [],
        "correct_answer": "give",
        "explanation": "Spell 'give' using the rule: English words do not end in V or U.",
        "rule_note": "G1-G2 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0031",
        "lesson_id": "L2_11",
        "question_type": "mcq",
        "prompt": "[Silent Final E — Job 3: Soft C and Soft G] Which one is spelled correctly?",
        "options": ["voice", "voyce", "vois", "voise"],
        "correct_answer": "voice",
        "explanation": "The C says /s/ and the G says /j/ because of the E. Example: 'voice' (Silent E keeps C soft /s/).",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0032",
        "lesson_id": "L2_11",
        "question_type": "true_false",
        "prompt": "True or False: 'cage' illustrates Silent Final E — Job 3: Soft C and Soft G.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'cage' — Silent E makes G say /j/.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0033",
        "lesson_id": "L2_11",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'voice'",
        "options": [],
        "correct_answer": "voice",
        "explanation": "Spell 'voice' using the rule: The C says /s/ and the G says /j/ because of the E.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0034",
        "lesson_id": "L2_12",
        "question_type": "mcq",
        "prompt": "[Silent Final E — Job 4: Every Syllable Needs a Vowel] Which one is spelled correctly?",
        "options": ["table", "tabel", "tabul", "tabl"],
        "correct_answer": "table",
        "explanation": "Every syllable must have a written vowel. Example: 'table' (Silent E gives the -ble syllable a written vowel).",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0035",
        "lesson_id": "L2_12",
        "question_type": "true_false",
        "prompt": "True or False: 'puddle' illustrates Silent Final E — Job 4: Every Syllable Needs a Vowel.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'puddle' — Silent E gives the -dle syllable a written vowel.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0036",
        "lesson_id": "L2_12",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'table'",
        "options": [],
        "correct_answer": "table",
        "explanation": "Spell 'table' using the rule: Every syllable must have a written vowel.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0037",
        "lesson_id": "L2_13",
        "question_type": "mcq",
        "prompt": "[Past Tense -ED Sounds (/ĕd-d-t/) & Irregulars] Which one is spelled correctly?",
        "options": ["planted", "plantid", "plantd", "plantad"],
        "correct_answer": "planted",
        "explanation": "To make a verb past tense, add -ED unless it is irregular. -ED forms another syllable when the base ends in /d/ or /t/; otherwise it says /d/ or /t/. Example: 'planted' (Base ends in /t/ -> -ED adds syllable /ĕd/).",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0038",
        "lesson_id": "L2_13",
        "question_type": "true_false",
        "prompt": "True or False: 'jumped' illustrates Past Tense -ED Sounds (/ĕd-d-t/) & Irregulars.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'jumped' — Base ends in unvoiced /p/ -> -ED says /t/.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0039",
        "lesson_id": "L2_13",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'planted'",
        "options": [],
        "correct_answer": "planted",
        "explanation": "Spell 'planted' using the rule: To make a verb past tense, add -ED unless it is irregular. -ED forms another syllable when the base ends in /d/ or /t/; otherwise it says /d/ or /t/.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0040",
        "lesson_id": "L2_14",
        "question_type": "mcq",
        "prompt": "[Plurals & 3rd-Person Verbs (-S vs. -ES)] Which one is spelled correctly?",
        "options": ["boxes", "boxs", "boxez", "boxies"],
        "correct_answer": "boxes",
        "explanation": "Add -S unless the word hisses or changes, then add -ES (with occasional no-change/irregular nouns and 4 irregular 3rd-person verbs). Example: 'boxes' (Ends in hissing /ks/ -> add -ES).",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0041",
        "lesson_id": "L2_14",
        "question_type": "true_false",
        "prompt": "True or False: 'babies' illustrates Plurals & 3rd-Person Verbs (-S vs. -ES).",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'babies' — Y changes to I before -ES.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0042",
        "lesson_id": "L2_14",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'boxes'",
        "options": [],
        "correct_answer": "boxes",
        "explanation": "Spell 'boxes' using the rule: Add -S unless the word hisses or changes, then add -ES (with occasional no-change/irregular nouns and 4 irregular 3rd-person verbs).",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0043",
        "lesson_id": "L2_15",
        "question_type": "mcq",
        "prompt": "[Short-Vowel Endings (DGE, CK, TCH), Z & F/L/S Doubling] Which one is spelled correctly?",
        "options": ["badge", "baje", "badg", "badje"],
        "correct_answer": "badge",
        "explanation": "DGE and CK follow a single short vowel; TCH follows a single non-long vowel; Z (never S) starts /z/; F, L, S often double after a single vowel at word end. Example: 'badge' (Single short vowel /ă/ -> DGE).",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0044",
        "lesson_id": "L2_15",
        "question_type": "true_false",
        "prompt": "True or False: 'zipper' illustrates Short-Vowel Endings (DGE, CK, TCH), Z & F/L/S Doubling.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'zipper' — Z (never S) spells /z/ at start of base word.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0045",
        "lesson_id": "L2_15",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'badge'",
        "options": [],
        "correct_answer": "badge",
        "explanation": "Spell 'badge' using the rule: DGE and CK follow a single short vowel; TCH follows a single non-long vowel; Z (never S) starts /z/; F, L, S often double after a single vowel at word end.",
        "rule_note": "G2-G3 (lower)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0046",
        "lesson_id": "L2_16",
        "question_type": "mcq",
        "prompt": "[I and Y at the End of a Syllable] Which one is spelled correctly?",
        "options": ["clinic", "clinik", "clynic", "klinic"],
        "correct_answer": "clinic",
        "explanation": "I and Y may say /ĭ/ or /ī/ at the end of a syllable. Example: 'clinic' (I at end of first syllable = /ĭ/).",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0047",
        "lesson_id": "L2_16",
        "question_type": "true_false",
        "prompt": "True or False: 'violin' illustrates I and Y at the End of a Syllable.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'violin' — I at end of first syllable = /ī/.",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0048",
        "lesson_id": "L2_16",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'clinic'",
        "options": [],
        "correct_answer": "clinic",
        "explanation": "Spell 'clinic' using the rule: I and Y may say /ĭ/ or /ī/ at the end of a syllable.",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0049",
        "lesson_id": "L2_17",
        "question_type": "mcq",
        "prompt": "[Y vs. I Saying /ē/ in Multisyllable Words] Which one is spelled correctly?",
        "options": ["radius", "radeus", "radious", "radias"],
        "correct_answer": "radius",
        "explanation": "Y says /ē/ only at the end of a multisyllable base word. I says /ē/ at the end of a syllable followed by a vowel and at the end of foreign words. Example: 'radius' (I at syllable end before vowel U = /ē/).",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0050",
        "lesson_id": "L2_17",
        "question_type": "true_false",
        "prompt": "True or False: 'ability' illustrates Y vs. I Saying /ē/ in Multisyllable Words.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'ability' — Y at end of multisyllable base = /ē/.",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0051",
        "lesson_id": "L2_17",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'radius'",
        "options": [],
        "correct_answer": "radius",
        "explanation": "Spell 'radius' using the rule: Y says /ē/ only at the end of a multisyllable base word. I says /ē/ at the end of a syllable followed by a vowel and at the end of foreign words.",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0052",
        "lesson_id": "L2_18",
        "question_type": "mcq",
        "prompt": "[I and O Before Two Consonants] Which one is spelled correctly?",
        "options": ["bold", "bowld", "bolld", "bould"],
        "correct_answer": "bold",
        "explanation": "I and O may say /ī/ and /ō/ when followed by two consonants. Example: 'bold' (O before LD says /ō/).",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0053",
        "lesson_id": "L2_18",
        "question_type": "true_false",
        "prompt": "True or False: 'pint' illustrates I and O Before Two Consonants.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'pint' — I before NT says /ī/.",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0054",
        "lesson_id": "L2_18",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'bold'",
        "options": [],
        "correct_answer": "bold",
        "explanation": "Spell 'bold' using the rule: I and O may say /ī/ and /ō/ when followed by two consonants.",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0055",
        "lesson_id": "L2_19",
        "question_type": "mcq",
        "prompt": "[Silent Final E — Jobs 5–9 (Plurals, Length, Voiced TH, Meaning & Unseen)] Which one is spelled correctly?",
        "options": ["breathe", "breeth", "breethe", "brethe"],
        "correct_answer": "breathe",
        "explanation": "Silent E can prevent singular S words from looking plural (12.5), lengthen tiny words (12.6), voice TH to /TH/ (12.7), clarify meaning/homophones (12.8), or appear for an unseen reason (12.9). Example: 'breathe' (Silent E makes TH voiced /TH/ (vs. noun breath)).",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0056",
        "lesson_id": "L2_19",
        "question_type": "true_false",
        "prompt": "True or False: 'house' illustrates Silent Final E — Jobs 5–9 (Plurals, Length, Voiced TH, Meaning & Unseen).",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'house' — Silent E keeps singular S word from looking plural.",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0057",
        "lesson_id": "L2_19",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'breathe'",
        "options": [],
        "correct_answer": "breathe",
        "explanation": "Spell 'breathe' using the rule: Silent E can prevent singular S words from looking plural (12.5), lengthen tiny words (12.6), voice TH to /TH/ (12.7), clarify meaning/homophones (12.8), or appear for an unseen reason (12.9).",
        "rule_note": "G4 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0058",
        "lesson_id": "L2_20",
        "question_type": "mcq",
        "prompt": "[Adding Suffixes to Silent Final E Words] Which one is spelled correctly?",
        "options": ["noticing", "noticeing", "notiseing", "notising"],
        "correct_answer": "noticing",
        "explanation": "Drop the silent final E when adding a vowel suffix only if it is allowed by other spelling rules. Example: 'noticing' (Vowel suffix -ing keeps C before I -> drop E).",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0059",
        "lesson_id": "L2_20",
        "question_type": "true_false",
        "prompt": "True or False: 'courageous' illustrates Adding Suffixes to Silent Final E Words.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'courageous' — Keep E before -ous so G stays /j/.",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0060",
        "lesson_id": "L2_20",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'noticing'",
        "options": [],
        "correct_answer": "noticing",
        "explanation": "Spell 'noticing' using the rule: Drop the silent final E when adding a vowel suffix only if it is allowed by other spelling rules.",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0061",
        "lesson_id": "L2_21",
        "question_type": "mcq",
        "prompt": "[Doubling Consonants & Accented Syllables (1V + 1C)] Which one is spelled correctly?",
        "options": ["beginning", "begining", "beginnig", "beggining"],
        "correct_answer": "beginning",
        "explanation": "Double the last consonant when adding a vowel suffix to words ending in one vowel followed by one consonant, only if the syllable before the suffix is accented. Example: 'beginning' (Stress on GIN before -ing -> double N).",
        "rule_note": "G5-G6 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0062",
        "lesson_id": "L2_21",
        "question_type": "true_false",
        "prompt": "True or False: 'opening' illustrates Doubling Consonants & Accented Syllables (1V + 1C).",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'opening' — Stress on O (not pen) -> single N.",
        "rule_note": "G5-G6 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0063",
        "lesson_id": "L2_21",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'beginning'",
        "options": [],
        "correct_answer": "beginning",
        "explanation": "Spell 'beginning' using the rule: Double the last consonant when adding a vowel suffix to words ending in one vowel followed by one consonant, only if the syllable before the suffix is accented.",
        "rule_note": "G5-G6 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0064",
        "lesson_id": "L2_22",
        "question_type": "mcq",
        "prompt": "[Single Vowel Y + Suffixes & No Double I] Which one is spelled correctly?",
        "options": ["business", "bizness", "busines", "bisiness"],
        "correct_answer": "business",
        "explanation": "Single vowel Y changes to I when adding any ending, unless the ending begins with I. Two I's cannot be next to one another in English words. Example: 'business' (Single Y -> I before -ness).",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0065",
        "lesson_id": "L2_22",
        "question_type": "true_false",
        "prompt": "True or False: 'studying' illustrates Single Vowel Y + Suffixes & No Double I.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'studying' — Keep Y because -ing starts with I.",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0066",
        "lesson_id": "L2_22",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'business'",
        "options": [],
        "correct_answer": "business",
        "explanation": "Spell 'business' using the rule: Single vowel Y changes to I when adding any ending, unless the ending begins with I. Two I's cannot be next to one another in English words.",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0067",
        "lesson_id": "L2_23",
        "question_type": "mcq",
        "prompt": "[Latin Spellings of /sh/ (TI, CI, SI vs. SH & CH)] Which one is spelled correctly?",
        "options": ["confidential", "confidenshal", "confidencial", "confidensial"],
        "correct_answer": "confidential",
        "explanation": "TI, CI, and SI are used only at the beginning of any syllable after the first one. SH spells /sh/ at the beginning of a base word, at the end of a syllable, and in -ship (never after syllable 1 except -ship). Example: 'confidential' (Root confident ends in T -> TI).",
        "rule_note": "G5-G6 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0068",
        "lesson_id": "L2_23",
        "question_type": "true_false",
        "prompt": "True or False: 'physician' illustrates Latin Spellings of /sh/ (TI, CI, SI vs. SH & CH).",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'physician' — Root physic ends in C -> CI.",
        "rule_note": "G5-G6 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0069",
        "lesson_id": "L2_23",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'confidential'",
        "options": [],
        "correct_answer": "confidential",
        "explanation": "Spell 'confidential' using the rule: TI, CI, and SI are used only at the beginning of any syllable after the first one. SH spells /sh/ at the beginning of a base word, at the end of a syllable, and in -ship (never after syllable 1 except -ship).",
        "rule_note": "G5-G6 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0070",
        "lesson_id": "L2_24",
        "question_type": "mcq",
        "prompt": "[AL- and -FUL (One L) & GH Phonograms] Which one is spelled correctly?",
        "options": ["beautiful", "beautifull", "beutiful", "beautyful"],
        "correct_answer": "beautiful",
        "explanation": "Al- is a prefix and -ful is a suffix written with one L when added to another syllable. Phonograms ending in GH (AUGH, EIGH, IGH, OUGH) appear only at the end of a base word or before T, and are silent or /f/. Example: 'beautiful' (Suffix -ful uses one L; beauty Y -> I).",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0071",
        "lesson_id": "L2_24",
        "question_type": "true_false",
        "prompt": "True or False: 'rough' illustrates AL- and -FUL (One L) & GH Phonograms.",
        "options": ["True", "False"],
        "correct_answer": "True",
        "explanation": "True: 'rough' — OUGH at end of base word says /ŭf/.",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
    {
        "question_id": "Q2_0072",
        "lesson_id": "L2_24",
        "question_type": "fill_blank",
        "prompt": "Type the spelling of this lesson word: 'beautiful'",
        "options": [],
        "correct_answer": "beautiful",
        "explanation": "Spell 'beautiful' using the rule: Al- is a prefix and -ful is a suffix written with one L when added to another syllable. Phonograms ending in GH (AUGH, EIGH, IGH, OUGH) appear only at the end of a base word or before T, and are silent or /f/.",
        "rule_note": "G4-G5 (upper)",
        "xp_value": 5,
    },
]


@st.cache_data(ttl=600)
def fetch_phonograms(_supabase):
    if _supabase is None:
        return []
    try:
        res = _supabase.table("phonograms").select("*").order("sort_order").execute()
        return res.data or []
    except Exception:
        return []


@st.cache_data(ttl=600)
def fetch_spelling_lessons(_supabase, grade_band: str):
    rows = []
    if _supabase is not None:
        try:
            query = _supabase.table("spelling_lessons").select("*").order("sort_order")
            if grade_band in LEVEL_LABELS:
                query = query.in_("grade_band", list(levels_in(grade_band)))
            res = query.execute()
            rows = res.data or []
        except Exception:
            rows = []

    if not rows:
        rows = [l for l in FALLBACK_LESSONS if l.get("grade_band") in levels_in(grade_band)]
    rows = [l for l in rows if spelling_fits(l, grade_band)]
    return sorted(rows, key=lambda x: x.get("sort_order", 999))


@st.cache_data(ttl=600)
def fetch_lesson_questions(_supabase, lesson_id: str):
    rows = []
    if _supabase is not None:
        try:
            res = (
                _supabase.table("spelling_questions")
                .select("*")
                .eq("lesson_id", lesson_id)
                .execute()
            )
            rows = res.data or []
        except Exception:
            rows = []

    if not rows:
        rows = [q for q in FALLBACK_QUESTIONS if q.get("lesson_id") == lesson_id]
    return rows


# ----------------------------------------------------------------------------
# Lesson pictures & clips (Supabase Storage)
# ----------------------------------------------------------------------------
# Bucket layout:   <MEDIA_BUCKET>/<IMAGE_FOLDER>/i01.jpg   (picture for lesson 1)
#                  <MEDIA_BUCKET>/<CLIP_FOLDER>/cl01.mp4   (clip for lesson 1)
MEDIA_BUCKET = "spelling-media"   # <-- change to your bucket's name
IMAGE_FOLDER = "images"           # <-- change to your picture folder's name
CLIP_FOLDER = "clips"             # <-- change to your clip folder's name
# Storage file names are case-sensitive, so every spelling of the extension is tried.
IMAGE_PREFIX, IMAGE_EXTS = "i", (".jpg", ".JPG", ".jpeg", ".JPEG")
CLIP_PREFIX, CLIP_EXTS = "cl", (".mp4", ".MP4")
MEDIA_BUCKET_IS_PUBLIC = True     # False -> short-lived signed links are used instead


@st.cache_data(ttl=60, show_spinner=False)
def _list_media_folder(_supabase, folder: str) -> dict:
    """One call per folder: {lowercase file stem: real file name}. Empty if anything goes wrong."""
    if _supabase is None:
        return {}
    try:
        items = _supabase.storage.from_(MEDIA_BUCKET).list(folder, {"limit": 1000}) or []
    except Exception as exc:
        print(f"[otis] spelling media: could not list '{folder}': {exc}")
        return {}
    found = {}
    for item in items:
        name = str(item.get("name", ""))
        stem, dot, _ext = name.rpartition(".")
        if dot and stem:
            found[stem.lower()] = name
    return found


def _media_url(_supabase, folder: str, filename: str):
    path = f"{folder}/{filename}"
    try:
        bucket = _supabase.storage.from_(MEDIA_BUCKET)
        if MEDIA_BUCKET_IS_PUBLIC:
            return bucket.get_public_url(path)
        signed = bucket.create_signed_url(path, 3600)
        return signed.get("signedURL") or signed.get("signedUrl")
    except Exception as exc:
        print(f"[otis] spelling media: no link for '{path}': {exc}")
        return None


@st.cache_data(ttl=60, show_spinner=False)
def _url_exists(url: str) -> bool:
    """True if the file at a public URL really exists (works without any Storage policy)."""
    import urllib.request
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=5) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def _find_media(supabase, folder: str, prefix: str, exts: tuple, num: int):
    stem = f"{prefix}{num:02d}"
    if MEDIA_BUCKET_IS_PUBLIC:
        # Public bucket: build the link and check the file is really there.
        # (Listing a folder needs a Storage policy even on public buckets, so we avoid it.)
        if supabase is None:
            return None
        for ext in exts:
            try:
                url = supabase.storage.from_(MEDIA_BUCKET).get_public_url(f"{folder}/{stem}{ext}")
            except Exception as exc:
                print(f"[otis] spelling media: no public url for {folder}/{stem}{ext}: {exc}")
                return None
            if isinstance(url, str) and url.endswith("?"):
                url = url[:-1]
            if url and _url_exists(url):
                return url
        return None
    # Private bucket: list the folder, then make a signed link.
    name = _list_media_folder(supabase, folder).get(stem)
    if name and name.lower().endswith(tuple(e.lower() for e in exts)):
        return _media_url(supabase, folder, name)
    return None


def get_lesson_media(supabase, lesson_number) -> dict:
    """Return {'image': url or None, 'clip': url or None} for a lesson number."""
    try:
        num = int(lesson_number)
    except (TypeError, ValueError):
        return {"image": None, "clip": None}
    return {
        "image": _find_media(supabase, IMAGE_FOLDER, IMAGE_PREFIX, IMAGE_EXTS, num),
        "clip": _find_media(supabase, CLIP_FOLDER, CLIP_PREFIX, CLIP_EXTS, num),
    }


def _media_body(kind: str, url: str):
    if kind == "image":
        st.image(url, use_container_width=True)
    else:
        st.video(url)


def _open_media(kind: str, url: str, title: str):
    """Show the picture or clip in a pop-up window (older Streamlit: inline)."""
    if hasattr(st, "dialog"):
        try:
            deco = st.dialog(title, width="large")
        except TypeError:
            deco = st.dialog(title)

        @deco
        def _dlg():
            _media_body(kind, url)

        _dlg()
        return True
    return False


def _render_lesson_media(supabase, lesson):
    media = get_lesson_media(supabase, lesson.get("lesson_number"))
    lesson_id = lesson.get("lesson_id", "x")
    open_key = f"sp_media_open_{lesson_id}"
    col_img, col_clip = st.columns(2)
    with col_img:
        if media["image"]:
            if st.button("🖼️ See the picture", key=f"sp_img_btn_{lesson_id}", use_container_width=True):
                if not _open_media("image", media["image"], f"🖼️ {lesson.get('title', 'Picture')}"):
                    st.session_state[open_key] = "image"
        else:
            st.button("🖼️ Picture coming soon", key=f"sp_img_btn_{lesson_id}", disabled=True, use_container_width=True)
    with col_clip:
        if media["clip"]:
            if st.button("🎬 Watch the clip", key=f"sp_clip_btn_{lesson_id}", use_container_width=True):
                if not _open_media("clip", media["clip"], f"🎬 {lesson.get('title', 'Clip')}"):
                    st.session_state[open_key] = "clip"
        else:
            st.button("🎬 Clip coming soon", key=f"sp_clip_btn_{lesson_id}", disabled=True, use_container_width=True)

    # Fallback for older Streamlit versions without pop-up windows
    shown = st.session_state.get(open_key)
    if shown and not hasattr(st, "dialog") and media.get(shown):
        _media_body(shown, media[shown])
        if st.button("Close", key=f"sp_media_close_{lesson_id}"):
            st.session_state.pop(open_key, None)
            st.rerun()


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def _html(markup: str):
    st.markdown(markup, unsafe_allow_html=True)


def _stars(ratio: float) -> str:
    n = 3 if ratio >= 0.9 else 2 if ratio >= 0.7 else 1 if ratio >= 0.4 else 0
    return "⭐" * n + "☆" * (3 - n)


def _parse_json_field(value, default):
    if value is None:
        return default
    if isinstance(value, (list, dict)):
        return value
    text = str(value).strip()
    if not text:
        return default
    try:
        return json.loads(text)
    except Exception:
        return default


def _award_spelling_xp(supabase, user_id: str, lesson, score: int, total: int, award_xp=None, log_activity=None) -> int:
    """Save the child's spelling progress, pay XP, and log the attempt. Returns the XP paid.

    XP is paid only for words beyond the child's best score on this lesson, so repeating a lesson can't farm
    XP. The saved best score and 'completed' mark never go down. XP goes through the app's award function, so it
    lands in the child's account (and so do the activity and the badges that depend on it)."""
    lesson_id = lesson["lesson_id"]
    prev_best, prev_done = 0, False
    if supabase is not None and user_id:
        try:
            res = (
                supabase.table("spelling_progress").select("best_score,completed")
                .eq("user_id", user_id).eq("lesson_id", lesson_id).execute()
            )
            if res.data:
                prev_best = int(res.data[0].get("best_score") or 0)
                prev_done = bool(res.data[0].get("completed"))
        except Exception as exc:
            print(f"[otis] spelling: could not read earlier progress: {exc}")
        try:
            supabase.table("spelling_progress").upsert(
                {
                    "user_id": user_id,
                    "lesson_id": lesson_id,
                    "best_score": max(score, prev_best),
                    "total_questions": total,
                    "completed": prev_done or (total > 0 and score / total >= 0.8),
                },
                on_conflict="user_id,lesson_id",
            ).execute()
        except Exception as exc:
            print(f"[otis] spelling progress not synced: {exc}")
            st.warning("Your progress is saved on this device for now. It will sync when you are connected.")

    xp = max(0, score - prev_best) * PRACTICE_XP
    if xp > 0:
        if callable(award_xp):
            award_xp(xp)
        else:
            st.session_state["xp"] = st.session_state.get("xp", 0) + xp
    if callable(log_activity):
        log_activity(
            "quiz", "Spelling & Phonics", f"Lesson {lesson.get('lesson_number')}: {lesson.get('title')}",
            score_or_grade=f"{score}/{total}", genre_or_skill=str(lesson.get("grade_band") or ""), xp_earned=xp,
        )
    return xp


def render_phonogram_explorer(supabase, grade_band: str):
    st.subheader("🔤 Otis's Phonogram Sound Cards")
    st.caption(
        "Explore single-letter and multi-letter phonograms, their sounds, and positional clues."
    )

    phonograms = fetch_phonograms(supabase)
    if not phonograms:
        st.info("The sound cards are being set up. Come back soon!")
        print("[otis] spelling: the phonograms table is empty or could not be reached (fill it from phonograms_74_full.csv)")
        return

    filtered = [
        p for p in phonograms
        if p.get("grade_band") in (*levels_in(grade_band), "both")
    ]

    cols = st.columns(4)
    for idx, ph in enumerate(filtered):
        sounds = _parse_json_field(ph.get("sounds"), [])
        samples = _parse_json_field(ph.get("sample_words"), [])
        with cols[idx % 4]:
            with st.container(border=True):
                st.markdown(f"### `{ph['symbol']}`")
                st.markdown(f"**Sounds:** {' • '.join(sounds)}")
                st.caption(f"Examples: {', '.join(samples)}")
                if ph.get("spelling_aid"):
                    with st.expander("Otis's Spelling Clue"):
                        st.write(ph["spelling_aid"])


# ----------------------------------------------------------------------------
# Listen-and-spell practice
# ----------------------------------------------------------------------------
# Wrong spellings used by the "pick the right spelling" style. Words not listed here
# are simply typed instead.
WRONG_SPELLINGS = {
    "circus": ["sircus", "kircus", "cirkus"], "picnicking": ["picnicing", "picnicin", "pickniking"],
    "giant": ["jiant", "gyant", "gient"], "gift": ["jift", "gifft", "gyft"],
    "tray": ["trai", "trau", "trae"], "saw": ["sau", "sawe", "sor"],
    "robot": ["robbot", "rowbot", "robbit"], "dinner": ["dinnar", "dinnur", "dinnir"],
    "try": ["tri", "trie", "trye"], "fly": ["fli", "flie", "flye"],
    "dismay": ["dismai", "dismey", "dismae"], "they": ["thay", "thei", "thae"],
    "zebra": ["zeebra", "zebbra", "zebrah"], "panda": ["pandah", "pande", "panduh"],
    "queen": ["kween", "cween", "qween"], "quit": ["kwit", "quitt", "qwit"],
    "cape": ["kape", "caip", "cayp"], "home": ["hom", "hoam", "homme"],
    "give": ["giv", "givv", "giff"], "blue": ["blu", "bloo", "bluee"],
    "voice": ["voyce", "vois", "voise"], "cage": ["caje", "kage", "caige"],
    "table": ["tabel", "tabul", "tabl"], "puddle": ["pudle", "puddel", "pudel"],
    "planted": ["plantid", "plantd", "plantad"], "jumped": ["jumpt", "jumpd", "jumpped"],
    "boxes": ["boxs", "boxez", "boxies"], "babies": ["babys", "babyes", "babeis"],
    "badge": ["baje", "badg", "badje"], "zipper": ["zippar", "zipor", "zypper"],
    "clinic": ["clinik", "clynic", "klinic"], "violin": ["vyolin", "violen", "viollin"],
    "radius": ["radeus", "radious", "radias"], "ability": ["abilitie", "abiliti", "abillity"],
    "bold": ["bowld", "bolld", "bould"], "pint": ["pynt", "piont", "pinte"],
    "breathe": ["breeth", "breethe", "brethe"], "house": ["hous", "howse", "houss"],
    "noticing": ["noticeing", "notiseing", "notising"], "courageous": ["couragous", "couragious", "courrageous"],
    "beginning": ["begining", "beginnig", "beggining"], "opening": ["openning", "oppening", "opning"],
    "business": ["bizness", "busines", "bisiness"], "studying": ["studing", "studdying", "studyeing"],
    "confidential": ["confidenshal", "confidencial", "confidensial"], "physician": ["physitian", "phisician", "physican"],
    "beautiful": ["beautifull", "beutiful", "beautyful"], "rough": ["rouf", "rouph", "rugh"],
}

PRACTICE_XP = 5


def _practice_rounds(lesson, questions):
    """The words to practise: the lesson's own examples, any optional 'practice_words', then
    any words found in the old type-the-spelling questions. Question prompts/options are ignored."""
    seen, rounds = set(), []

    def add(word, syllables="", cue=""):
        w = str(word or "").strip()
        if not w or w.lower() in seen:
            return
        seen.add(w.lower())
        rounds.append({"word": w, "syllables": str(syllables or ""), "cue": str(cue or "")})

    for ex in _parse_json_field(lesson.get("say_to_spell_examples"), []):
        if isinstance(ex, dict):
            add(ex.get("word"), ex.get("syllables"), ex.get("cue"))
    for pw in _parse_json_field(lesson.get("practice_words"), []):
        if isinstance(pw, dict):
            add(pw.get("word"), pw.get("syllables"), pw.get("cue"))
        else:
            add(pw)
    for q in questions or []:
        if q.get("question_type") == "fill_blank":
            add(q.get("correct_answer"))
    return rounds


def _speak_widget(word: str, lang: str):
    """Two buttons that read the word aloud with the browser's own voice (no files, no cost)."""
    markup = """
    <div style="display:flex;gap:.6rem;flex-wrap:wrap;font-family:'Nunito',Arial,sans-serif;">
      <button id="say" style="flex:1;min-width:150px;padding:.7rem 1rem;font-size:1.1rem;font-weight:800;color:#fff;
        background:#b0500a;border:0;border-bottom:4px solid #8a3f05;border-radius:14px;cursor:pointer;">🔊 Hear the word</button>
      <button id="slow" style="flex:1;min-width:150px;padding:.7rem 1rem;font-size:1.1rem;font-weight:800;color:#8a3f05;
        background:#fff3dc;border:2px solid #e0b46a;border-bottom:4px solid #e0b46a;border-radius:14px;cursor:pointer;">🐢 Say it slowly</button>
    </div>
    <div id="msg" style="margin-top:.4rem;color:#8f2b1b;font-family:Arial,sans-serif;font-size:.9rem;"></div>
    <script>
      const WORD = __WORD__, LANG = __LANG__;
      function pickVoice() {
        const vs = (window.speechSynthesis ? speechSynthesis.getVoices() : []);
        const norm = v => (v.lang || "").replace("_", "-");
        return vs.find(v => norm(v) === LANG) || vs.find(v => norm(v).startsWith("en")) || null;
      }
      function say(rate) {
        if (!("speechSynthesis" in window)) {
          document.getElementById("msg").textContent = "Sound is not available in this browser.";
          return;
        }
        speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(WORD);
        u.lang = LANG; u.rate = rate;
        const v = pickVoice(); if (v) u.voice = v;
        speechSynthesis.speak(u);
      }
      document.getElementById("say").onclick = () => say(0.9);
      document.getElementById("slow").onclick = () => say(0.5);
      if ("speechSynthesis" in window) { speechSynthesis.getVoices(); }
    </script>
    """.replace("__WORD__", json.dumps(word)).replace("__LANG__", json.dumps(lang))
    gc.embed_html(markup, height=96)


def render_spelling_practice(supabase, lesson, user_id: str = None, award_xp=None, log_activity=None):
    lesson_id = lesson["lesson_id"]
    st.markdown("---")
    st.subheader("🎧 Listen & Spell Practice")
    st.caption("Otis says a word. Listen, then spell it. The word is never written on the screen!")

    opt_a, opt_b = st.columns(2)
    with opt_a:
        accent = st.radio(
            "Otis's voice:", ["🇺🇸 US", "🇬🇧 UK"], horizontal=True, key="sp_accent",
        )
    with opt_b:
        style = st.radio(
            "How will you answer?", ["⌨️ Type it", "👆 Pick it"], horizontal=True, key="sp_style",
        )
    lang = "en-US" if accent.startswith("🇺🇸") else "en-GB"
    mode = "type" if style.startswith("⌨️") else "pick"

    rounds = _practice_rounds(lesson, fetch_lesson_questions(supabase, lesson_id))
    if not rounds:
        st.info("No practice words are linked to this lesson yet.")
        return

    quiz_key = f"sp_listen_{lesson_id}_{mode}"
    state = st.session_state.setdefault(
        quiz_key, {"step": 0, "results": [], "feedback": None, "revealed": [], "awarded": False}
    )
    step, total = state["step"], len(rounds)

    # ---------- finished: summary ----------
    if step >= total:
        score = sum(1 for r in state["results"] if r["correct"] and not r["revealed"])
        if not state["awarded"]:
            state["awarded"] = True
            state["xp_awarded"] = _award_spelling_xp(supabase, user_id, lesson, score, total, award_xp, log_activity)
        xp_got = int(state.get("xp_awarded") or 0)
        st.markdown(f"<div class='sp-stars'>{_stars(score / total)}</div>", unsafe_allow_html=True)
        st.metric("Lesson Score", f"{score} / {total}",
                  f"+{xp_got} XP" if xp_got else "Beat your best score to earn more XP",
                  delta_color="normal" if xp_got else "off")
        for r in state["results"]:
            if r["correct"] and not r["revealed"]:
                st.success(f"✅ **{r['word']}**")
            elif r["revealed"]:
                st.info(f"👀 **{r['word']}** (you peeked, so no points for this one)")
            else:
                st.error(f"❌ You wrote `{r['typed'] or 'blank'}`. The word was **{r['word']}**.")
        if st.button("🔄 Practise again", key=f"{quiz_key}_again"):
            for k in [k for k in st.session_state if str(k).startswith(f"{quiz_key}_")]:
                st.session_state.pop(k, None)
            st.session_state.pop(quiz_key, None)
            st.rerun()
        return

    # ---------- one word at a time ----------
    rnd = rounds[step]
    word = rnd["word"]
    st.progress(step / total, text=f"Word {step + 1} of {total}")

    if state["feedback"] is None:
        _speak_widget(word, lang)

        with st.expander("💡 Need a hint? Say it in chunks"):
            if rnd["syllables"]:
                st.markdown(f"**Chunks:** `{rnd['syllables']}`")
            if rnd["cue"]:
                st.caption(rnd["cue"])
            if not rnd["syllables"] and not rnd["cue"]:
                st.caption("Say the word slowly and listen for each sound.")

        options = None
        if mode == "pick" and WRONG_SPELLINGS.get(word.lower()):
            options = [word] + WRONG_SPELLINGS[word.lower()]
            random.Random(f"{lesson_id}-{word}").shuffle(options)

        with st.form(key=f"{quiz_key}_form_{step}"):
            if options:
                answer = st.radio(
                    "Which spelling is correct?", options, index=None, key=f"{quiz_key}_ans_{step}",
                )
            else:
                answer = st.text_input(
                    "Type the word you heard:", key=f"{quiz_key}_ans_{step}",
                    placeholder="Listen, then type the word...",
                )
            submitted = st.form_submit_button("✅ Check", use_container_width=True)

        if submitted:
            typed = str(answer or "").strip()
            if not typed:
                st.warning("Listen to the word first, then give your answer.")
            else:
                state["results"].append({
                    "word": word, "typed": typed,
                    "correct": typed.lower() == word.lower(),
                    "revealed": step in state["revealed"],
                })
                state["feedback"] = state["results"][-1]
                st.rerun()

        if step in state["revealed"]:
            st.info(f"The word is **{word}**. (No points for this one.)")
        elif st.button("🔇 Sound not working? Show me the word", key=f"{quiz_key}_peek_{step}"):
            state["revealed"].append(step)
            st.rerun()
        return

    # ---------- feedback for this word ----------
    fb = state["feedback"]
    if fb["correct"]:
        if fb["revealed"]:
            st.info(f"**{word}** is right, but you peeked, so no points this time.")
        else:
            st.success(f"**Correct!** You spelled **{word}**.")
    else:
        st.error(f"**Not quite.** You wrote `{fb['typed']}`. The word was **{word}**.")
    if rnd["syllables"]:
        st.markdown(f"**Say it in chunks:** `{rnd['syllables']}`")
    if rnd["cue"]:
        st.caption(rnd["cue"])

    label = "Next word ➡️" if step + 1 < total else "See my score 🏆"
    if st.button(label, key=f"{quiz_key}_next_{step}", use_container_width=True):
        state["step"] += 1
        state["feedback"] = None
        st.rerun()



def render_lesson_and_practice(supabase, grade_band: str, user_id: str = None, award_xp=None, log_activity=None):
    lessons = fetch_spelling_lessons(supabase, grade_band)
    if not lessons:
        st.info("No lessons available for this grade band.")
        return

    st.caption(f"Showing **{len(lessons)}** lessons in this track.")

    by_id = {l["lesson_id"]: l for l in lessons}
    drop_invalid_choice("sp_lesson_pick", list(by_id))
    lesson = by_id[st.selectbox(
        "Choose a Spelling Rule Lesson:", list(by_id), key="sp_lesson_pick",
        format_func=lambda i: f"Lesson {by_id[i]['lesson_number']}: {by_id[i]['title']} ({by_id[i]['target_grade']})",
    )]

    with st.container(border=True):
        rules = _parse_json_field(lesson.get("rule_codes"), [])
        st.markdown(f"### 🦉 {lesson['title']}")
        st.caption(f"**Rules Covered:** {', '.join(rules)}  |  **Target Level:** {lesson['target_grade']}")
        st.info(f"**The Logic Rule:** {lesson['rule_statement']}")
        st.markdown(f"**Otis's Coach Tip:** {lesson['otis_tip']}")

        _render_lesson_media(supabase, lesson)

        examples = _parse_json_field(lesson.get("say_to_spell_examples"), [])
        if examples:
            st.markdown("#### 🗣️ Say-to-Spell Breakdown")
            ex_cols = st.columns(len(examples))
            for idx, ex in enumerate(examples):
                with ex_cols[idx]:
                    st.markdown(f"**Word:** `{ex.get('word', '')}`")
                    st.markdown(f"**Syllables:** `{ex.get('syllables', '')}`")
                    st.caption(ex.get("cue", ""))

        col_exc, col_dia = st.columns(2)
        with col_exc:
            if lesson.get("exceptions_note"):
                with st.expander("⚠️ True Exceptions to Watch"):
                    st.write(lesson["exceptions_note"])
        with col_dia:
            if lesson.get("dialect_note"):
                with st.expander("🌍 US vs. UK Spelling Note"):
                    st.write(lesson["dialect_note"])

    render_spelling_practice(supabase, lesson, user_id=user_id, award_xp=award_xp, log_activity=log_activity)


def render_spelling_arena(supabase=None, user_id: str = None, **kwargs):
    st.markdown(_ARENA_CSS, unsafe_allow_html=True)
    st.title("🐝 Spelling & Phonics Arena")
    st.caption("Master the 74 phonograms and 30 spelling rules with Otis — no guessing, no random sight-word memorization!")

    age = st.session_state.get("age_band")
    if st.session_state.get("sp_stage") != age or st.session_state.get("sp_band") not in LEVEL_LABELS:
        st.session_state["sp_stage"] = age
        st.session_state["sp_band"] = content_level(age)  # starts on the student's stage
    wanted = st.session_state.pop("sp_open", None)  # a lesson chosen from the to-do list or the next steps
    if wanted:
        for band in (content_level(age), *LEVEL_LABELS):
            if any(l["lesson_id"] == wanted for l in fetch_spelling_lessons(supabase, band)):
                st.session_state["sp_band"], st.session_state["sp_lesson_pick"] = band, wanted
                break
    band_choice = st.radio(
        "Select Grade Level Track:",
        options=list(LEVEL_LABELS),
        key="sp_band",
        format_func=lambda b: LEVEL_LABELS[b] + {"lower": ": Foundations", "middle": ": Building Up",
                                                 "upper": ": Multisyllable & Suffix Logic"}[b],
        horizontal=True,
    )

    tab_lessons, tab_phonograms, tab_suffix_checker = st.tabs(
        ["📚 Rule Lessons & Practice", "🔤 Phonogram Deck", "🧭 Suffix Decision Helper"]
    )

    with tab_lessons:
        render_lesson_and_practice(supabase, band_choice, user_id=user_id,
                                   award_xp=kwargs.get("award_xp"), log_activity=kwargs.get("log_activity"))

    with tab_phonograms:
        render_phonogram_explorer(supabase, band_choice)

    with tab_suffix_checker:
        st.subheader("🧭 Otis's 3-Question Suffix Flowchart (Chapter 10)")
        st.write("Before adding any suffix to a base word, ask these 3 questions in order:")
        with st.container(border=True):
            st.markdown("1. **Does the base word end with a Silent Final E?** → Drop E before a *vowel* suffix **only if** C/G rules allow it (Rule 13).")
            st.markdown("2. **Does it end with 1 Vowel + 1 Consonant (seen and heard)?** → Double the final consonant before a *vowel* suffix **only if** the syllable before the suffix is accented (Rule 14).")
            st.markdown("3. **Does it end with a Single Vowel Y?** → Change Y to I before **any** suffix *unless* the suffix starts with I (Rules 15 & 16).")
            st.info("If the answer to all three questions is **NO**, just add the suffix directly!")