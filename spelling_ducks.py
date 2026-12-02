"""Spelling Ducks: loads questions from spelling_ducks.csv and shows the game in Streamlit.

In the Game Arena it runs as a two-way Streamlit component, so the app learns how the student did and can award XP.

Usage in your app:
    from spelling_ducks import render_spelling_ducks
    render_spelling_ducks()                      # all questions (no XP)
    render_spelling_ducks(level="lower")         # only rows marked lower (or all)

Questions come from the Supabase table "spelling_ducks" first; if that is empty or unreachable the game falls back to
spelling_ducks.csv (optional). The game page itself lives in spelling_ducks_page.py.

Columns: category, level, sound (optional), sentence, answer, wrong1, wrong2, wrong3 (optional), hint
    sound = the sound being practised, e.g. "shun: tion / sion / cian". It is shown to the student as a clue
    about WHICH sound to listen for, and used to group the words they need to practise.
"""
import csv
import json
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
REQUIRED = ("category", "sentence", "answer", "wrong1", "wrong2")
XP_PER_WORD = 2  # XP for each word spelled right for the first time in a session


def _find(name):
    """Find one of the game's data files next to this script, in a sub-folder, or in the working folder."""
    for folder in (HERE, HERE / "spelling_ducks", HERE / "data", HERE / "assets", Path.cwd()):
        if (folder / name).is_file():
            return folder / name
    for found in HERE.rglob(name):  # last resort: anywhere inside the app folder
        if found.is_file() and "_spelling_ducks_component" not in found.parts:
            return found
    raise FileNotFoundError(
        f"Could not find {name}. Add spelling_ducks.py, spelling_ducks.html and spelling_ducks.csv "
        f"to the same folder in your repo (looked in {HERE})."
    )


def _supabase_client():
    import streamlit as st

    client = st.session_state.get("supabase")
    if client is None:
        try:
            if "supabase" in st.secrets:
                from supabase import create_client
                sb = st.secrets["supabase"]
                client = create_client(sb["url"], sb["key"])
        except Exception:
            client = None
    return client


def _fetch_supabase_rows(table):
    """All rows of the table (cached for 10 minutes). Raises if Supabase can't be reached, so failures aren't cached."""
    import streamlit as st

    @st.cache_data(ttl=600, show_spinner=False)
    def _cached(table_name):
        client = _supabase_client()
        if client is None:
            raise RuntimeError("Supabase is not configured.")
        return client.table(table_name).select("*").limit(5000).execute().data or []

    return _cached(table)


def _validate(rows, level, first_row=1):
    """Turn raw rows (CSV or Supabase) into clean questions. Returns (questions, problems)."""
    questions, problems, seen = [], [], set()
    for n, row in enumerate(rows, start=first_row):
        r = {k: ("" if v is None else str(v)).strip() for k, v in row.items() if k}
        if not all(r.get(k) for k in REQUIRED):
            problems.append(f"Row {n}: category, sentence, answer, wrong1 and wrong2 are all needed.")
            continue
        if "___" not in r["sentence"]:
            problems.append(f"Row {n}: the sentence needs ___ where the word goes.")
            continue
        wrongs = [r.get(k, "") for k in ("wrong1", "wrong2", "wrong3") if r.get(k)]
        if r["answer"] in wrongs or len(set(wrongs)) != len(wrongs):
            problems.append(f"Row {n}: the answer and wrong spellings must all be different.")
            continue
        key = (r["sentence"], r["answer"])
        if key in seen:
            problems.append(f"Row {n}: duplicate of an earlier row.")
            continue
        seen.add(key)
        row_level = (r.get("level") or "all").lower()
        if level and row_level not in ("all", level.lower()):
            continue
        r["level"] = row_level
        questions.append(r)
    return questions, problems


def _read_csv(csv_path):
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{csv_path} is missing columns: {', '.join(missing)}")
        return list(reader)


