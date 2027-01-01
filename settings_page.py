"""The Settings page: who gets this child's feedback and weekly reports."""
import streamlit as st

from parent_reports import render_parent_reports


def render_settings(db, profile):
    st.markdown("## ⚙️ Settings")
    st.caption("This page is for a parent, carer or teacher.")
    render_parent_reports(db, profile)
