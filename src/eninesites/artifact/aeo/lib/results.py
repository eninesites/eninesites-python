"""The shapes the artifact AEO api returns: one TypedDict per verb, and its rows.

The one home of every AEO result shape. The server's artifact AEO record is the
artifact's FAQs; the six-W fields it once carried are gone from the API (server #175).
"""

from __future__ import annotations

from typing import TypedDict


class FaqRow(TypedDict, total=False):
    """One FAQ question/answer pair on the artifact."""

    id: int
    question: str
    answer: str


class AeoRow(TypedDict, total=False):
    """An artifact's AEO data: its FAQs."""

    faqs: list[FaqRow]


class GetAeo(TypedDict):
    """What ``artifact aeo get`` returns: the artifact's FAQs (an empty list when none)."""

    domain: str
    slug: str
    aeo: AeoRow


class CreateAeo(TypedDict):
    """What ``artifact aeo create`` returns: the FAQs as saved."""

    domain: str
    slug: str
    aeo: AeoRow


class UpdateAeo(TypedDict):
    """What ``artifact aeo update`` returns: the FAQs as saved."""

    domain: str
    slug: str
    aeo: AeoRow


class DeleteAeo(TypedDict):
    """What ``artifact aeo delete`` returns."""

    domain: str
    slug: str
    deleted: bool
