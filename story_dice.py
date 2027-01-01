"""Story Dice: genre vocabulary the student rolls, uses in their story, and earns Bonus XP for.

Words live in the Supabase table `story_dice_vocab` (see story_dice_schema.sql). If the database
cannot be reached, the app falls back to the local CSV so the dice never disappear.
"""
import os
import re

import pandas as pd
import streamlit as st

from stages import content_level, levels_in

TABLE = "story_dice_vocab"
CSV_FALLBACK = "inkight_fiction_vocab_expanded.csv"
PAGE_SIZE = 1000

DICE_XP_PER_WORD = 15
DICE_XP_MAX = 45

CATEGORIES = ("character", "setting_relic", "verb")
SLOT_LABELS = {
    "character": "🧙 Character / Creature",
    "setting_relic": "🏰 Setting / Relic",
    "verb": "⚡ Action Verb",
}

# Dojo story genre (FICTION_STYLES["Genres"]) -> genre tags in the vocabulary table.
# Genres that are not listed here (Realistic Fiction, Fables, Texts with Dilemmas, the Skills
# styles) simply don't show dice. Add a line here when you add words for a new genre.
GENRE_MAP = {
    "Fantasy": ["fantasy", "mythology"],
    "Myths and Legends": ["mythology", "fantasy"],
    "Traditional Tales / Fairy Tales": ["fantasy", "mythology"],
    "Adventure": ["adventure"],
    "Science Fiction": ["scifi"],
    "Mystery": ["mystery"],
}

_REQUIRED = ["word", "genre", "category", "band", "definition", "sensory_detail", "example_sentence"]


