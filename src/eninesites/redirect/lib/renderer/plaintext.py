"""The redirect views as terminal text.

Every line this noun's cli prints is written here. Each ``print_<verb>`` takes that verb's
result and writes it; it reads no store and decides nothing.
"""

from __future__ import annotations

import sys

from eninesites.lib.renderer import text

from ..results import (
    CreateRedirect,
    DeleteRedirect,
    GetRedirect,
    ListRedirect,
    UpdateRedirect,
)

COLUMNS = ["id", "path", "target"]


def print_list(result: ListRedirect) -> None:
    """``redirect list`` as text: one row per redirect."""
    text.table(result["results"], COLUMNS)


def print_create(result: CreateRedirect) -> None:
    """``redirect create`` as text."""
    text.record(result, COLUMNS)


def print_get(result: GetRedirect) -> None:
    """``redirect get`` as text."""
    text.record(result, COLUMNS)


def print_update(result: UpdateRedirect) -> None:
    """``redirect update`` as text."""
    text.record(result, COLUMNS)


def print_delete(result: DeleteRedirect) -> None:
    """``redirect delete`` as text."""
    text.line(f"Deleted redirect {result['id']} from {result['domain']}")


def error(message: str) -> None:
    """A refusal the api raised, on stderr, so stdout stays empty."""
    print(message, file=sys.stderr)
