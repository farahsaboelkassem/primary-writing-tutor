"""Marking Arena: "Words and phrases to try next time", taken from the child's OWN writing.

Instead of showing the same Vocabulary Vault words for everyone in a genre, Inky reads the submitted
piece and picks out:

  * weak words the child actually used (nice, said, went, very ...) with stronger replacements that
    suit the piece's genre, a child-friendly meaning, and an example using THEIR story or topic;
  * point-scoring phrases that would fit THIS piece, each pointing to the place in the writing where
    it could go, with an example written from their own content.

This is a small, separate request so the main marking answer stays short. Everything the AI returns
is checked in code before a child sees it: a weak word must really appear in the writing, a
suggested phrase must not already be there, and lengths and counts are limited. If the request fails,
the screen falls back to the generic list, so marking is never affected.
"""
import html
import re

import streamlit as st

MAX_WORDS = 4
MAX_PHRASES = 3


def vocab_coach_prompt(age_band, genre, subgenre, text, personal_instruction=""):
    lower = str(age_band).startswith("Lower")
    stage = "Lower Primary (ages 6 to 8, Grades 1 to 3)" if lower else "Upper Primary (ages 9 to 11, Grades 4 to 6)"
    level = ("Use simple, familiar replacement words a 7-year-old can learn and use." if lower
             else "Use ambitious but age-appropriate words a 10-year-old can learn and use.")
    parts = [
        f"You are Inky, a warm, encouraging writing coach for {stage} students. Read this piece of {genre} writing "
        f"({subgenre}) and help the student upgrade their VOCABULARY. {level} Use British spelling.",
        "",
        "TASK 1 - weak_words: find up to 4 weak, vague, simple or repeated words or short expressions the student really "
        "used (for example nice, good, big, said, went, got, very, a lot, thing, then). Copy each one EXACTLY as written in "
        "the text. For each, give 2 or 3 stronger replacements that suit this genre and this sentence, a child-friendly "
        "meaning of the best replacement (under 12 words), and ONE example sentence that reuses the student's own story or "
        "topic with the better word in place.",
        "",
        "TASK 2 - phrases: suggest up to 3 point-scoring phrases that would fit THIS piece (for example a sentence opener, a "
        "connective, a descriptive or figurative phrase, or a feature typical of this genre). Each must be NEW (not already in "
        "the text). For each give: 'where' (a short pointer to a place in THEIR writing, quoting a few of their words, e.g. "
        "'after your opening line \"The dog ran\"'), and an 'example' sentence built from THEIR content that uses the phrase.",
        "",
        "If the writing is very short or already uses strong words, return fewer items, or empty lists. Never invent words "
        "the student did not write in weak_words. Be kind: choose words to upgrade, never criticise the student.",
        'Return ONLY JSON in this shape:\n'
        '{"weak_words": [{"wrote": "<exact words from the text>", "better": ["<word>", "<word>"], '
        '"meaning": "<child-friendly meaning>", "example": "<sentence using their content>"}],\n'
        ' "phrases": [{"phrase": "<the phrase>", "where": "<where it could go>", "example": "<sentence using their content>"}]}',
        "Inside text values use single quotes, never double quotes. No markdown.",
    ]
    if personal_instruction:
        parts.append(personal_instruction)
    parts += ["", "STUDENT WRITING:", str(text).strip()]
    return "\n".join(parts)


def _clip(value, limit):
    return " ".join(str(value or "").split())[:limit].strip()


def clean_vocab_coach(raw, writing_text):
    """Check and tidy the AI's answer. Returns {"weak_words": [...], "phrases": [...]}, never raises."""
    out = {"weak_words": [], "phrases": []}
    if not isinstance(raw, dict):
        return out
    text = " ".join(str(writing_text or "").split())
    low = text.lower()

    def in_text(snippet):
        return bool(snippet) and re.search(r"(?<![a-z])" + re.escape(snippet.lower()) + r"(?![a-z])", low) is not None

    seen = set()
    for w in (raw.get("weak_words") if isinstance(raw.get("weak_words"), list) else []):
        if not isinstance(w, dict) or len(out["weak_words"]) >= MAX_WORDS:
            continue
        wrote = _clip(w.get("wrote"), 40)
        better = w.get("better")
        if isinstance(better, str):
            better = [b for b in re.split(r"[,;/]", better)]
        better = [_clip(b, 30) for b in (better or []) if isinstance(b, str)]
        better = [b for b in dict.fromkeys(better) if b and b.lower() != wrote.lower()][:3]
        if not wrote or wrote.lower() in seen or not better or not in_text(wrote):
            continue                      # must be a real word from the writing, with real alternatives
        seen.add(wrote.lower())
        out["weak_words"].append({
            "wrote": wrote, "better": better, "meaning": _clip(w.get("meaning"), 90), "example": _clip(w.get("example"), 170),
        })

    for p in (raw.get("phrases") if isinstance(raw.get("phrases"), list) else []):
        if not isinstance(p, dict) or len(out["phrases"]) >= MAX_PHRASES:
            continue
        phrase = _clip(p.get("phrase"), 60)
        if not phrase or in_text(phrase) or phrase.lower() in seen:
            continue                      # must be new to this piece
        seen.add(phrase.lower())
        out["phrases"].append({"phrase": phrase, "where": _clip(p.get("where"), 110), "example": _clip(p.get("example"), 170)})
    return out


def coach_rows(coach, genre):
    """Rows for the Vault's word table: one for each upgrade and each phrase, ready to add to the child's list."""
    rows = []
    for w in coach.get("weak_words", []):
        also = f" Also try: {', '.join(w['better'][1:])}." if len(w["better"]) > 1 else ""
        meaning = f"Instead of '{w['wrote']}'." + (f" {w['meaning']}" if w["meaning"] else "") + also
        rows.append({"type": "word", "text": w["better"][0], "meaning": meaning.strip(),
                     "example": w["example"], "genre": genre})
    for p in coach.get("phrases", []):
        rows.append({"type": "phrase", "text": p["phrase"], "meaning": f"Fits here: {p['where']}" if p["where"] else "Fits this piece.",
                     "example": p["example"], "genre": genre})
    return rows


def render_vocab_coach(res, genre, award_xp=None, fallback=None, key_prefix="arena"):
    """Show the personalised words and phrases. `fallback` draws the generic list if the AI part is missing."""
    coach = res.get("vocab_coach")
    if not isinstance(coach, dict):
        if callable(fallback):
            fallback()                     # the AI request failed or was skipped: show the generic list
        return
    rows = coach_rows(coach, genre)
    st.markdown("### 🔑 Words and phrases to try next time")
    if not rows:
        st.info("Your word choices were strong this time. Keep collecting new words in the Vocabulary Vault!")
        return
    st.caption("These come from your own writing. Tap ➕ to keep one in your word list.")
    try:
        from vocabulary_vault import render_suggestion_table

        render_suggestion_table(rows, f"{key_prefix}_coach", award_xp)
    except Exception as exc:               # an older vocabulary_vault.py without the table: plain list instead
        print(f"[inky] vocab coach: table unavailable, using a plain list: {exc}")
        for r in rows:
            st.markdown(f"**{html.escape(r['text'])}** - {html.escape(r['meaning'])}  \n*{html.escape(r['example'])}*")