def load_questions(csv_path=None, level=None, table="spelling_ducks"):
    """Return (questions, problems). Supabase first, then the CSV (or only the CSV if csv_path is given).

    Bad rows are skipped and listed in problems.
    """
    if csv_path is None:
        try:
            rows = _fetch_supabase_rows(table)
            if rows:
                return _validate(rows, level, first_row=1)
        except Exception:
            pass  # fall through to the CSV
    try:
        path = Path(csv_path) if csv_path else _find("spelling_ducks.csv")
    except FileNotFoundError:
        raise FileNotFoundError(
            f"No questions found. The Supabase table '{table}' is empty or unreachable, "
            "and spelling_ducks.csv is not in the repo."
        )
    return _validate(_read_csv(path), level, first_row=2)


def _page_html():
    """The game page: embedded in spelling_ducks_page.py, or spelling_ducks.html if that file is used instead."""
    try:
        from spelling_ducks_page import PAGE_HTML
        return PAGE_HTML
    except ImportError:
        return Path(_find("spelling_ducks.html")).read_text(encoding="utf-8")


def build_html(questions, seen_ids=None, rounds=10, html_path=None):
    """Standalone version (data baked into the page). Used as a fallback and for testing."""
    html = Path(html_path).read_text(encoding="utf-8") if html_path else _page_html()
    payload = json.dumps(
        {"questions": questions, "seen": list(seen_ids or []), "rounds": rounds},
        ensure_ascii=False,
    ).replace("</", "<\\/")
    return html.replace("/*__DUCKS_DATA__*/", f"window.DUCKS_DATA={payload};")


def _component_dir():
    """Write the game page into a folder Streamlit can serve as a component."""
    page = _page_html().encode("utf-8")
    for base in (HERE, Path(tempfile.gettempdir())):
        try:
            folder = base / "_spelling_ducks_component"
            folder.mkdir(exist_ok=True)
            dst = folder / "index.html"
            if not dst.exists() or dst.read_bytes() != page:
                dst.write_bytes(page)
            return folder
        except OSError:
            continue
    raise OSError("Could not prepare the Spelling Ducks component folder.")


def _get_component():
    import streamlit as st
    import streamlit.components.v1 as components

    @st.cache_resource
    def _declare(path):
        return components.declare_component("spelling_ducks", path=path)

    return _declare(str(_component_dir()))


def _handle_result(result, award_xp):
    """Award XP when the game reports a finished round (each word pays out once per session)."""
    import streamlit as st
    import game_common as gc

    if not isinstance(result, dict) or not result.get("nonce"):
        return
    if st.session_state.get("ducks_last_nonce") == result["nonce"]:
        return  # this finished round was already handled
    st.session_state["ducks_last_nonce"] = result["nonce"]
    gc.claim_many("spelling_ducks", result.get("correctIds", []), "word", XP_PER_WORD, award_xp)
    gc.show_flash()


def render_spelling_ducks(csv_path=None, level=None,
                          seen_ids=None, rounds=10, height=680, show_problems=True,
                          award_xp=None, log_activity=None):
    import streamlit as st
    import streamlit.components.v1 as components
    import game_common as gc

    gc.celebrate()
    try:
        questions, problems = load_questions(csv_path, level)
    except (FileNotFoundError, ValueError) as exc:
        st.error("Spelling Ducks can't start because it has no questions yet.")
        st.caption(f"Teacher note: {exc}")
        return
    if problems and show_problems:
        with st.expander(f"{len(problems)} row(s) in the spelling CSV were skipped"):
            st.write("\n".join(f"- {p}" for p in problems))

    payload = {"questions": questions, "seen": list(seen_ids or []), "rounds": rounds}
    try:
        component = _get_component()
        result = component(data=payload, height=height, key=f"spelling_ducks_{level or 'all'}", default=None)
    except Exception:  # if the two-way component can't start, the game still plays (just without XP)
        try:
            components.html(build_html(questions, seen_ids, rounds), height=height, scrolling=False)
        except (FileNotFoundError, ImportError) as exc:
            st.error("Spelling Ducks can't start because its game page isn't set up yet.")
            st.caption(f"Teacher note: {exc}")
        return
    _handle_result(result, award_xp)


def render_spelling_ducks_game(age_band=None, award_xp=None, student_id=None, log_activity=None):
    """Entry point used by games_arena.py: picks the level from the student's age band and awards XP."""
    import streamlit as st
    import game_common as gc

    band = gc.pick_band(st.container(), "Level", "ducks_band_selector", "lower", age_band)
    render_spelling_ducks(level=band, award_xp=award_xp, log_activity=log_activity)
