"""Single-password gate for the deployed app."""

import hmac
import os

import streamlit as st


def require_password() -> None:
    """Block the page until the correct password is entered.

    Skipped when APP_PASSWORD isn't set (local dev). On Modal, serve.py
    guarantees it is set.
    """
    col1, _ = st.columns([1, 1])
    with col1:
        expected = os.getenv("APP_PASSWORD")
        if not expected or st.session_state.get("authenticated"):
            return

        def check() -> None:
            entered = st.session_state.pop("password_input", "")
            entered, target = entered.strip(), expected.strip()
            ok = hmac.compare_digest(entered.encode(), target.encode())
            st.session_state.debug_lengths = (len(entered), len(target))  # TEMP: remove after fixing
            st.session_state.authenticated = ok
            st.session_state.password_failed = not ok

        st.title("French Translator Login")
        st.text_input("Password", type="password", key="password_input", on_change=check)
        if st.session_state.get("password_failed"):
            st.error("Wrong password.")
        st.stop()