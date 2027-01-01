"""Marking Arena: "Words and phrases to try next time", taken from the child's OWN writing.

After a piece is marked, Otis reads it and picks out:

  * 2 weak words the child actually used (nice, said, went, very ...) with stronger replacements that suit the
    genre, a child-friendly meaning, and an example using THEIR sentence;
  * 2 phrases that would raise the piece: either a better way to say something they already wrote, or a
    transition, linking phrase, adverbial or other point-scoring phrase that fits a particular place in their
    writing. Each one points to where it could go and shows an example built from THEIR content.

It is a small, separate request so the main marking answer stays short. Everything the AI returns is checked in
code before a child sees it: a weak word must really appear in the writing, a suggested phrase must not already be
there, and lengths and counts are limited.

If the AI request fails or returns too little, ensure_coach() fills the gaps from the child's own text with
a built-in word list and a set of linking phrases, so the screen NEVER falls back to a generic list.
"""
import html
import re

import streamlit as st

from stages import content_level

MAX_WORDS = 2
MAX_PHRASES = 2


def vocab_coach_prompt(age_band, genre, subgenre, text, personal_instruction=""):
    stage, level = {
        "lower": ("Grades 1 to 2 (ages 5 to 7)",
                  "Use simple, familiar replacement words a 6-year-old can read, learn and use."),
        "middle": ("Grades 3 to 4 (ages 7 to 9)",
                   "Use clear, interesting replacement words an 8-year-old can learn and use."),
        "upper": ("Grades 5 to 6 (ages 9 to 11)",
                  "Use ambitious but age-appropriate words a 10-year-old can learn and use."),
    }[content_level(age_band)]
    parts = [
        f"You are Otis, a warm, encouraging writing coach for {stage} students. Read this piece of {genre} writing "
        f"({subgenre}) and help the student upgrade their VOCABULARY and PHRASING. {level} Use British spelling.",
        "",
        "TASK 1 - weak_words: find EXACTLY 2 weak, vague, simple or repeated words the student really used (for example "
        "nice, good, big, said, went, got, very, a lot, thing, then). Copy each one EXACTLY as written in the text. For each, "
        "give 2 or 3 stronger replacements that suit this genre and this sentence, a child-friendly meaning of the best "
        "replacement (under 12 words), and ONE example that is the student's own sentence rewritten with the better word.",
        "",
        "TASK 2 - phrases: suggest EXACTLY 2 phrases that would raise this piece. Make them different kinds. Choose from: "
        "a transition or linking phrase between two of their sentences or paragraphs (for example 'As a result,', "
        "'Meanwhile,', 'In addition,'), an adverbial or sentence opener (time, place or manner), a stronger connective, "
        "or another point-scoring phrase typical of this genre. Where the student already wrote a plain phrase that could "
        "be improved, set 'wrote' to those exact words and give the better phrase; otherwise leave 'wrote' empty. The new "
        "phrase must NOT already be in the text. For each give: 'where' (a short pointer to a place in THEIR writing, "
        "quoting a few of their words, e.g. 'before your sentence \"The dog ran\"'), and an 'example' that is the student's "
        "own sentence rewritten with the phrase.",
        "",
        "Never invent words in weak_words that the student did not write. Be kind: choose things to upgrade, never criticise "
        "the student. If the writing is very short, still give your best 2 and 2.",
        'Return ONLY JSON in this shape:\n'
        '{"weak_words": [{"wrote": "<exact word from the text>", "better": ["<word>", "<word>"], '
        '"meaning": "<child-friendly meaning>", "example": "<their sentence with the better word>"}],\n'
        ' "phrases": [{"phrase": "<the phrase>", "wrote": "<exact plain phrase from the text, or empty>", '
        '"where": "<where it could go>", "example": "<their sentence using the phrase>"}]}',
        "Inside text values use single quotes, never double quotes. No markdown.",
    ]
    if personal_instruction:
        parts.append(personal_instruction)
    parts += ["", "STUDENT WRITING:", str(text).strip()]
    return "\n".join(parts)


def _clip(value, limit):
    return " ".join(str(value or "").split())[:limit].strip()


