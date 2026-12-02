"""The site api: the one place a request becomes a decision.

Every surface (this noun's cli, an MCP tool, a REST route) calls these functions and
nothing below them. Each verb is one function returning one result type from
``lib.results``, plain JSON. A request the api cannot run raises ``ApiError``.

Each verb reaches the eninesites REST API through ``lib.client`` (server routes in
``services/manager/urls/apiurls/sites.py``). ``site select`` is local: it records the site
later commands use when ``--domain`` is not given. ``delete``, ``check``, ``review``,
``propose`` and ``build`` have no REST endpoint and refuse.
"""

# A verb's signature is its lexicon params, one keyword per flag, so the count is the
# lexicon's to decide; pylint's argument cap does not apply to these functions.
# pylint: disable=too-many-arguments

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from eninesites.errors import ApiError
from eninesites.lib import dryrun
from eninesites.lib.client import config, credentials
from eninesites.lib.client.http import connect, filename_from
from eninesites.lib.client.records import (
    boolean,
    json_file,
    merged,
    not_over_rest,
    rows,
)
from eninesites.lib.dryrun import PlannedRequest, writes
from eninesites.lib.jsonvalue import JsonObject

from .lib.results import (
    BuildSite,
    CheckSite,
    ConfigureSite,
    CopySite,
    CreateSite,
    DeleteSite,
    DumpSite,
    GetSite,
    ListSite,
    LoadSite,
    ProposeSite,
    RandomizeSubdomainSite,
    RestoreSite,
    ReviewSite,
    SelectSite,
    SiteRow,
)

#: ``?dl=`` formats ``SiteDetailView.get`` serves; each is saved under its own extension.
DUMP_FORMATS = ("json", "zip")


@writes
def create_site(
    *,
    name: str | None = None,
    domain: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    theme: str | None = None,
    plan: Path | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    data: Path | None = None,
    dry_run: bool = False,
) -> CreateSite | PlannedRequest:
    """Create a site owned by the caller: ``POST /api/v1/site/``.

    ``--domain`` is the NEW site's domain; without it the server makes one up, on any plan,
    and returns it. ``--data`` carries any other body field (``config``, ``colors``,
    ``content``, ``template``); the named flags override it. ``template`` is a starter
    content file (e.g. ``agency``), not a theme, and with it the server reads only
    ``domain`` and ``name``.
    """
    body = merged(
        data,
        domain=domain,
        name=name,
        email=email,
        phone=phone,
        plan=str(plan) if plan else None,
    )
    if theme:
        site_config = body.setdefault("config", {})
        if not isinstance(site_config, dict):
            raise ApiError("--data: 'config' must be a JSON object")
        site_config["theme"] = {"name": theme, "path": f"{theme}/templates"}
    client = connect(api_key, base_url, project_name, dry_run=dry_run)
    payload = client.json("POST", "/api/v1/site/", body=body)
    return {"domain": str((payload or {}).get("domain", ""))}