# ------------------------------------------------------------------
# Loading the word bank
# ------------------------------------------------------------------
def _clean(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty or any(c not in df.columns for c in _REQUIRED):
        return pd.DataFrame(columns=_REQUIRED)
    df = df.copy()
    for col in ("word", "genre", "category", "band"):
        df[col] = df[col].astype(str).str.strip().str.lower()
    for col in ("definition", "sensory_detail", "example_sentence"):
        df[col] = df[col].fillna("").astype(str).str.strip()
    return df[df["word"] != ""].reset_index(drop=True)


def _load_from_supabase(client) -> pd.DataFrame:
    rows, start = [], 0
    while True:
        resp = (
            client.table(TABLE)
            .select("*")
            .eq("active", True)
            .order("id")
            .range(start, start + PAGE_SIZE - 1)
            .execute()
        )
        batch = resp.data or []
        rows.extend(batch)
        if len(batch) < PAGE_SIZE:
            break
        start += PAGE_SIZE
    return pd.DataFrame(rows)


def _load_from_csv(csv_path: str) -> pd.DataFrame:
    here = os.path.dirname(os.path.abspath(__file__))
    for candidate in (csv_path, os.path.join(here, csv_path)):
        if os.path.exists(candidate):
            return pd.read_csv(candidate)
    return pd.DataFrame()


@st.cache_data(ttl=600, show_spinner=False)
def load_vocab_bank(_client=None, csv_path: str = CSV_FALLBACK) -> pd.DataFrame:
    """Supabase first, local CSV second. Cached for 10 minutes so new words appear without a redeploy.
    (The leading underscore tells Streamlit not to try to hash the database client.)"""
    if _client is not None:
        try:
            df = _clean(_load_from_supabase(_client))
            if not df.empty:
                return df
        except Exception as exc:
            print(f"[otis] story dice: database read failed, using the CSV instead: {exc}")
    try:
        return _clean(_load_from_csv(csv_path))
    except Exception as exc:
        print(f"[otis] story dice: CSV read failed: {exc}")
        return pd.DataFrame(columns=_REQUIRED)


# ------------------------------------------------------------------
# Rolling
# ------------------------------------------------------------------
def band_key(age_band: str) -> str:
    return content_level(age_band)


def roll_dice(df: pd.DataFrame, genres, band: str, previous: dict | None = None) -> dict:
    """One character, one setting/relic and one verb. Prefers the student's band, falls back to any band
    for that slot, and avoids repeating the word they just had when there is another to pick."""
    previous = previous or {}
    pool = df[df["genre"].isin([g.lower() for g in genres])]
    roll = {}
    for cat in CATEGORIES:
        slot = pool[pool["category"] == cat]
        banded = slot[slot["band"].isin(levels_in(band))]
        if not banded.empty:
            slot = banded
        if slot.empty:
            continue
        last = (previous.get(cat) or {}).get("word")
        fresh = slot[slot["word"] != last]
        if not fresh.empty:
            slot = fresh
        roll[cat] = slot.sample(n=1).iloc[0].to_dict()
    return roll


# ------------------------------------------------------------------
# Session helpers (the Dojo rolls, the Marking Arena reads)
# ------------------------------------------------------------------
def _publish(roll: dict, genre_label: str):
    items = [roll[c] for c in CATEGORIES if c in roll]
    st.session_state["story_dice_items"] = items
    st.session_state["story_dice_words"] = [i["word"] for i in items]
    st.session_state["story_dice_genre"] = genre_label


def clear_story_dice():
    for key in ("story_dice_items", "story_dice_words", "story_dice_genre"):
        st.session_state.pop(key, None)


def current_dice() -> list:
    """The words currently on the student's dice (list of dicts), or []."""
    return list(st.session_state.get("story_dice_items") or [])


# ------------------------------------------------------------------
# The widget
# ------------------------------------------------------------------
def story_dice_ready(selected_genre: str, client=None) -> bool:
    """Are there dice for this kind of story?"""
    return selected_genre in GENRE_MAP and not load_vocab_bank(client, CSV_FALLBACK).empty


def render_story_dice(selected_genre: str, age_band: str, client=None, csv_path: str = CSV_FALLBACK) -> list:
    """Shows the dice for a fiction genre. Returns the rolled words (and remembers them for the Marking Arena)."""
    if selected_genre not in GENRE_MAP:
        clear_story_dice()
        return []

    df = load_vocab_bank(client, csv_path)
    if df.empty:
        clear_story_dice()
        return []

    band = band_key(age_band)
    state_key = f"story_dice_{re.sub(r'[^a-zA-Z0-9]', '_', selected_genre)}_{band}"
    genres = GENRE_MAP[selected_genre]

    if state_key not in st.session_state:
        st.session_state[state_key] = roll_dice(df, genres, band)

    with st.container(border=True):
        head, btn = st.columns([3, 1])
        with head:
            st.markdown(f"### 🎲 {selected_genre} Story Dice")
            st.caption(
                f"Use your rolled words in your story. Each word used well earns "
                f"**+{DICE_XP_PER_WORD} Bonus XP** (up to +{DICE_XP_MAX})!"
            )
        with btn:
            if st.button("🎲 Roll Again", key=f"btn_{state_key}", use_container_width=True):
                st.session_state[state_key] = roll_dice(df, genres, band, previous=st.session_state.get(state_key))
                st.rerun()

        roll = st.session_state[state_key]
        if not roll:
            clear_story_dice()
            st.info("More words are on their way for this story type!")
            return []

        cols = st.columns(3)
        for idx, cat in enumerate(CATEGORIES):
            item = roll.get(cat)
            if not item:
                continue
            with cols[idx]:
                st.markdown(f"**{SLOT_LABELS[cat]}**")
                st.markdown(f"#### {item['word'].title()}")
                st.write(f"*{item['definition']}*")
                if item.get("sensory_detail"):
                    st.caption(f"✨ **Sensory spark:** {item['sensory_detail']}")
                if item.get("example_sentence"):
                    st.caption(f"📖 *{item['example_sentence']}*")

    _publish(roll, selected_genre)
    return st.session_state["story_dice_words"]


# ------------------------------------------------------------------
# Bonus XP
# ------------------------------------------------------------------
def _forms(word: str) -> set:
    w = word.lower().strip()
    forms = {w, w + "s", w + "es"}
    if w.endswith("e"):
        forms |= {w + "d", w[:-1] + "ing"}
    elif w.endswith("y") and len(w) > 2 and w[-2] not in "aeiou":
        forms |= {w[:-1] + "ies", w[:-1] + "ied", w + "ing"}
    else:
        forms |= {w + "ed", w + "ing", w + w[-1] + "ed", w + w[-1] + "ing"}
    return forms


def word_appears(word: str, text: str) -> bool:
    pattern = r"\b(?:" + "|".join(re.escape(f) for f in sorted(_forms(word), key=len, reverse=True)) + r")\b"
    return re.search(pattern, text or "", flags=re.IGNORECASE) is not None


def score_dice_bonus(model_bonus, items: list, text: str) -> dict:
    """Works out the bonus from the marker's `dice_bonus` answer, checked against the child's actual text.

    - Only words that were really on the dice can earn XP.
    - A noun or setting must genuinely appear in the writing. Verbs are trusted from the marker too,
      because irregular verbs (fly -> flew) won't match a simple spelling check.
    - If the marker gave no usable answer, fall back to a simple "is the word in the text?" check.
    """
    targets = {i["word"].lower(): i for i in items}
    claimed = None
    note = ""
    if isinstance(model_bonus, dict) and isinstance(model_bonus.get("earned"), list):
        claimed = {str(w).strip().lower() for w in model_bonus["earned"]}
        note = str(model_bonus.get("note") or "").strip()[:300]

    earned = []
    for word, item in targets.items():
        present = word_appears(word, text)
        if claimed is None:
            ok = present
        else:
            ok = word in claimed and (present or item.get("category") == "verb")
        if ok:
            earned.append(word)

    xp = min(DICE_XP_MAX, DICE_XP_PER_WORD * len(earned))
    return {"words": list(targets), "earned": earned, "xp": xp, "note": note}


def render_dice_bonus(bonus: dict | None):
    """Small celebration (or gentle nudge) under the marking."""
    if not bonus or not bonus.get("words"):
        return
    earned = bonus.get("earned") or []
    with st.container(border=True):
        if earned:
            st.markdown(f"### 🎲 Story Dice Bonus: +{bonus.get('xp', 0)} XP")
            st.write("You used: " + ", ".join(f"**{w.title()}**" for w in earned))
        else:
            st.markdown("### 🎲 Story Dice")
            st.write("None of your dice words made it into this piece. Roll again next time and try to weave them in!")
        missed = [w for w in bonus["words"] if w not in earned]
        if earned and missed:
            st.caption("Still to try: " + ", ".join(w.title() for w in missed))
        if bonus.get("note"):
            st.caption(bonus["note"])
