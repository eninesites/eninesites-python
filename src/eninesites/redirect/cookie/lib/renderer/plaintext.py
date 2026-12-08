"""The redirect.cookie views as terminal text.

Every line this noun's cli prints is written here. Each ``print_<verb>`` takes that verb's
result and writes it; it reads no store and decides nothing.
"""

from __future__ import annotations

import sys

from eninesites.lib.renderer import text

from ..results import DeleteCookie, GetCookie, ReplaceCookie

COLUMNS = ["id", "cookie_name", "cookie_value", "target"]


def print_get(result: GetCookie) -> None:
    """``redirect cookie get`` as text."""
    text.record(result, COLUMNS)


def print_replace(result: ReplaceCookie) -> None:
    """``redirect cookie replace`` as text."""
    text.record(result, COLUMNS)


def print_delete(result: DeleteCookie) -> None:
    """``redirect cookie delete`` as text."""
    text.line(f"Removed the homepage cookie redirect from {result['domain']}")


def error(message: str) -> None:
    """A refusal the api raised, on stderr, so stdout stays empty."""
    print(message, file=sys.stderr)
