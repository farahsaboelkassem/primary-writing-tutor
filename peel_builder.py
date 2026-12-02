"""PEEL Paragraph Builder: build a paragraph one Point, Evidence, Explanation and Link sentence at a time.

Paragraphs come from the Supabase table "peel_paragraphs" first; if it is empty or unreachable the game falls back to
peel_paragraphs.csv (optional). The game page itself lives in peel_builder_page.py.

In the Game Arena it runs as a two-way Streamlit component, so the app learns how the student did and can award XP.

    from peel_builder import render_peel_builder
    render_peel_builder(level="lower")           # lower (or all) rows only

Columns: item_code, grade_band, topic_title, point_text, evidence_text, explanation_text, link_text,
point_weak, evidence_weak, explanation_weak, link_weak (optional), otis_tip.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
NEED = ("point_text", "evidence_text", "explanation_text", "link_text")
TABLE = "peel_paragraphs"
XP_PER_PARAGRAPH = 6   # XP the first time a paragraph is completed in a session
XP_PERFECT = 4         # extra XP the first time it is completed with no mistakes


def _find(name):
    for folder in (HERE, HERE / "peel_builder", HERE / "data", HERE / "assets", Path.cwd()):
        if (folder / name).is_file():
            return folder / name
    raise FileNotFoundError(f"Could not find {name} (looked in {HERE}).")


def _clean(row):
    return {k: ("" if v is None else str(v).strip()) for k, v in row.items() if k}


def _validate(raw_rows, level, first_row=1):
    """Turn raw rows (CSV or Supabase) into clean rows. Returns (rows, problems)."""
    rows, problems, seen = [], [], set()
    for n, raw in enumerate(raw_rows, start=first_row):
        r = _clean(raw)
        if not all(r.get(k) for k in NEED):
            problems.append(f"Row {n}: point, evidence, explanation and link sentences are all needed.")
            continue
        key = r.get("item_code") or r["point_text"]
        if key in seen:
            problems.append(f"Row {n}: duplicate of an earlier row ({key}).")
            continue
        seen.add(key)
        band = (r.get("grade_band") or "all").lower()
        if level and band not in ("all", level.lower()):
            continue
        rows.append(r)
    return rows, problems


def load_from_csv(csv_path=None, level=None):
    path = Path(csv_path) if csv_path else _find("peel_paragraphs.csv")
    with open(path, newline="", encoding="utf-8-sig") as f:
        return _validate(list(csv.DictReader(f)), level, first_row=2)


def load_paragraphs(csv_path=None, level=None, table=TABLE):
    """Return (rows, problems). Supabase first, then the CSV (or only the CSV if csv_path is given)."""
    if csv_path is None:
        try:
            import game_common as gc
            raw = gc.fetch_rows(table)
            if raw:
                rows, problems = _validate(raw, level, first_row=1)
                if rows:
                    return rows, problems
        except Exception:
            pass  # fall through to the CSV
    try:
        return load_from_csv(csv_path, level)
    except FileNotFoundError:
        raise FileNotFoundError(
            f"No paragraphs found. The Supabase table '{table}' is empty or unreachable, "
            "and peel_paragraphs.csv is not in the repo."
        )


def _page_html():
    try:
        from peel_builder_page import PAGE_HTML
        return PAGE_HTML
    except ImportError:
        return _find("peel_builder.html").read_text(encoding="utf-8")


def build_html(rows, seen_ids=None, rounds=4, html_path=None):
    """Standalone version (data baked into the page). Used as a fallback and for testing."""
    html = Path(html_path).read_text(encoding="utf-8") if html_path else _page_html()
    payload = json.dumps({"questions": rows, "seen": list(seen_ids or []), "rounds": rounds},
                         ensure_ascii=False).replace("</", "<\\/")
    return html.replace("/*__PEEL_DATA__*/", f"window.PEEL_DATA={payload};")


def _handle_result(result, award_xp):
    """Award XP when the game reports a finished round (each paragraph pays out once per session)."""
    import streamlit as st
    import game_common as gc

    if not isinstance(result, dict) or not result.get("nonce"):
        return
    if st.session_state.get("peel_builder_last_nonce") == result["nonce"]:
        return  # this finished round was already handled
    st.session_state["peel_builder_last_nonce"] = result["nonce"]
    total = gc.claim_many("peel_builder", result.get("ids", []), "paragraph", XP_PER_PARAGRAPH, award_xp)
    total += gc.claim_many("peel_builder", result.get("perfectIds", []), "perfect", XP_PERFECT, award_xp)
    if total:
        gc.flash(f"⭐ +{total} XP")
    gc.show_flash()


def render_peel_builder(csv_path=None, level=None, client=None, seen_ids=None, rounds=4, height=820,
                        show_problems=True, award_xp=None, log_activity=None):
    import streamlit as st
    import streamlit.components.v1 as components
    import game_common as gc

    gc.celebrate()
    if client is not None and "supabase" not in st.session_state:
        st.session_state["supabase"] = client
    try:
        rows, problems = load_paragraphs(csv_path, level)
    except (FileNotFoundError, ValueError) as exc:
        st.error("PEEL Paragraph Builder can't start because it has no paragraphs yet.")
        st.caption(f"Teacher note: {exc}")
        return
    if problems and show_problems:
        with st.expander(f"{len(problems)} row(s) in the PEEL list were skipped"):
            st.write("\n".join(f"- {p}" for p in problems))

    payload = {"questions": rows, "seen": list(seen_ids or []), "rounds": rounds}
    try:
        component = gc.html_component("peel_builder", _page_html())
        result = component(data=payload, height=height, key=f"peel_builder_{level or 'all'}", default=None)
    except Exception:  # if the two-way component can't start, the game still plays (just without XP)
        try:
            components.html(build_html(rows, seen_ids, rounds), height=height, scrolling=True)
        except (FileNotFoundError, ImportError) as exc:
            st.error("PEEL Paragraph Builder can't start because its game page isn't set up yet.")
            st.caption(f"Teacher note: {exc}")
        return
    _handle_result(result, award_xp)


def render_peel_builder_game(age_band=None, award_xp=None, student_id=None, log_activity=None):
    """Entry point used by games_arena.py: picks the level from the student's age band and awards XP."""
    import streamlit as st
    import game_common as gc

    band = gc.pick_band(st.container(), "Level", "peel_builder_band_selector", "lower", age_band)
    render_peel_builder(level=band, award_xp=award_xp, log_activity=log_activity)
