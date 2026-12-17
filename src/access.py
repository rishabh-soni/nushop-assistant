"""Shared reviewer access for the hosted demo."""
import hashlib
import hmac
import os
import re

import streamlit as st


def check_password():
    password = st.session_state.pop("review_password", "")
    st.session_state.attempt = hashlib.sha256(password.encode()).hexdigest()


def require_access():
    state = st.session_state
    expected = os.getenv("NUSHOP_REVIEW_SHA256", "")
    if not expected and os.getenv("NUSHOP_LOCAL_DEMO") == "1":
        return

    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        state.clear()
        st.error("Reviewer access is not configured. Please contact the sender.")
        st.stop()

    # Recheck against the current verifier on every run, including after rotation.
    if hmac.compare_digest(state.get("attempt", ""), expected):
        st.button("Sign out", on_click=state.clear)
        return

    failed = "attempt" in state
    if failed:
        state.clear()
    st.markdown("**NuShop**　 /　 Shopping assistant")
    st.title("Reviewer access")
    st.write("Enter the password shared with your demo link.")
    with st.form("access", clear_on_submit=True):
        st.text_input("Password", type="password", key="review_password", max_chars=128)
        st.form_submit_button("Open demo", type="primary", on_click=check_password)
    if failed:
        st.error("Incorrect password. Please try again.")
    st.stop()
