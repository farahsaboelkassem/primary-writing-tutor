"""Marking Arena: "Make your own writing stronger". Every suggestion improves something the child really wrote.

After a piece is marked, Otis reads it again and picks out:

  * weak, vague or repeated words, with stronger ones;
  * plain phrases, with a better way to say the same thing;
  * places where two sentences or ideas need a better link (a transition or linking word);
  * in non-fiction, everyday words that could be a technical term for the topic.

Nothing general is ever shown. Each suggestion must name the child's own sentence, and the code checks that the words
and the sentence really are in the writing. If a model's answer has too few that pass, call_json asks the next model.
If no model can answer, local_coach() swaps weak words found in the writing, and the child can ask Otis again.
"""
import html
import re

import streamlit as st

from stages import content_level

KINDS = ("word", "phrase", "link", "term")
TITLES = {
    "word": "#### 💪 Swap a weak word",
    "phrase": "#### ✨ Say it in a stronger way",
    "link": "#### 🔗 Link your ideas",
    "term": "#### 🔬 Use a technical word",
}


def is_non_fiction(genre):
    return str(genre or "").strip().lower().startswith("non")


def _limits(genre):
    """How many of each kind to show."""
    if is_non_fiction(genre):
        return {"word": 2, "phrase": 2, "link": 2, "term": 3}
    return {"word": 3, "phrase": 2, "link": 2, "term": 0}


def vocab_coach_prompt(age_band, genre, subgenre, text, personal_instruction=""):
    stage, level = {
        "lower": ("Grades 1 to 2 (ages 5 to 7)",
                  "Use simple replacement words a 6-year-old can read, learn and use."),
        "middle": ("Grades 3 to 4 (ages 7 to 9)",
                   "Use clear, interesting replacement words an 8-year-old can learn and use."),
        "upper": ("Grades 5 to 6 (ages 9 to 11)",
                  "Use ambitious but age-appropriate words a 10-year-old can learn and use."),
    }[content_level(age_band)]
    limits = _limits(genre)
    parts = [
        f"You are Otis, a warm, encouraging writing coach for {stage} students. Read this piece of {genre} writing "
        f"({subgenre}) and improve the student's OWN words. {level} Use British spelling.",
        "",
        "THE MOST IMPORTANT RULE: every suggestion must improve a sentence that is in the student's writing. Read the piece "
        "sentence by sentence and find the weakest places first. Never give general words or phrases that could go in "
        "anyone's writing. Keep the student's meaning, and never add facts that are not true.",
        "",
        "Find these, choosing different sentences where you can:",
        f"- kind 'word' ({limits['word']} of them): a weak, vague or repeated word the student used. Give 2 or 3 stronger words "
        "that fit that exact sentence.",
        f"- kind 'phrase' ({limits['phrase']} of them): a plain or clumsy group of 2 to 8 words the student wrote. Give 1 or 2 "
        "better ways to say the same thing.",
        f"- kind 'link' ({limits['link']} of them): a place where ideas are not joined well, or a weak or repeated linking word such "
        "as and, then, so or but. Give 1 or 2 transitions or linking words that show the TRUE connection with the sentence "
        "before (adding, contrast, cause, time, example). If you replace a linking word, put it in 'wrote'; if nothing is "
        "there yet, leave 'wrote' empty.",
    ]
    if limits["term"]:
        parts.append(
            f"- kind 'term' ({limits['term']} of them): everyday words in the student's sentence that a book about this topic would "
            "replace with a technical or subject word. Give the correct technical term for THIS topic. It must be accurate "
            "and must not already be in the writing."
        )
    parts += [
        "",
        "For each one give:",
        "- 'sentence': the student's whole sentence, copied EXACTLY, with any mistakes left in;",
        "- 'wrote': the exact words from that sentence to change;",
        "- 'better': your replacements, best first;",
        "- 'why': under 14 words a child understands: what the new word means, or how the link helps;",
        "- 'example': the same sentence rewritten with your first replacement, changing nothing else except spelling mistakes.",
        "If the writing does not have enough places to improve, give fewer. Be kind and never criticise the student.",
        "",
        'Return ONLY JSON in this shape:\n'
        '{"upgrades": [{"kind": "<' + "|".join(k for k in KINDS if limits[k]) + '>", "sentence": "<their exact sentence>", '
        '"wrote": "<their exact words>", "better": ["<best>", "<another>"], "why": "<short reason or meaning>", '
        '"example": "<their sentence, improved>"}]}',
        "Inside text values use single quotes, never double quotes. No markdown.",
    ]
    if personal_instruction:
        parts.append(personal_instruction)
    parts += ["", "STUDENT WRITING:", str(text).strip()]
    return "\n".join(parts)


