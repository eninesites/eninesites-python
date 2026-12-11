"""The url api: the one place a request becomes a decision.

Every surface (this noun's cli, an MCP tool, a REST route) calls these functions and
nothing below them. Each verb is one function returning one result type from
``lib.results``, plain JSON. A request the api cannot run raises ``ApiError``.

Server routes: ``/api/v1/site/<d>/urls/`` (GET paginated, POST;
a duplicate URL is 409 ``url_already_exists``) and ``.../urls/<name>/`` (GET, POST partial,
DELETE). ``--name`` is the entry's server-derived ``name``. Body fields (``label``, ``url``,
``params``) come from flags or ``--data``.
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

from .lib.results import CreateUrl, DeleteUrl, GetUrl, ListUrl, UpdateUrl, UrlRow

NAME = "the catalog entry's name, from `url list`"


def list_url(
    *,
    domain: str | None = None,
    url: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> ListUrl:
    """The site's external URL catalog: ``GET .../urls/`` (all pages).

    ``--url`` keeps only the entry that address already is, matched as the catalog dedupes
    (``?url=``), so an agent can find a saved URL before attaching it to an artifact.
    """
    client = connect(api_key, base_url, project_name, domain)
    query: dict[str, str | int] | None = {"url": url} if url else None
    found = rows(client.list_all(client.site_path("urls"), query), UrlRow)
    return {"count": len(found), "results": found}


@writes
def create_url(
    *,
    url: str | None = None,
    label: str | None = None,
    params: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    data: Path | None = None,
    dry_run: bool = False,
) -> CreateUrl | PlannedRequest:
    """Add an entry: ``POST .../urls/`` from ``--url``, ``--label`` and ``--params``."""
    body = merged(
        data,
        url=url,
        label=label,
        params=params,
    )
    if not body.get("url"):
        raise ApiError(
            "url create: --url is required, e.g. --url https://example.com/docs"
        )
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    result: CreateUrl = project(
        client.json("POST", client.site_path("urls"), body=body), CreateUrl
    )
    return result


def get_url(
    *,
    name: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> GetUrl:
    """One entry: ``GET .../urls/<name>/``."""
    client = connect(api_key, base_url, project_name, domain)
    result: GetUrl = project(
        client.get(client.site_path("urls", required(name, "--name", NAME))), GetUrl
    )
    return result


@writes
def update_url(
    *,
    name: str | None = None,
    url: str | None = None,
    label: str | None = None,
    params: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    data: Path | None = None,
    dry_run: bool = False,
) -> UpdateUrl | PlannedRequest:
    """Change the fields given: ``POST .../urls/<name>/`` (partial)."""
    body = merged(
        data,
        url=url,
        label=label,
        params=params,
    )
    if not body:
        raise ApiError(
            "url update: nothing to update; pass --url, --label, --params or --data"
        )
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    path = client.site_path("urls", required(name, "--name", NAME))
    result: UpdateUrl = project(client.json("POST", path, body=body), UpdateUrl)
    return result


@writes
def delete_url(
    *,
    name: str | None = None,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    dry_run: bool = False,
) -> DeleteUrl | PlannedRequest:
    """Delete an entry: ``DELETE .../urls/<name>/`` (204)."""
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    name = required(name, "--name", NAME)
    client.request("DELETE", client.site_path("urls", name))
    return {
        "domain": credentials.require_site(client.settings),
        "name": name,
        "deleted": True,
    }


# CLI spelling -> the function it binds. A verb spelled like a keyword or a builtin
# (`import`, `list`) is a key here rather than a function name; the lexicon reads this
# literal to find each verb.
VERBS: dict[str, Callable[..., object]] = {
    "list": list_url,
    "create": create_url,
    "get": get_url,
    "update": update_url,
    "delete": delete_url,
}
