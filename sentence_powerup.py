"""Power-Up Sentences: Pip is asleep because the sentences are plain. Pick the power-ups that wake Pip up!

Sentences come from the Supabase table "sentence_powerup" first; if it is empty or unreachable the game falls back to
sentence_powerup.csv (optional). The game page itself lives in sentence_powerup_page.py.

In the Game Arena it runs as a two-way Streamlit component, so the app learns how the student did and can award XP.

    from sentence_powerup import render_sentence_powerup
    render_sentence_powerup()                    # all sentences (no XP)
    render_sentence_powerup(level="lower")       # lower (or all) rows only

Columns: level, template, then for slots 1 to 3: slotN_name, slotN_good1, slotN_good2 (optional),
slotN_plain, slotN_why, and finally tip.
The template uses {s1} {s2} {s3}. The plain sentence is built from each slot's "plain" choice.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
SLOT_FIELDS = ("name", "good1", "plain")
NEED = ["template"] + [f"slot{n}_{k}" for n in (1, 2, 3) for k in SLOT_FIELDS]
TABLE = "sentence_powerup"
XP_PER_SENTENCE = 4   # XP the first time a sentence is completed in a session
XP_PERFECT = 3        # extra XP the first time it is completed with no mistakes


def _find(name):
    for folder in (HERE, HERE / "sentence_powerup", HERE / "data", HERE / "assets", Path.cwd()):
        if (folder / name).is_file():
            return folder / name
    raise FileNotFoundError(f"Could not find {name} (looked in {HERE}).")


def _validate(raw_rows, level, first_row=1):
    """Turn raw rows (CSV or Supabase) into clean rows. Returns (rows, problems)."""
    rows, problems, seen = [], [], set()
    for n, raw in enumerate(raw_rows, start=first_row):
        r = {k: ("" if v is None else str(v)).strip() for k, v in raw.items() if k}
        if not all(r.get(c) for c in NEED):
            problems.append(f"Row {n}: template, and each slot's name, good1 and plain, are needed.")
            continue
        if not all(f"{{s{i}}}" in r["template"] for i in (1, 2, 3)):
            problems.append(f"Row {n}: the template needs {{s1}}, {{s2}} and {{s3}}.")
            continue
        clash = [i for i in (1, 2, 3)
                 if r[f"slot{i}_plain"] in (r.get(f"slot{i}_good1"), r.get(f"slot{i}_good2"))]
        if clash:
            problems.append(f"Row {n}: slot {clash[0]} has a plain choice that matches a good choice.")
            continue
        if r["template"] in seen:
            problems.append(f"Row {n}: duplicate template.")
            continue
        seen.add(r["template"])
        row_level = (r.get("level") or "all").lower()
        if level and row_level not in ("all", level.lower()):
            continue
        r["level"] = row_level
        rows.append(r)
    return rows, problems


def _read_csv(csv_path):
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in NEED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{csv_path} is missing columns: {', '.join(missing)}")
        return list(reader)


def load_sentences(csv_path=None, level=None, table=TABLE):
    """Return (rows, problems). Supabase first, then the CSV (or only the CSV if csv_path is given)."""
    if csv_path is None:
        try:
            import game_common as gc
            raw = gc.fetch_rows(table)
            if raw:
                return _validate(raw, level, first_row=1)
        except Exception:
            pass  # fall through to the CSV
    try:
        path = Path(csv_path) if csv_path else _find("sentence_powerup.csv")
    except FileNotFoundError:
        raise FileNotFoundError(
            f"No sentences found. The Supabase table '{table}' is empty or unreachable, "
            "and sentence_powerup.csv is not in the repo."
        )
    return _validate(_read_csv(path), level, first_row=2)


def _page_html():
    try:
        from sentence_powerup_page import PAGE_HTML
        return PAGE_HTML
    except ImportError:
        return _find("sentence_powerup.html").read_text(encoding="utf-8")


def build_html(rows, seen_ids=None, rounds=6, html_path=None):
    """Standalone version (data baked into the page). Used as a fallback and for testing."""
    html = Path(html_path).read_text(encoding="utf-8") if html_path else _page_html()
    payload = json.dumps({"questions": rows, "seen": list(seen_ids or []), "rounds": rounds},
                         ensure_ascii=False).replace("</", "<\\/")
    return html.replace("/*__POWERUP_DATA__*/", f"window.POWERUP_DATA={payload};")


def _handle_result(result, award_xp):
    """Award XP when the game reports a finished round (each sentence pays out once per session)."""
    import streamlit as st
    import game_common as gc

    if not isinstance(result, dict) or not result.get("nonce"):
        return
    if st.session_state.get("powerup_last_nonce") == result["nonce"]:
        return  # this finished round was already handled
    st.session_state["powerup_last_nonce"] = result["nonce"]
    total = gc.claim_many("sentence_powerup", result.get("ids", []), "sentence", XP_PER_SENTENCE, award_xp)
    total += gc.claim_many("sentence_powerup", result.get("perfectIds", []), "perfect", XP_PERFECT, award_xp)
    if total:
        gc.flash(f"⭐ +{total} XP")
    gc.show_flash()


def render_sentence_powerup(csv_path=None, level=None, seen_ids=None, rounds=6, height=760,
                            show_problems=True, award_xp=None, log_activity=None):
    import streamlit as st
    import streamlit.components.v1 as components
    import game_common as gc

    gc.celebrate()
    try:
        rows, problems = load_sentences(csv_path, level)
    except (FileNotFoundError, ValueError) as exc:
        st.error("Power-Up Sentences can't start because it has no sentences yet.")
        st.caption(f"Teacher note: {exc}")
        return
    if problems and show_problems:
        with st.expander(f"{len(problems)} row(s) in the sentence list were skipped"):
            st.write("\n".join(f"- {p}" for p in problems))

    payload = {"questions": rows, "seen": list(seen_ids or []), "rounds": rounds}
    try:
        component = gc.html_component("sentence_powerup", _page_html())
        result = component(data=payload, height=height, key=f"sentence_powerup_{level or 'all'}", default=None)
    except Exception:  # if the two-way component can't start, the game still plays (just without XP)
        try:
            components.html(build_html(rows, seen_ids, rounds), height=height, scrolling=False)
        except (FileNotFoundError, ImportError) as exc:
            st.error("Power-Up Sentences can't start because its game page isn't set up yet.")
            st.caption(f"Teacher note: {exc}")
        return
    _handle_result(result, award_xp)


def render_sentence_powerup_game(age_band=None, award_xp=None, student_id=None, log_activity=None):
    """Entry point used by games_arena.py: picks the level from the student's age band and awards XP."""
    import streamlit as st
    import game_common as gc

    band = gc.pick_band(st.container(), "Level", "powerup_band_selector", "lower", age_band)
    render_sentence_powerup(level=band, award_xp=award_xp, log_activity=log_activity)