def _clip(value, limit):
    return " ".join(str(value or "").split())[:limit].strip()


def _plain(text):
    """For comparing: one line, lower case, straight quotes."""
    text = str(text or "").replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return " ".join(text.replace('"', "'").split()).lower()


def _in_text(snippet, low):
    snippet = _plain(snippet).strip(" ,.;:!?")
    return bool(snippet) and re.search(r"(?<![a-z])" + re.escape(snippet) + r"(?![a-z])", low) is not None


def _sentences(text):
    """The child's sentences. Each line is split on its own, so a heading never joins the sentence under it."""
    return [s.strip() for line in str(text or "").splitlines()
            for s in re.split(r"(?<=[.!?])\s+", " ".join(line.split())) if s.strip()]


def _match_case(original, new):
    return new.capitalize() if original[:1].isupper() else new


def _swap(sentence, wrote, new):
    """The sentence with `wrote` changed to `new`, or "" if it can't be done."""
    def put(m):
        return new[:1].upper() + new[1:] if m.group(0)[:1].isupper() else new
    out, n = re.subn(r"(?<![A-Za-z])" + re.escape(wrote) + r"(?![A-Za-z])", put, sentence, count=1, flags=re.IGNORECASE)
    return out if n else ""


def clean_vocab_coach(raw, writing_text, genre=""):
    """Keep only suggestions that really improve this child's writing. Returns {"upgrades": [...]}, never raises."""
    rows = raw.get("upgrades") if isinstance(raw, dict) else None
    limits, low = _limits(genre), _plain(writing_text)
    own = _sentences(writing_text)
    out, seen = [], set()
    for row in (rows if isinstance(rows, list) else []):
        if not isinstance(row, dict):
            continue
        kind = str(row.get("kind") or "").strip().lower()
        if kind not in KINDS or sum(u["kind"] == kind for u in out) >= limits[kind]:
            continue
        given = _plain(row.get("sentence")).strip(" .!?'")
        wrote = _clip(row.get("wrote"), 90).strip(" ,.;:!?")
        if not given or given not in low:
            continue                      # must point at a sentence in the writing
        if wrote and not _in_text(wrote, given):
            continue                      # must change words that are in that sentence
        if not wrote and kind != "link":
            continue
        better = row.get("better")
        better = re.split(r"[;/]", better) if isinstance(better, str) else better if isinstance(better, list) else []
        better = [_clip(b, 90) for b in better if isinstance(b, str)]
        better = [b for b in dict.fromkeys(better) if b and _plain(b).strip(" ,.") != _plain(wrote)]
        if kind != "phrase":              # a word, link or term they already use is not a new idea
            better = [b for b in better if not _in_text(b, low)]
        key = (given, _plain(wrote))
        if not better or key in seen:
            continue
        seen.add(key)
        sentence = next((s for s in own if given in _plain(s)), _clip(row.get("sentence"), 300))
        example = _clip(row.get("example"), 300)
        if not _in_text(better[0], _plain(example)):
            example = _swap(sentence, wrote, better[0]) if wrote and kind != "link" else ""   # a link can move in the sentence
        out.append({"kind": kind, "wrote": wrote, "better": better[:3], "why": _clip(row.get("why"), 110),
                    "sentence": _clip(sentence, 300), "example": example})
    return {"upgrades": out}


