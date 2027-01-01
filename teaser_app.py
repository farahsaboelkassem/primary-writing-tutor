"""The main file for the stand-alone teaser app ("Try Otis"). The full app's main file is still app.py.

Both apps come from this repository. This one only ever shows the teaser: see try_otis.py for how it works and its settings.
"""
import os
from pathlib import Path

import streamlit as st

os.environ["OTIS_TEASER_ONLY"] = "1"      # each Streamlit app runs on its own, so the full app never sees this


@st.cache_resource(show_spinner=False)
def _app_code(path, changed):
    """app.py, read once rather than on every click. changed: its time stamp, so an update is picked up."""
    return compile(Path(path).read_text(encoding="utf-8"), path, "exec")


_path = Path(__file__).resolve().parent / "app.py"
exec(_app_code(str(_path), _path.stat().st_mtime), globals())      # our own file, run here exactly as if it were the main one
