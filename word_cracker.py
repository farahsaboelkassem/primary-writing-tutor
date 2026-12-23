"""Word Cracker: a Wordle-style game for point-scoring words and saved vocabulary."""
from collections import Counter

import streamlit as st

import game_common as gc
import word_games_common as wg

GAME_ID = "word_cracker"
MAX_GUESSES = 6
HINT_COST = 5
GUESS_BONUS = 5   # in-game points per unused guess

CSS = """
<style>
.wc-row{display:flex;gap:6px;justify-content:center;margin:6px 0}
.wc-tile{display:flex;align-items:center;justify-content:center;font-weight:800;border-radius:10px;
  border:2px solid #cbd5e1;color:#1e293b;background:#fff}
.wc-correct{background:#22c55e;border-color:#22c55e;color:#fff}
.wc-present{background:#f59e0b;border-color:#f59e0b;color:#fff}
.wc-absent{background:#94a3b8;border-color:#94a3b8;color:#fff}
.wc-key{min-width:26px;height:36px;padding:0 4px;display:inline-flex;align-items:center;justify-content:center;
  border-radius:6px;background:#e2e8f0;color:#1e293b;font-weight:700;font-size:.85rem;margin:2px}
.wc-key.wc-correct{background:#22c55e;color:#fff}
.wc-key.wc-present{background:#f59e0b;color:#fff}
.wc-key.wc-absent{background:#64748b;color:#fff}
</style>
"""


def score_guess(guess, answer):
    """Per-letter result, handling repeated letters the way Wordle does."""
    result = ["absent"] * len(answer)
    left = Counter()
    for i, (g, a) in enumerate(zip(guess, answer)):
        if g == a:
            result[i] = "correct"
        else:
            left[a] += 1
    for i, g in enumerate(guess):
        if result[i] == "absent" and left[g] > 0:
            result[i] = "present"
            left[g] -= 1
    return result


def _board_html(r):
    answer = r["entry"]["word"]
    n = len(answer)
    size = max(34, min(52, 330 // n - 6))
    font = int(size * 0.5)
    rows = []
    for i in range(MAX_GUESSES):
        if i < len(r["guesses"]):
            g = r["guesses"][i]
            cells = [f'<div class="wc-tile wc-{s}" style="width:{size}px;height:{size}px;font-size:{font}px">{c}</div>'
                     for c, s in zip(g, score_guess(g, answer))]
        else:
            cells = [f'<div class="wc-tile" style="width:{size}px;height:{size}px"></div>'] * n
        rows.append(f'<div class="wc-row">{"".join(cells)}</div>')
    return "".join(rows)


def _keyboard_html(r):
    rank = {"absent": 0, "present": 1, "correct": 2}
    best = {}
    for g in r["guesses"]:
        for c, s in zip(g, score_guess(g, r["entry"]["word"])):
            if c not in best or rank[s] >= rank[best[c]]:
                best[c] = s
    out = []
    for row in ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"):
        keys = "".join(f'<span class="wc-key wc-{best.get(c, "")}">{c}</span>' for c in row)
        out.append(f'<div class="wc-row" style="margin:2px 0">{keys}</div>')
    return "".join(out)


def _finish(r, won, award_xp, source):
    r["status"] = "won" if won else "lost"
    used = len(r["guesses"])
    r["points"] = 0
    r["xp"] = 0
    if won:
        r["points"] = max(r["entry"]["points"] + GUESS_BONUS * (MAX_GUESSES - used)
                          - (HINT_COST if r["hint_used"] else 0), 1)
        wg.add_session_points(r["points"])
        r["xp"] = gc.claim_xp(GAME_ID, r["entry"]["word"].lower(), "win",
                              wg.xp_for(r["entry"], r["hint_used"]), award_xp)
        if source == wg.SAVED_SOURCE:
            wg.bump_practice(r["entry"])
        gc.queue_balloons()


def _show_result(r, student_id):
    entry = r["entry"]
    st.markdown(_board_html(r), unsafe_allow_html=True)
    if r["status"] == "won":
        xp = f" and **+{r['xp']} XP**" if r.get("xp") else ""
        st.success(f"Brilliant! **{entry['word'].capitalize()}** is correct. You scored {r['points']} points{xp}.")
    else:
        st.error(f"Good try! The word was **{entry['word']}**.")
    if entry["hint"]:
        st.caption(f"Meaning: {entry['hint']}")
    if r["source"] != wg.SAVED_SOURCE:
        if r["saved"]:
            st.caption("💎 Saved to your word list.")
        elif st.button("💎 Add this word to my word list", key="wc_save"):
            r["saved"] = wg.add_to_saved(student_id, entry)
            gc.flash("💎 Saved to your word list!" if r["saved"] else "Couldn't save that word right now.")
            st.rerun()


def render_word_cracker(age_band=None, award_xp=None, student_id=None, log_activity=None):
    S = st.session_state
    gc.celebrate()
    st.markdown(CSS, unsafe_allow_html=True)
    st.caption(f"Crack the hidden word in {MAX_GUESSES} tries! Green = right spot, gold = wrong spot, "
               "grey = not in the word. Harder words score more points.")
    pool, source = wg.choose_pool("wc", student_id, age_band, min_len=4, max_len=8, alpha_only=True)
    r = S.get("wc_round")

    if r is None or r["status"] != "playing":
        if r is not None:
            _show_result(r, student_id)
        if S.get("wg_points"):
            st.caption(f"⭐ Word-game points this visit: {S['wg_points']}")
        if st.button("▶ Start game" if r is None else "➡ Next word", type="primary", key="wc_start"):
            entry = wg.pick_word(pool, GAME_ID)
            if entry is None:
                st.warning("No words match those choices. Try a different list or topic.")
            else:
                S.wc_round = {"entry": entry, "guesses": [], "status": "playing",
                              "hint_used": False, "source": source, "saved": False}
                st.rerun()
        return

    entry = r["entry"]
    n = len(entry["word"])
    board = st.container()

    with st.form("wc_form", clear_on_submit=True):
        guess = st.text_input(f"Type a {n}-letter word", max_chars=n)
        go = st.form_submit_button("Guess", type="primary")
    if go:
        g = guess.strip().upper()
        if len(g) != n or not g.isalpha():
            st.warning(f"Please type exactly {n} letters.")
        elif g in r["guesses"]:
            st.warning("You already tried that word.")
        else:
            r["guesses"].append(g)
            if g == entry["word"]:
                _finish(r, True, award_xp, r["source"])
                st.rerun()
            elif len(r["guesses"]) >= MAX_GUESSES:
                _finish(r, False, award_xp, r["source"])
                st.rerun()

    with board:
        st.markdown(_board_html(r), unsafe_allow_html=True)
        st.markdown(_keyboard_html(r), unsafe_allow_html=True)
        st.caption(f"Topic: {entry['category']} · Worth {entry['points']} points · "
                   f"Guess {len(r['guesses'])} of {MAX_GUESSES}")

    if r["hint_used"]:
        st.info(f"💡 Clue: {entry['hint'] or 'It starts with ' + entry['word'][0]}")
    elif st.button(f"💡 Need a clue? (−{HINT_COST} points)", key="wc_hint"):
        r["hint_used"] = True
        st.rerun()
