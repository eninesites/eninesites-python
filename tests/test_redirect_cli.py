"""The redirect noun: each verb sends its documented request and returns its declared type.

What every node shares (bare invocation, argument errors) is tested once, over all nodes,
in ``test_cli.py``. This file holds what only redirect knows. The API is the fake ``server``
fixture in ``conftest.py``; nothing here reaches a real host.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import pytest
from conftest import FakeServer

from eninesites.errors import ApiError
from eninesites.redirect import __main__ as cli
from eninesites.redirect import api

Run = Callable[..., tuple[int, str, str]]

# One real call per verb, for the test that checks each result against its type.
SAMPLES: dict[str, dict[str, Any]] = {
    "list": {},
    "create": {"data": Path("redirect.json")},
    "get": {"id_": "4"},
    "update": {"id_": "4", "data": Path("target.json")},
    "delete": {"id_": "4"},
}

# Verbs with no REST endpoint: they refuse instead of returning.
UNAVAILABLE: set[str] = set()

# The request each verb's sample sends (method, path), from the server's URL conf.
ROUTES: dict[str, tuple[str, str]] = {
    "list": ("GET", "/api/v1/site/example.com/redirects/"),
    "create": ("POST", "/api/v1/site/example.com/redirects/"),
    "get": ("GET", "/api/v1/site/example.com/redirects/4/"),
    "update": ("PATCH", "/api/v1/site/example.com/redirects/4/"),
    "delete": ("DELETE", "/api/v1/site/example.com/redirects/4/"),
}

CREATE = "/api/v1/site/example.com/redirects/"


@pytest.mark.parametrize("verb", sorted(api.VERBS))
def test_redirect_verbs_return_the_type_they_declare(
    verb: str, returns_declared: Callable[..., None]
) -> None:
    returns_declared(api.VERBS[verb], SAMPLES[verb], verb in UNAVAILABLE)


def test_redirect_output_publishes_one_schema_per_verb() -> None:
    phases = sorted(str(params["phase"]) for params, _ in cli.output())
    assert phases == sorted(api.VERBS)


@pytest.mark.parametrize("verb", sorted(ROUTES))
def test_redirect_verbs_send_the_documented_request(
    verb: str, server: FakeServer
) -> None:
    api.VERBS[verb](**SAMPLES[verb])
    method, path = ROUTES[verb]
    sent = server.calls[0]
    assert (sent.method, sent.path) == (method, path)


def test_create_sends_the_data_file_as_the_body(server: FakeServer) -> None:
    api.create_redirect(data=Path("redirect.json"))
    assert server.last.json() == {
        "path": "academy",
        "target": "https://academy.example.com",
    }


def test_create_sends_a_blank_path_the_catch_all(
    server: FakeServer, tmp_path: Path
) -> None:
    """A blank path covers every path the site has no page for; the CLI does not refuse it."""
    (tmp_path / "all.json").write_text(
        '{"path": "", "target": "https://academy.example.com"}'
    )
    server.add(
        "POST", CREATE, {"id": 9, "path": "", "target": "https://academy.example.com"}
    )
    result = api.create_redirect(data=Path("all.json"))
    assert server.last.json()["path"] == ""
    assert result["path"] == ""


def test_the_servers_refusal_names_the_field(server: FakeServer, run_cli: Run) -> None:
    """The server, not the CLI, holds the body's rules; its 400 reaches stderr by field."""
    server.add(
        "POST",
        CREATE,
        {
            "code": "validation_error",
            "detail": "Request body failed validation.",
            "status": 400,
            "errors": {"target": ["This field is required."]},
        },
        status=400,
        content_type="application/problem+json",
    )
    code, out, err = run_cli(cli.main, ["create", "--data", "path.json"])
    assert (code, out) == (2, "")
    assert "target: This field is required." in err
    assert server.last.json() == {"path": "academy"}


def test_update_with_nothing_to_change_sends_nothing(server: FakeServer) -> None:
    with pytest.raises(ApiError, match="--data is required"):
        api.update_redirect(id_="4")
    assert not server.calls


def test_list_prints_one_row_per_redirect(server: FakeServer, run_cli: Run) -> None:
    server.add(
        "GET",
        CREATE,
        {
            "count": 1,
            "next": None,
            "results": [
                {"id": 4, "path": "academy", "target": "https://academy.example.com"}
            ],
        },
    )
    code, out, _ = run_cli(cli.main, ["list"])
    assert code == 0
    assert "academy" in out and "https://academy.example.com" in out
