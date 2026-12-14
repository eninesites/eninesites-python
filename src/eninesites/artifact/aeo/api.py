"""The artifact AEO api: the one place a request becomes a decision.

Every surface (this noun's cli, an MCP tool, a REST route) calls these functions and
nothing below them. Each verb is one function returning one result type from
``lib.results``, plain JSON. A request the api cannot run raises ``ApiError``.

Server route: ``/api/v1/site/<d>/artifacts/<slug>/aeo/`` holds the artifact's FAQs: GET,
POST and PATCH (both replace the list as a whole: an item with ``id`` updates, one without
creates, and an FAQ left out is deleted), DELETE (every FAQ). ``--question`` and
``--answer`` add or change one FAQ by sending the current list back with that change.
"""

# A verb's signature is its lexicon params, one keyword per flag, so the count is the
# lexicon's to decide; pylint's argument cap does not apply to these functions.
# pylint: disable=too-many-arguments

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from eninesites.errors import ApiError
from eninesites.lib.client import credentials
from eninesites.lib.client.http import Client, connect
from eninesites.lib.client.records import (
    integer,
    project,
    request_body,
    required,
    rows,
)
from eninesites.lib.dryrun import PlannedRequest, writes

from .lib.results import AeoRow, CreateAeo, DeleteAeo, FaqRow, GetAeo, UpdateAeo

SLUG = "the artifact's name or slug"
FAQ_ID = "the FAQ to change, from artifact aeo get"


def get_aeo(
    *,
    slug: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> GetAeo:
    """The artifact's FAQs: ``GET .../aeo/``."""
    client = connect(api_key, base_url, project_name, domain)
    target = required(slug, "--slug", SLUG)
    payload = client.get(client.site_path("artifacts", target, "aeo"))
    return {
        "domain": credentials.require_site(client.settings),
        "slug": target,
        "aeo": project(payload, AeoRow),
    }


def _current(client: Client, target: str, body: dict[str, Any]) -> list[Any]:
    """The FAQ list to change: ``--data``'s ``faqs`` when given, else the artifact's own."""
    if "faqs" in body:
        faqs = body["faqs"]
        if not isinstance(faqs, list):
            raise ApiError("--data: 'faqs' must be a list")
        return faqs
    payload = client.get(client.site_path("artifacts", target, "aeo"))
    found = payload.get("faqs") if isinstance(payload, dict) else None
    return [dict(row) for row in rows(found or [], FaqRow)]


def _send(
    client: Client, method: str, target: str, body: dict[str, Any]
) -> tuple[str, str, AeoRow]:
    path = client.site_path("artifacts", target, "aeo")
    payload = client.json(method, path, body=body)
    return credentials.require_site(client.settings), target, project(payload, AeoRow)


@writes
def create_aeo(
    *,
    slug: str | None = None,
    question: str | None = None,
    answer: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    data: Path | None = None,
    dry_run: bool = False,
) -> CreateAeo | PlannedRequest:
    """Add one FAQ, keeping the others, or set the list from ``--data``: ``POST .../aeo/``."""
    body = request_body(data)
    added = None
    if question is not None or answer is not None:
        added = {
            "question": required(question, "--question", "the FAQ's question"),
            "answer": required(answer, "--answer", "the FAQ's answer"),
        }
    elif not body:
        raise ApiError(
            "artifact aeo create: nothing to add; pass --question and --answer, or --data"
        )
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    target = required(slug, "--slug", SLUG)
    if added is not None:
        body["faqs"] = [*_current(client, target, body), added]
    site, target, aeo = _send(client, "POST", target, body)
    return {"domain": site, "slug": target, "aeo": aeo}


@writes
def update_aeo(
    *,
    slug: str | None = None,
    id_: str | None = None,
    question: str | None = None,
    answer: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    data: Path | None = None,
    dry_run: bool = False,
) -> UpdateAeo | PlannedRequest:
    """Change one FAQ (``--id``), or set the list from ``--data``: ``PATCH .../aeo/``."""
    body = request_body(data)
    entry = None
    if id_ is not None or question is not None or answer is not None:
        entry = integer(required(id_, "--id", FAQ_ID), "--id")
        if question is None and answer is None:
            raise ApiError(
                f"artifact aeo update: pass --question or --answer to change FAQ {entry}"
            )
    elif not body:
        raise ApiError(
            "artifact aeo update: nothing to update; pass --id with --question or"
            " --answer, or --data"
        )
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    target = required(slug, "--slug", SLUG)
    if entry is not None:
        change = {
            k: v
            for k, v in (("question", question), ("answer", answer))
            if v is not None
        }
        faqs = _current(client, target, body)
        if not any(isinstance(f, dict) and f.get("id") == entry for f in faqs):
            raise ApiError(
                f"artifact aeo update: {target} has no FAQ {entry};"
                f" artifact aeo get --slug {target} lists them"
            )
        body["faqs"] = [
            {**f, **change} if isinstance(f, dict) and f.get("id") == entry else f
            for f in faqs
        ]
    site, target, aeo = _send(client, "PATCH", target, body)
    return {"domain": site, "slug": target, "aeo": aeo}


@writes
def delete_aeo(
    *,
    slug: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    dry_run: bool = False,
) -> DeleteAeo | PlannedRequest:
    """Delete every FAQ on the artifact: ``DELETE .../aeo/`` (204)."""
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    target = required(slug, "--slug", SLUG)
    client.request("DELETE", client.site_path("artifacts", target, "aeo"))
    return {
        "domain": credentials.require_site(client.settings),
        "slug": target,
        "deleted": True,
    }


# CLI spelling -> the function it binds. A verb spelled like a keyword or a builtin
# (`import`, `list`) is a key here rather than a function name; the lexicon reads this
# literal to find each verb.
VERBS: dict[str, Callable[..., object]] = {
    "get": get_aeo,
    "create": create_aeo,
    "update": update_aeo,
    "delete": delete_aeo,
}
