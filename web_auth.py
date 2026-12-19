"""Google OIDC access control for the News 60 web app."""
from time import time

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

GOOGLE = "https://accounts.google.com"
METADATA = GOOGLE + "/.well-known/openid-configuration"


def configuration():
    try:
        auth = st.secrets["auth"]
        allowed = st.secrets["access"]["allowed_emails"]
        if (not isinstance(allowed, list) or not allowed
                or not all(isinstance(v, str) and v.count("@") == 1 for v in allowed)
                or auth["server_metadata_url"] != METADATA
                or not auth["client_id"].endswith(".apps.googleusercontent.com")
                or not auth["client_secret"].strip()
                or len(auth["cookie_secret"]) < 32
                or not auth["redirect_uri"].endswith("/oauth2callback")):
            return set()
        return {v.strip().casefold() for v in allowed}
    except (StreamlitSecretNotFoundError, KeyError, TypeError, AttributeError, ValueError):
        return set()


def approved(user, allowed):
    email = user.get("email")
    expiry = user.get("exp")
    return (user.get("is_logged_in") is True
            and user.get("iss") in (GOOGLE, "accounts.google.com")
            and user.get("email_verified") is True
            and isinstance(email, str) and email.strip().casefold() in allowed
            and isinstance(expiry, (int, float)) and expiry > time())


def sign_out():
    st.session_state.clear()
    st.logout()


def require_access():
    allowed = configuration()
    if allowed and approved(st.user, allowed):
        st.session_state["_workspace_active"] = True
        return st.user["email"]
    if st.session_state.get("_workspace_active"):
        st.session_state.clear()
    with st.container(horizontal=True, horizontal_alignment="center"):
        with st.container(width=450, border=True, gap="medium"):
            st.title("News :primary[60]", anchor=False)
            st.badge("Private newsroom", icon=":material/lock:", color="primary")
            if not allowed:
                st.warning("Google sign-in is not configured. The newsroom is locked.")
                st.caption("The owner can complete Google sign-in setup using the project README.")
            elif not st.user.get("is_logged_in"):
                st.write("Sign in with your approved Google account to edit stories and create reels.")
                if st.button("Continue with Google", type="primary", width="stretch", key="login"):
                    st.login()
            else:
                st.warning("Access denied or session expired. Sign in again with an approved Google account.")
                if st.button("Sign out", key="denied_logout", width="stretch"):
                    sign_out()
    st.stop()


def account_menu(email):
    with st.popover("Account", icon=":material/account_circle:"):
        st.text(email)
        st.caption("Download your work before signing out.")
        if st.button("Sign out", key="logout", icon=":material/logout:"):
            sign_out()
