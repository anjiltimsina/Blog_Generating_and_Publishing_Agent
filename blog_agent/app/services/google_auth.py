"""Checks a Google sign-in. The browser gets an ID token from Google's own button;
we verify its signature, audience and expiry with Google's public keys."""
from google.auth import exceptions as google_exceptions
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app.core.config import settings

_transport = google_requests.Request()


class GoogleAuthError(Exception):
    pass


def verify_google_token(credential: str) -> str:
    """The verified, lower-case email in a Google ID token. Raises GoogleAuthError."""
    if not settings.google_client_id:
        raise GoogleAuthError("Google sign-in is not set up on this server.")
    try:
        info = id_token.verify_oauth2_token(credential, _transport, settings.google_client_id)
    except (ValueError, google_exceptions.GoogleAuthError):  # bad token, or Google's keys unreachable
        raise GoogleAuthError("Google sign-in could not be verified. Please try again.") from None
    if not info.get("email") or not info.get("email_verified"):
        raise GoogleAuthError("This Google account has no verified email address.")
    return info["email"].lower()