def _in_text(snippet, low):
    return bool(snippet) and re.search(r"(?<![a-z])" + re.escape(snippet.lower()) + r"(?![a-z])", low) is not None


def clean_vocab_coach(raw, writing_text):
    """Check and tidy the AI's answer. Returns {"weak_words": [...], "phrases": [...]}, never raises."""
    out = {"weak_words": [], "phrases": []}
    if not isinstance(raw, dict):
        return out
    low = " ".join(str(writing_text or "").split()).lower()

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
        if not wrote or wrote.lower() in seen or not better or not _in_text(wrote, low):
            continue                      # must be a real word from the writing, with real alternatives
        seen.add(wrote.lower())
        out["weak_words"].append({
            "wrote": wrote, "better": better, "meaning": _clip(w.get("meaning"), 90), "example": _clip(w.get("example"), 170),
        })

    for p in (raw.get("phrases") if isinstance(raw.get("phrases"), list) else []):
        if not isinstance(p, dict) or len(out["phrases"]) >= MAX_PHRASES:
            continue
        phrase = _clip(p.get("phrase"), 60)
        if not phrase or _in_text(phrase.rstrip(",.:;! "), low) or phrase.lower() in seen:
            continue                      # must be new to this piece
        wrote = _clip(p.get("wrote"), 60)
        if wrote and not _in_text(wrote, low):
            wrote = ""                    # only keep "instead of" when it really is in their writing
        seen.add(phrase.lower())
        out["phrases"].append({"phrase": phrase, "wrote": wrote, "where": _clip(p.get("where"), 110),
                               "example": _clip(p.get("example"), 170)})
    return out


# ------------------------------------------------------------------
# Built-in backup: still based on the child's own writing, no AI needed
# ------------------------------------------------------------------
WEAK_WORDS = {
    "nice": ["delightful", "pleasant", "lovely"], "good": ["excellent", "splendid", "wonderful"],
    "bad": ["dreadful", "awful", "terrible"], "big": ["enormous", "gigantic", "huge"],
    "small": ["tiny", "minuscule", "petite"], "little": ["tiny", "miniature", "petite"],
    "said": ["whispered", "exclaimed", "replied"], "went": ["hurried", "wandered", "strolled"],
    "got": ["received", "collected", "obtained"], "very": ["extremely", "incredibly", "really"],
    "happy": ["delighted", "overjoyed", "cheerful"], "sad": ["miserable", "heartbroken", "gloomy"],
    "walked": ["strolled", "trudged", "marched"], "ran": ["dashed", "sprinted", "raced"],
    "looked": ["glanced", "gazed", "stared"], "scary": ["terrifying", "spooky", "frightening"],
    "funny": ["hilarious", "amusing", "comical"], "pretty": ["beautiful", "stunning", "charming"],
    "old": ["ancient", "weathered", "crumbling"], "fast": ["rapid", "swift", "speedy"],
    "cold": ["freezing", "chilly", "icy"], "hot": ["scorching", "boiling", "sweltering"],
    "tired": ["exhausted", "weary", "drained"], "angry": ["furious", "livid", "enraged"],
    "thing": ["object", "item", "creature"], "stuff": ["belongings", "equipment", "materials"],
    "great": ["magnificent", "fantastic", "superb"], "loud": ["deafening", "thunderous", "booming"],
}
WEAK_MEANINGS = {
    "delightful": "very pleasing", "excellent": "extremely good", "dreadful": "very bad", "enormous": "extremely big",
    "tiny": "extremely small", "whispered": "said very quietly", "hurried": "moved quickly", "received": "was given",
    "extremely": "to a very great degree", "delighted": "very happy", "miserable": "very unhappy", "strolled": "walked slowly and calmly",
    "dashed": "ran very fast", "glanced": "looked quickly", "terrifying": "very frightening", "hilarious": "very funny",
    "beautiful": "very pleasing to look at", "ancient": "very, very old", "rapid": "very quick", "freezing": "extremely cold",
    "scorching": "extremely hot", "exhausted": "completely worn out", "furious": "extremely angry", "object": "a particular thing",
    "belongings": "things that are yours", "magnificent": "very impressive", "deafening": "so loud it hurts your ears",
}
LINK_PHRASES = [
    ("Suddenly,", "an adverbial that shows something sudden"), ("After a while,", "a time phrase that moves the story on"),
    ("Meanwhile,", "a transition that links two things happening together"), ("As a result,", "a linking phrase that shows cause and effect"),
    ("Eventually,", "a time phrase that shows a long wait"), ("However,", "a transition that shows a contrast"),
    ("In addition,", "a linking phrase that adds a new point"), ("Soon afterwards,", "a time phrase that links two events"),
]


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", " ".join(str(text or "").split())) if s.strip()]


