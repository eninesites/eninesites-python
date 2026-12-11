"""The redirect.cookie api: the one place a request becomes a decision.

Every surface (this noun's cli, an MCP tool, a REST route) calls these functions and
nothing below them. Each verb is one function returning one result type from
``lib.results``, plain JSON. A request the api cannot run raises ``ApiError``.

Server route: ``/api/v1/site/<d>/cookie-redirect/``
(GET, PUT, DELETE). A site has at most one homepage cookie redirect: a GET or HEAD to ``/``
carrying ``cookie_name`` with exactly ``cookie_value`` answers 302 to ``target``. PUT sets
all three fields, creating the redirect or replacing it whole. A site with none answers GET
and DELETE with a 404, the same 404 as a site that does not exist, so ``get`` reports it as
the server's refusal rather than an empty record: telling the two apart would mean reading
the server's wording.
"""

# A verb's signature is its lexicon params, one keyword per flag, so the count is the
# lexicon's to decide; pylint's argument cap does not apply to these functions.
# pylint: disable=too-many-arguments

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from eninesites.lib.client import credentials
from eninesites.lib.client.http import connect
from eninesites.lib.client.records import merged, project
from eninesites.lib.dryrun import PlannedRequest, writes

from .lib.results import DeleteCookie, GetCookie, ReplaceCookie

ROUTE = "cookie-redirect"


def get_cookie(
    *,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> GetCookie:
    """The site's homepage cookie redirect: ``GET .../cookie-redirect/`` (404 when none)."""
    client = connect(api_key, base_url, project_name, domain)
    result: GetCookie = project(client.get(client.site_path(ROUTE)), GetCookie)
    return result


@writes
def replace_cookie(
    *,
    cookie_name: str | None = None,
    cookie_value: str | None = None,
    target: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    data: Path | None = None,
    dry_run: bool = False,
) -> ReplaceCookie | PlannedRequest:
    """Set the homepage cookie redirect, replacing any: ``PUT .../cookie-redirect/``.

    ``--cookie-name``, ``--cookie-value`` and ``--target`` (or the ``--data`` file) give all
    three fields, e.g. ``{"cookie_name": "lang",
    "cookie_value": "hi", "target": "https://hi.example.com"}``. The server's 400 names a
    missing or refused field.
    """
    body = merged(
        data,
        cookie_name=cookie_name,
        cookie_value=cookie_value,
        target=target,
    )
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    payload = client.json("PUT", client.site_path(ROUTE), body=body)
    result: ReplaceCookie = project(payload, ReplaceCookie)
    return result


@writes
def delete_cookie(
    *,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    dry_run: bool = False,
) -> DeleteCookie | PlannedRequest:
    """Remove the homepage cookie redirect: ``DELETE .../cookie-redirect/`` (204)."""
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    client.request("DELETE", client.site_path(ROUTE))
    return {"domain": credentials.require_site(client.settings), "deleted": True}


# CLI spelling -> the function it binds. A verb spelled like a keyword or a builtin
# (`import`, `list`) is a key here rather than a function name; the lexicon reads this
# literal to find each verb.
VERBS: dict[str, Callable[..., object]] = {
    "get": get_cookie,
    "replace": replace_cookie,
    "delete": delete_cookie,
}
