"""The shapes the redirect.cookie api returns: one TypedDict per verb.

The one home of every cookie-redirect result shape. The record follows the server's
``CookieRedirectRule`` (``openapi.json``): a GET or HEAD to ``/`` carrying ``cookie_name``
with exactly ``cookie_value`` is sent to ``target``.
"""

from __future__ import annotations

from typing import TypedDict


class CookieRedirect(TypedDict, total=False):
    """The site's homepage cookie redirect."""

    id: int
    cookie_name: str
    cookie_value: str
    target: str


class GetCookie(CookieRedirect):
    """What ``redirect cookie get`` returns: the redirect."""


class ReplaceCookie(CookieRedirect):
    """What ``redirect cookie replace`` returns: the redirect as set."""


class DeleteCookie(TypedDict):
    """What ``redirect cookie delete`` returns."""

    domain: str
    deleted: bool