def _match_case(original, new):
    return new.capitalize() if original[:1].isupper() else new


def local_coach(writing_text):
    """Two weak words and two linking phrases found in the child's own writing (no AI)."""
    sentences = _sentences(writing_text)
    low = " ".join(str(writing_text or "").split()).lower()
    out = {"weak_words": [], "phrases": []}

    for word, better in WEAK_WORDS.items():
        if len(out["weak_words"]) >= MAX_WORDS:
            break
        if not _in_text(word, low):
            continue
        sentence = next((s for s in sentences if _in_text(word, s.lower())), "")
        example = ""
        if sentence:
            example = re.sub(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])",
                             lambda m: _match_case(m.group(0), better[0]), sentence, count=1, flags=re.IGNORECASE)
        out["weak_words"].append({"wrote": word, "better": better[:3], "meaning": WEAK_MEANINGS.get(better[0], ""),
                                  "example": _clip(example, 170)})

    candidates = [s for s in sentences[1:] if not s[:1] in "\"'“‘" and not re.match(r"^\w+,", s)]
    if candidates:
        picks = [candidates[0]] + ([candidates[len(candidates) // 2]] if len(candidates) > 1 and len(candidates) // 2 else [])
        free = [(p, why) for p, why in LINK_PHRASES if not _in_text(p.rstrip(",.:;! "), low)]
        for sentence, (phrase, why) in zip(picks, free):
            if len(out["phrases"]) >= MAX_PHRASES:
                break
            opener = " ".join(sentence.split()[:5])
            out["phrases"].append({
                "phrase": phrase, "wrote": "", "where": f"before your sentence starting \"{opener}\"",
                "example": _clip(f"{phrase} {sentence[:1].lower()}{sentence[1:]}", 170),
            })
    return out


def ensure_coach(coach, writing_text):
    """Top up the AI's checked answer with the built-in backup so there are 2 words and 2 phrases when the text allows."""
    coach = coach if isinstance(coach, dict) else {}
    out = {"weak_words": list(coach.get("weak_words") or []), "phrases": list(coach.get("phrases") or [])}
    if len(out["weak_words"]) >= MAX_WORDS and len(out["phrases"]) >= MAX_PHRASES:
        return out
    backup = local_coach(writing_text)
    have_words = {w["wrote"].lower() for w in out["weak_words"]}
    for w in backup["weak_words"]:
        if len(out["weak_words"]) < MAX_WORDS and w["wrote"].lower() not in have_words:
            out["weak_words"].append(w)
    have_phrases = {p["phrase"].lower() for p in out["phrases"]}
    for p in backup["phrases"]:
        if len(out["phrases"]) < MAX_PHRASES and p["phrase"].lower() not in have_phrases:
            out["phrases"].append(p)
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
        if p.get("wrote"):
            meaning = f"A stronger way to say '{p['wrote']}'." + (f" Fits here: {p['where']}" if p.get("where") else "")
        else:
            meaning = f"Fits here: {p['where']}" if p.get("where") else "Fits this piece."
        rows.append({"type": "phrase", "text": p["phrase"], "meaning": meaning,
                     "example": p["example"], "genre": genre})
    return rows


def render_vocab_coach(res, genre, award_xp=None, fallback=None, key_prefix="arena"):
    """Show the personalised words and phrases. `fallback` draws the generic list only if there is no coach data at all."""
    coach = res.get("vocab_coach")
    if not isinstance(coach, dict):
        if callable(fallback):
            fallback()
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
        print(f"[otis] vocab coach: table unavailable, using a plain list: {exc}")
        for r in rows:
            st.markdown(f"**{html.escape(r['text'])}** - {html.escape(r['meaning'])}  \n*{html.escape(r['example'])}*")
