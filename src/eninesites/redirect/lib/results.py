"""The shapes the redirect api returns: one TypedDict per verb, and its rows.

The one home of every path-redirect result shape. A row follows the server's
``RedirectRule`` (``openapi.json``): ``path`` is the site path the redirect covers, blank for
every path the site has no page for; ``target`` is the https address it sends them to.
"""

from __future__ import annotations

from typing import TypedDict


class RedirectRow(TypedDict, total=False):
    """One path redirect."""

    id: int
    path: str
    target: str


class ListRedirect(TypedDict):
    """What ``redirect list`` returns: the site's path redirects."""

    count: int
    results: list[RedirectRow]


class CreateRedirect(RedirectRow):
    """What ``redirect create`` returns: the redirect created."""


class GetRedirect(RedirectRow):
    """What ``redirect get`` returns: the redirect."""


class UpdateRedirect(RedirectRow):
    """What ``redirect update`` returns: the redirect as updated."""


class DeleteRedirect(TypedDict):
    """What ``redirect delete`` returns."""

    domain: str
    id: str
    deleted: bool
