"""Offline Google identity and access tests. No real OAuth or media calls."""
from unittest import TestCase
from unittest.mock import patch
from time import time

from streamlit.testing.v1 import AppTest
import streamlit as st
import web_auth

EMAIL = "editor@example.org"


def identity(**changes):
    return dict({"is_logged_in": True, "iss": web_auth.GOOGLE, "email": EMAIL,
                 "email_verified": True, "exp": int(time()) + 3600}, **changes)


class AccessTest(TestCase):
    def tearDown(self):
        st.cache_data.clear()

    def test_claims(self):
        self.assertTrue(web_auth.approved(identity(email=EMAIL.upper()), {EMAIL}))
        for changes in [dict(email="other@example.org"), dict(email_verified=False),
                        dict(email_verified="true"), dict(iss="another-provider"),
                        dict(is_logged_in=False), dict(exp=0), dict(exp=None), dict(email=None)]:
            self.assertFalse(web_auth.approved(identity(**changes), {EMAIL}))

    def test_config(self):
        config: dict = dict(auth=dict(client_id="test.apps.googleusercontent.com", client_secret="dummy",
                                server_metadata_url=web_auth.METADATA, cookie_secret="x"*40,
                                redirect_uri="http://localhost:8510/oauth2callback"),
                      access=dict(allowed_emails=[EMAIL.upper()]))
        with patch.object(st, "secrets", config):
            self.assertEqual(web_auth.configuration(), {EMAIL})
            config["access"]["allowed_emails"] = EMAIL
            self.assertFalse(web_auth.configuration())

    def test_closed_by_default(self):
        with patch.object(web_auth, "configuration", return_value=set()), patch("sources.fetch") as fetch:
            page = AppTest.from_file("streamlit_app.py").run(timeout=10)
            self.assertFalse(page.exception)
            self.assertIn("locked", page.warning[0].value)
            self.assertFalse(page.button)
            fetch.assert_not_called()

    def test_sign_in_denial_and_revocation(self):
        user = {"is_logged_in": False}
        allowed = {EMAIL}
        with patch.object(web_auth, "configuration", return_value=allowed), patch.object(st, "user", user), \
             patch.object(st, "login") as login, patch.object(st, "logout") as logout, \
             patch("sources.fetch", return_value=([], [])) as fetch:
            page = AppTest.from_file("streamlit_app.py").run(timeout=10)
            page.button(key="login").click().run()
            login.assert_called_once()
            user.update(identity(email="stranger@example.org"))
            page.run()
            self.assertIn("Access denied", page.warning[0].value)
            page.button(key="denied_logout").click().run()
            logout.assert_called_once()
            fetch.assert_not_called()
            user.update(identity())
            page.run()
            self.assertTrue(page.button(key="custom"))
            page.session_state["downloads"] = {"private": b"test"}
            allowed.clear()
            page.run()
            self.assertFalse(page.exception)
            self.assertNotIn("downloads", page.session_state)
            self.assertFalse(page.button)
