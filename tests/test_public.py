"""The repo is public: its code names the eninesites REST API, never the server's own source.

The API's routes, fields and status codes are the contract and are named freely. The
server's modules, its Django view and serializer classes and its admin commands are not
published, so no module here names them.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "eninesites"
#: What names the private server's source rather than its API: a server module, a Django
#: view or serializer class, an admin command.
SERVER_SOURCE = re.compile(
    r"manage\.py|\b[A-Z]\w+(?:View|Serializer|ViewSet)\b|services/manager|urls/apiurls"
    r"|\b(?:rest|resources|siteops|pagination)\.py"
)


@pytest.mark.parametrize(
    "source", sorted(SRC.rglob("*.py")), ids=lambda p: str(p.relative_to(SRC))
)
def test_no_module_names_the_servers_source(source: Path) -> None:
    found = [
        f"{source.name}:{n}: {line.strip()}"
        for n, line in enumerate(source.read_text().splitlines(), 1)
        if SERVER_SOURCE.search(line)
    ]
    assert not found, "the repo is public; name the API, not the server's code"


ROOT = SRC.parents[1]
#: Wording that offers the server operator's own commands (deleting a site, scaffolding
#: or linting a theme) to the people who use this CLI.
ADMIN_ONLY = re.compile(
    r"for an administrator|\(server only\)|server-only|superuser", re.I
)


@pytest.mark.parametrize(
    "doc",
    [
        *sorted(SRC.rglob("*.py")),
        ROOT / "README.md",
        *sorted((ROOT / "docs").rglob("*.md")),
    ],
    ids=lambda p: str(p.relative_to(ROOT)),
)
def test_no_file_offers_the_servers_admin_commands(doc: Path) -> None:
    found = [
        f"{doc.name}:{n}: {line.strip()}"
        for n, line in enumerate(doc.read_text().splitlines(), 1)
        if ADMIN_ONLY.search(line)
    ]
    assert (
        not found
    ), "the CLI is for site owners; it does not list the server's admin commands"
