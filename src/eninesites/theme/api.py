"""The theme api: the one place a request becomes a decision.

Every surface (this noun's cli, an MCP tool, a REST route) calls these functions and
nothing below them. Each verb is one function returning one result type from
``lib.results``, plain JSON. A request the api cannot run raises ``ApiError``.

``theme list`` is ``GET /api/v1/site/<d>/themes/`` (a bare array).
"""

from __future__ import annotations

from collections.abc import Callable

from eninesites.lib.client import credentials
from eninesites.lib.client.http import connect
from eninesites.lib.client.records import rows

from .lib.results import ListTheme, ThemeRow


def list_theme(
    *,
    domain: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    project_name: str | None = None,
) -> ListTheme:
    """The themes the site may select: ``GET /api/v1/site/<d>/themes/``."""
    client = connect(api_key, base_url, project_name, domain)
    found = rows(client.get(client.site_path("themes")), ThemeRow)
    return {
        "domain": credentials.require_site(client.settings),
        "count": len(found),
        "results": found,
    }


# CLI spelling -> the function it binds. A verb spelled like a keyword or a builtin
# (`import`, `list`) is a key here rather than a function name; the lexicon reads this
# literal to find each verb.
VERBS: dict[str, Callable[..., object]] = {
    "list": list_theme,
}
