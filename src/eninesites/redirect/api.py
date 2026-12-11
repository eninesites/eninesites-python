"""The redirect api: the one place a request becomes a decision.

Every surface (this noun's cli, an MCP tool, a REST route) calls these functions and
nothing below them. Each verb is one function returning one result type from
``lib.results``, plain JSON. A request the api cannot run raises ``ApiError``.

Server routes: ``/api/v1/site/<d>/redirects/`` (GET
paginated, POST) and ``.../redirects/<id>/`` (GET, PATCH, DELETE). A path redirect answers a
request to a path the site has no page for, or to anything under it, with a 302 to
``target`` plus the rest of the path. Body fields (``path`` from ``--site-path``,
``target``) come from flags or ``--data``, and the server holds every rule on them: a blank
``path`` covers every path the site has no page for, and ``target`` is an https address on
a subdomain of one of the site's domains.
A field the server refuses comes back as its 400, naming the field.
"""

# A verb's signature is its lexicon params, one keyword per flag, so the count is the
# lexicon's to decide; pylint's argument cap does not apply to these functions.
# pylint: disable=too-many-arguments

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from eninesites.errors import ApiError
from eninesites.lib.client import credentials
from eninesites.lib.client.http import connect
from eninesites.lib.client.records import merged, project, required, rows
from eninesites.lib.dryrun import PlannedRequest, writes

from .lib.results import (
    CreateRedirect,
    DeleteRedirect,
    GetRedirect,
    ListRedirect,
    RedirectRow,
    UpdateRedirect,
)

ID = "the redirect's id, from `redirect list`"


def list_redirect(
    *,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> ListRedirect:
    """The site's path redirects: ``GET .../redirects/`` (all pages)."""
    client = connect(api_key, base_url, project_name, domain)
    found = rows(client.list_all(client.site_path("redirects")), RedirectRow)
    return {"count": len(found), "results": found}


@writes
def create_redirect(
    *,
    site_path: str | None = None,
    target: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    data: Path | None = None,
    dry_run: bool = False,
) -> CreateRedirect | PlannedRequest:
    """Redirect a path: ``POST .../redirects/``.

    ``--site-path`` and ``--target`` (or the ``--data`` file) give ``path`` and ``target``, e.g.
    ``{"path": "academy", "target": "https://academy.example.com"}``. A blank ``path``
    covers every path the site has no page for.
    """
    body = merged(
        data,
        path=site_path,
        target=target,
    )
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    payload = client.json("POST", client.site_path("redirects"), body=body)
    result: CreateRedirect = project(payload, CreateRedirect)
    return result


def get_redirect(
    *,
    id_: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> GetRedirect:
    """One path redirect: ``GET .../redirects/<id>/``."""
    entry = required(id_, "--id", ID)
    client = connect(api_key, base_url, project_name, domain)
    result: GetRedirect = project(
        client.get(client.site_path("redirects", entry)), GetRedirect
    )
    return result


@writes
def update_redirect(
    *,
    id_: str | None = None,
    site_path: str | None = None,
    target: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    data: Path | None = None,
    dry_run: bool = False,
) -> UpdateRedirect | PlannedRequest:
    """Change the fields given (``path``, ``target``): ``PATCH .../redirects/<id>/``."""
    entry = required(id_, "--id", ID)
    body = merged(
        data,
        path=site_path,
        target=target,
    )
    if not body:
        raise ApiError(
            "redirect update: nothing to update; pass --site-path, --target or --data"
        )
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    payload = client.json("PATCH", client.site_path("redirects", entry), body=body)
    result: UpdateRedirect = project(payload, UpdateRedirect)
    return result


@writes
def delete_redirect(
    *,
    id_: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    dry_run: bool = False,
) -> DeleteRedirect | PlannedRequest:
    """Delete a path redirect: ``DELETE .../redirects/<id>/`` (204)."""
    entry = required(id_, "--id", ID)
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    client.request("DELETE", client.site_path("redirects", entry))
    return {
        "domain": credentials.require_site(client.settings),
        "id": entry,
        "deleted": True,
    }


# CLI spelling -> the function it binds. A verb spelled like a keyword or a builtin
# (`import`, `list`) is a key here rather than a function name; the lexicon reads this
# literal to find each verb.
VERBS: dict[str, Callable[..., object]] = {
    "list": list_redirect,
    "create": create_redirect,
    "get": get_redirect,
    "update": update_redirect,
    "delete": delete_redirect,
}
