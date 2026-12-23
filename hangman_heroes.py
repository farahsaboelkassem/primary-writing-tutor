"""Hangman Heroes: a hangman-style game for point-scoring words, key phrases and saved vocabulary."""
import streamlit as st

import game_common as gc
import word_games_common as wg

GAME_ID = "hangman_heroes"
MAX_WRONG = 6
HINT_COST = 5
LIFE_BONUS = 5   # in-game points per life left

CSS = """
<style>
.hm-word{display:flex;flex-wrap:wrap;gap:6px 18px;justify-content:center;margin:10px 0}
.hm-group{display:flex;gap:5px}
.hm-letter{width:30px;height:38px;border-bottom:3px solid currentColor;display:flex;align-items:flex-end;
  justify-content:center;font-size:1.5rem;font-weight:800;color:inherit}
.hm-lives{text-align:center;font-size:1.3rem;margin-bottom:4px}
.st-key-hm_keys [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;gap:4px !important}
.st-key-hm_keys [data-testid="stColumn"]{min-width:0 !important;flex:1 1 0 !important}
.st-key-hm_keys button{padding:0 !important;min-height:38px;width:100%}
</style>
"""

KEY_ROWS = ("ABCDEFGHI", "JKLMNOPQR", "STUVWXYZ")


def gallows_svg(wrong):
    parts = [
        '<circle cx="140" cy="62" r="17"/>',
        '<line x1="140" y1="79" x2="140" y2="130"/>',
        '<line x1="140" y1="92" x2="118" y2="114"/>',
        '<line x1="140" y1="92" x2="162" y2="114"/>',
        '<line x1="140" y1="130" x2="122" y2="165"/>',
        '<line x1="140" y1="130" x2="158" y2="165"/>',
    ]
    frame = ('<line x1="10" y1="190" x2="110" y2="190"/><line x1="60" y1="190" x2="60" y2="20"/>'
             '<line x1="60" y1="20" x2="140" y2="20"/><line x1="140" y1="20" x2="140" y2="45"/>')
    return ('<div style="text-align:center"><svg width="180" height="200" viewBox="0 0 180 200" '
            'fill="none" stroke-width="5" stroke-linecap="round">'
            f'<g stroke="#94a3b8">{frame}</g><g stroke="#6366f1">{"".join(parts[:wrong])}</g></svg></div>')


def _wrong(r):
    return sorted(l for l in r["guessed"] if l not in r["entry"]["word"])


def _solved(r):
    return all((not c.isalpha()) or c in r["guessed"] for c in r["entry"]["word"])


def _guess(letter):
    """Letter-button callback: only changes the game state. XP is paid in render, once."""
    r = st.session_state.get("hm_round")
    if not r or r["status"] != "playing" or letter in r["guessed"]:
        return
    r["guessed"].add(letter)
    if _solved(r):
        r["status"] = "won"
    elif len(_wrong(r)) >= MAX_WRONG:
        r["status"] = "lost"


def _word_html(r, reveal=False):
    groups = []
    for chunk in r["entry"]["word"].split(" "):
        cells = []
        for c in chunk:
            show = reveal or (not c.isalpha()) or c in r["guessed"]
            cells.append(f'<div class="hm-letter">{c if show else "&nbsp;"}</div>')
        groups.append(f'<div class="hm-group">{"".join(cells)}</div>')
    return f'<div class="hm-word">{"".join(groups)}</div>'


def _settle(r, award_xp):
    """Pay out a finished game exactly once."""
    r["settled"] = True
    r["points"] = 0
    r["xp"] = 0
    if r["status"] == "won":
        lives_left = MAX_WRONG - len(_wrong(r))
        r["points"] = max(r["entry"]["points"] + LIFE_BONUS * lives_left
                          - (HINT_COST if r["hint_used"] else 0), 1)
        wg.add_session_points(r["points"])
        r["xp"] = gc.claim_xp(GAME_ID, r["entry"]["word"].lower(), "win",
                              wg.xp_for(r["entry"], r["hint_used"]), award_xp)
        if r["source"] == wg.SAVED_SOURCE:
            wg.bump_practice(r["entry"])
        gc.queue_balloons()


def _show_result(r, student_id):
    entry = r["entry"]
    st.markdown(gallows_svg(len(_wrong(r))), unsafe_allow_html=True)
    st.markdown(_word_html(r, reveal=True), unsafe_allow_html=True)
    if r["status"] == "won":
        xp = f" and **+{r['xp']} XP**" if r.get("xp") else ""
        st.success(f"Hero! You solved it and scored {r['points']} points{xp}.")
    else:
        st.error("Good try! Now you know it for next time.")
    if entry["hint"]:
        st.caption(f"Meaning: {entry['hint']}")
    if r["source"] != wg.SAVED_SOURCE:
        if r["saved"]:
            st.caption("💎 Saved to your word list.")
        elif st.button("💎 Add this word to my word list", key="hm_save"):
            r["saved"] = wg.add_to_saved(student_id, entry)
            gc.flash("💎 Saved to your word list!" if r["saved"] else "Couldn't save that word right now.")
            st.rerun()


def render_hangman_heroes(age_band=None, award_xp=None, student_id=None, log_activity=None):
    S = st.session_state
    gc.celebrate()
    st.markdown(CSS, unsafe_allow_html=True)
    st.caption(f"Guess the word or phrase before you run out of lives. You have {MAX_WRONG} ❤️. "
               "Harder words score more points!")
    pool, source = wg.choose_pool("hm", student_id, age_band, min_len=3, max_len=22)
    r = S.get("hm_round")

    if r and r["status"] != "playing" and not r.get("settled"):
        _settle(r, award_xp)
        st.rerun()   # shows the balloons and XP toast queued above

    if r is None or r["status"] != "playing":
        if r is not None:
            _show_result(r, student_id)
        if S.get("wg_points"):
            st.caption(f"⭐ Word-game points this visit: {S['wg_points']}")
        if st.button("▶ Start game" if r is None else "➡ Next word", type="primary", key="hm_start"):
            entry = wg.pick_word(pool, GAME_ID)
            if entry is None:
                st.warning("No words match those choices. Try a different list or topic.")
            else:
                S.hm_round = {"entry": entry, "guessed": set(), "status": "playing",
                              "hint_used": False, "source": source, "saved": False}
                st.rerun()
        return

    entry = r["entry"]
    left = MAX_WRONG - len(_wrong(r))
    st.markdown(f'<div class="hm-lives">{"❤️" * left}{"🖤" * (MAX_WRONG - left)}</div>', unsafe_allow_html=True)
    st.markdown(gallows_svg(len(_wrong(r))), unsafe_allow_html=True)
    st.markdown(_word_html(r), unsafe_allow_html=True)
    st.caption(f"Topic: {entry['category']} · Worth {entry['points']} points"
               + (f" · Wrong letters: {' '.join(_wrong(r))}" if _wrong(r) else ""))

    with st.container(key="hm_keys"):
        for row in KEY_ROWS:
            for col, letter in zip(st.columns(9), row):
                col.button(letter, key=f"hm_k_{letter}", on_click=_guess, args=(letter,),
                           disabled=letter in r["guessed"])

    if r["hint_used"]:
        letters = sum(c.isalpha() for c in entry["word"])
        st.info(f"💡 Clue: {entry['hint'] or f'It has {letters} letters.'}")
    elif st.button(f"💡 Need a clue? (−{HINT_COST} points)", key="hm_hint"):
        r["hint_used"] = True
        st.rerun()