def enough_upgrades(raw, writing_text, genre=""):
    """Is a model's answer good enough to show? If not, the next model is asked. A short piece needs fewer."""
    need = 2 if len(str(writing_text or "").split()) < 40 else 4
    good = clean_vocab_coach(raw, writing_text, genre)["upgrades"]
    has_term = any(u["kind"] == "term" for u in good)
    return len(good) >= need and (has_term or need == 2 or not is_non_fiction(genre))


# ------------------------------------------------------------------
# Built-in backup: weak words found in the child's own writing, no AI needed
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
# Formal swaps that are safe in any report or explanation.
NON_FICTION_WORDS = {
    "babies": (["offspring"], "the young of an animal or person"),
    "live in": (["inhabit"], "to live in a place"),
    "lived in": (["inhabited"], "lived in a place"),
    "a lot of": (["a large number of"], "a more formal way to say a lot of"),
    "lots of": (["a large number of"], "a more formal way to say lots of"),
}


def local_coach(writing_text, genre=""):
    """Weak words found in the child's own writing (no AI). Links and technical terms need real understanding of the
    piece, so they are never guessed here."""
    words = {w: (b, WEAK_MEANINGS.get(b[0], "")) for w, b in WEAK_WORDS.items()}
    if is_non_fiction(genre):
        words = {**NON_FICTION_WORDS, **words}
    out = []
    for word, (better, why) in words.items():
        sentence = next((s for s in _sentences(writing_text) if _in_text(word, _plain(s))), "")
        if sentence and len(out) < 3:
            out.append({"kind": "word", "wrote": word, "better": better[:3], "why": why,
                        "sentence": _clip(sentence, 300), "example": _clip(_swap(sentence, word, better[0]), 300)})
    return {"upgrades": out, "backup": True}


def coach_rows(coach, genre, kind):
    """Rows for the Vault's word table, ready to add to the child's list."""
    rows = []
    for u in coach.get("upgrades", []):
        if u["kind"] != kind:
            continue
        if u["wrote"]:
            meaning = f"You wrote '{u['wrote']}'."
        else:
            meaning = f"Use it to start or join this sentence: '{_clip(u['sentence'], 120)}'"
        if u["why"]:
            meaning += f" {u['why'][:1].upper()}{u['why'][1:].rstrip('.')}."
        if len(u["better"]) > 1:
            meaning += f" Also try: {', '.join(b.rstrip('.') for b in u['better'][1:])}."
        rows.append({"type": "word" if " " not in u["better"][0] and kind in ("word", "term") else "phrase",
                     "text": u["better"][0], "meaning": meaning, "example": u["example"], "genre": genre})
    return rows


def render_vocab_coach(res, genre, award_xp=None, key_prefix="arena"):
    """Show the upgrades. Returns True if the child asked Otis to look again (offered when the AI could not answer)."""
    coach = res.get("vocab_coach")
    if not isinstance(coach, dict) or not isinstance(coach.get("upgrades"), list):
        return False                      # nothing yet, or a piece marked before this version
    st.markdown("### 🔑 Make your own writing stronger")
    if coach["upgrades"]:
        st.caption("Otis found these places in your writing. Try them in your next draft, and tap ➕ to keep one in your word list.")
    elif not coach.get("backup"):
        st.info("Your word choices were strong this time. Keep collecting new words in the Vocabulary Vault!")
    for kind in KINDS:
        rows = coach_rows(coach, genre, kind)
        if not rows:
            continue
        try:
            from vocabulary_vault import render_suggestion_table

            render_suggestion_table(rows, f"{key_prefix}_coach_{kind}", award_xp, title=TITLES[kind])
        except Exception as exc:           # an older vocabulary_vault.py without the table: plain list instead
            print(f"[otis] vocab coach: table unavailable, using a plain list: {exc}")
            for r in rows:
                st.markdown(f"**{html.escape(r['text'])}** - {html.escape(r['meaning'])}  \n*{html.escape(r['example'])}*")
    if coach.get("backup"):
        st.caption("Otis was too busy to look at every sentence just now.")
        return st.button("🦉 Ask Otis to look again", key=f"{key_prefix}_coach_again")
    return False