def list_site(
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> ListSite:
    """Every site the caller is a member of: ``GET /api/v1/site/`` (a bare array)."""
    client = connect(api_key, base_url, project_name)
    found = rows(client.get("/api/v1/site/"), SiteRow)
    return {"count": len(found), "results": found}


def dump_site(
    *,
    domain: str | None = None,
    output: Path | None = None,
    format_: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> DumpSite:
    """Save the site's export to a file: ``GET /api/v1/site/<d>/?dl=<format>``.

    Formats: json (default; the site's data without its media, which ``site load`` takes
    back) and zip (the backup: the data and every media file, which ``site restore`` takes
    back). The file is named by ``--output`` (a file, or a directory to put it in), else by
    the server's ``Content-Disposition``; an existing file is replaced.
    """
    fmt = (format_ or "json").lower()
    if fmt not in DUMP_FORMATS:
        raise ApiError(f"--format {fmt!r}: expected one of {', '.join(DUMP_FORMATS)}")
    client = connect(api_key, base_url, project_name, domain)
    reply = client.request("GET", client.site_path(), query={"dl": fmt})
    site = credentials.require_site(client.settings)
    name = filename_from(reply) or f"{site}.{fmt}"
    target = Path(output).expanduser() if output else Path(name)
    if target.is_dir():
        target = target / name
    _write_atomically(target, reply.body)
    return {
        "domain": site,
        "format": fmt,
        "path": str(target),
        "bytes": len(reply.body),
    }


def _write_atomically(target: Path, content: bytes) -> None:
    """Write ``content`` to ``target`` via a temporary file: a failure leaves no half file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _source(path: Path | None, verb: str, kinds: str) -> Path:
    """The file a verb sends: ``--path``."""
    if path is None:
        raise ApiError(f"{verb}: --path is required ({kinds})")
    return Path(path).expanduser()


@writes
def load_site(
    *,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    path: Path | None = None,
    dry_run: bool = False,
) -> LoadSite | PlannedRequest:
    """Replace the site's content with a JSON export: ``POST /api/v1/site/<d>/``, JSON body.

    The server wipes the site's content and loads the file; there is no merge. The media
    library stays: every media name the file uses must already be in it, or the server
    refuses with ``missing_media`` and changes nothing. ``site dump --format json`` writes
    such a file. Creating a new site from a file is ``manage.py site --load``.
    """
    source = _source(path, "site load", "a .json from `site dump --format json`")
    if source.suffix.lower() == ".zip":
        raise ApiError(f"--path {source}: a .zip backup is `site restore`")
    body = json_file(source, "--path")
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    payload = client.json("POST", client.site_path(), body=body)
    site = (payload or {}).get("domain") or credentials.require_site(client.settings)
    return {"domain": str(site), "file": str(source)}


@writes
def restore_site(
    *,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    path: Path | None = None,
    dry_run: bool = False,
) -> RestoreSite | PlannedRequest:
    """Replace the site with a .zip backup: ``POST /api/v1/site/<d>/``, the file uploaded.

    The server wipes the site's content and media and restores the archive's; there is no
    merge. Restoring into a fresh site is ``manage.py site --load x.zip``.
    """
    source = _source(path, "site restore", "a .zip from `site dump --format zip`")
    if source.suffix.lower() != ".zip":
        raise ApiError(f"--path {source}: expected a .zip archive")
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    payload = client.json("POST", client.site_path(), files=[source])
    site = (payload or {}).get("domain") or credentials.require_site(client.settings)
    return {"domain": str(site), "file": str(source)}


@writes
def copy_site(
    *,
    domain: str | None = None,
    to: str | None = None,
    name: str | None = None,
    plan: Path | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    dry_run: bool = False,
) -> CopySite | PlannedRequest:
    """Copy a site losslessly into a new domain: ``POST /api/v1/site/<d>/copy/``."""
    if not to:
        raise ApiError("site copy: --to <new-domain> is required")
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    body = merged(None, to=to, name=name, plan=str(plan) if plan else None)
    payload = client.json("POST", client.site_path("copy"), body=body)
    return {
        "source": credentials.require_site(client.settings),
        "domain": str((payload or {}).get("domain", to)),
    }


@writes
def configure_site(
    *,
    domain: str | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    copyright_: str | None = None,
    theme: str | None = None,
    colors_primary: str | None = None,
    colors_secondary: str | None = None,
    colors_accent: str | None = None,
    colors_body: str | None = None,
    name: str | None = None,
    active: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    path: Path | None = None,
    dry_run: bool = False,
) -> ConfigureSite | PlannedRequest:
    """Update theme, config, colors, name and online state: ``POST .../configure/``.

    ``--path`` is a JSON file holding an object in the endpoint's own shape (``theme``,
    ``config``, ``colors``, ``design``, ``style``, ``site``); the flags are laid over it.
    ``--name`` renames the site (``site.name``) and ``--active false`` takes it offline
    (``site.is_active``) without deleting it; the server refuses the switch (403) to an
    editor and on the free plan.
    """
    body: dict[str, object] = {}
    if path is not None:
        source = _source(path, "site configure", "a JSON file")
        loaded = json_file(source, "--path")
        if not isinstance(loaded, dict):
            raise ApiError(f"--path {source}: must hold a JSON object")
        body = loaded
    if theme:
        body["theme"] = theme
    _section(body, "config", title=title, subtitle=subtitle, copyright=copyright_)
    _section(
        body,
        "colors",
        bg_primary=colors_primary,
        bg_secondary=colors_secondary,
        bg_accent=colors_accent,
        bg_body=colors_body,
    )
    _section(body, "site", name=name, is_active=boolean(active, "--active"))
    if not body:
        raise ApiError("site configure: no configuration fields provided")
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    payload = client.json("POST", client.site_path("configure"), body=body)
    updated = (payload or {}).get("updated") or []
    return {
        "domain": credentials.require_site(client.settings),
        "updated": [str(u) for u in updated],
    }


def _section(body: dict[str, object], key: str, **fields: str | bool | None) -> None:
    """Lay the given flags into one object of the request body, creating it if needed."""
    given = {k: v for k, v in fields.items() if v is not None}
    if not given:
        return
    section = body.setdefault(key, {})
    if not isinstance(section, dict):
        raise ApiError(f"--path: '{key}' must be a JSON object")
    section.update(given)


@writes
def delete_site(
    *, domain: str | None = None, dry_run: bool = False
) -> DeleteSite | PlannedRequest:
    """Refuse: the REST API has no site DELETE (``SiteDetailView`` serves GET and POST)."""
    del domain, dry_run
    raise not_over_rest("site delete", "it exists only as `manage.py site --delete`")


def check_site(*, domain: str | None = None) -> CheckSite:
    """Refuse: the site health check exists only as ``manage.py site --check``."""
    del domain
    raise not_over_rest("site check", "it exists only as `manage.py site --check`")


def review_site(*, domain: str | None = None) -> ReviewSite:
    """Refuse: the site overview exists only as ``manage.py site --review``."""
    del domain
    raise not_over_rest("site review", "it exists only as `manage.py site --review`")


@writes
def select_site(
    *,
    domain: str | None = None,
    project_name: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    dry_run: bool = False,
) -> SelectSite | PlannedRequest:
    """Record the site later commands act on when ``--domain`` is not given.

    Written as the profile's ``site``; ``ENINESITES_SITE`` and ``--domain`` still win. The site
    is checked first, as the server's own ``select_site`` chat tool does: ``GET
    /api/v1/site/<d>/configure/`` answers only for a site that exists (any of its domains) and
    that the key's user is a member of, so a typo or a site without access is refused and
    nothing is saved.
    """
    if not domain or not domain.strip():
        raise ApiError("site select: --domain is required")
    chosen = domain.strip().lower()
    client = connect(api_key, base_url, project_name, chosen, dry_run=dry_run)
    try:
        client.json("GET", client.site_path("configure"))
    except ApiError as exc:
        raise exc.reworded(f"site select: {chosen} was not saved: {exc}") from exc
    if dry_run:
        raise dryrun.Planned(
            "WRITE",
            str(client.settings.config_path),
            body={"profile": client.settings.project_name, "site": chosen},
        )
    path = config.update_profile(client.settings.project_name, site=chosen)
    return {
        "project_name": client.settings.project_name,
        "site": chosen,
        "config_path": str(path),
    }


@writes
def randomize_subdomain_site(
    *,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
    dry_run: bool = False,
) -> RandomizeSubdomainSite | PlannedRequest:
    """Give the site a new random subdomain: ``POST /api/v1/site/<d>/random-subdomain/``."""
    client = connect(api_key, base_url, project_name, domain, dry_run=dry_run)
    payload = client.json("POST", client.site_path("random-subdomain"))
    return {
        "domain": credentials.require_site(client.settings),
        "subdomain": str((payload or {}).get("subdomain", "")),
    }


def propose_site(
    *, description: str | None = None, name_hint: str | None = None
) -> ProposeSite:
    """Refuse: proposing a site is the chat tool ``propose_site_from_description``."""
    del description, name_hint
    raise not_over_rest(
        "site propose",
        "it exists only as the chat tool `propose_site_from_description`",
    )


@writes
def build_site(
    *, proposal: str | None = None, dry_run: bool = False
) -> BuildSite | PlannedRequest:
    """Refuse: building a site from a proposal is the chat tool ``build_site_from_spec``."""
    del proposal, dry_run
    raise not_over_rest(
        "site build", "it exists only as the chat tool `build_site_from_spec`"
    )


# The verbs the eninesites REST API has no endpoint for: each raises `ApiError` saying
# where the operation lives instead. Read mechanically by the tests, one home.
NOT_OVER_REST: frozenset[str] = frozenset(
    {"delete", "check", "review", "propose", "build"}
)


def get_site(
    *,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> GetSite:
    """The site's configuration: ``GET /api/v1/site/<d>/configure/``.

    Its name, whether it is online (``is_active``), subdomain, theme, headings and contact
    details, and the server's ``config``, ``colors``, ``design`` and ``style`` as sent.
    """
    client = connect(api_key, base_url, project_name, domain)
    payload = client.json("GET", client.site_path("configure"))
    data = payload if isinstance(payload, dict) else {}
    raw_site = data.get("site")
    site: dict[str, Any] = raw_site if isinstance(raw_site, dict) else {}
    config_ = _object(data.get("config"))
    headings = config_ or {}
    return {
        "domain": credentials.require_site(client.settings),
        "name": str(site.get("name") or ""),
        "is_active": site.get("is_active") is not False,
        "subdomain": _text(site.get("subdomain")),
        "theme": _text(data.get("theme")),
        "title": _text(headings.get("title")),
        "subtitle": _text(headings.get("subtitle")),
        "copyright": _text(headings.get("copyright")),
        "email": _text(site.get("email")),
        "phone": _text(site.get("phone")),
        "address": site.get("address"),
        "config": config_,
        "colors": _object(data.get("colors")),
        "design": _object(data.get("design")),
        "style": _object(data.get("style")),
    }


def _object(value: object) -> JsonObject | None:
    """A JSON object the server sent, or None for null or anything else."""
    return value if isinstance(value, dict) else None


def _text(value: object) -> str | None:
    """A text field the server sent, or None for null."""
    return None if value is None else str(value)


# CLI spelling -> the function it binds. A verb spelled like a keyword or a builtin
# (`import`, `list`) is a key here rather than a function name; the lexicon reads this
# literal to find each verb.
VERBS: dict[str, Callable[..., object]] = {
    "create": create_site,
    "list": list_site,
    "dump": dump_site,
    "load": load_site,
    "restore": restore_site,
    "copy": copy_site,
    "configure": configure_site,
    "delete": delete_site,
    "check": check_site,
    "review": review_site,
    "select": select_site,
    "randomize-subdomain": randomize_subdomain_site,
    "propose": propose_site,
    "build": build_site,
    "get": get_site,
}
