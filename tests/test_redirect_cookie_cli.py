"""The redirect.cookie noun: each verb sends its documented request and returns its type.

What every node shares (bare invocation, argument errors) is tested once, over all nodes,
in ``test_cli.py``. This file holds what only redirect.cookie knows. The API is the fake
``server`` fixture in ``conftest.py``; nothing here reaches a real host.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import pytest
from conftest import FakeServer

from eninesites.redirect.cookie import __main__ as cli
from eninesites.redirect.cookie import api

Run = Callable[..., tuple[int, str, str]]

PATH = "/api/v1/site/example.com/cookie-redirect/"

# One real call per verb, for the test that checks each result against its type.
SAMPLES: dict[str, dict[str, Any]] = {
    "get": {},
    "replace": {"data": Path("cookie.json")},
    "delete": {},
}

# Verbs with no REST endpoint: they refuse instead of returning.
UNAVAILABLE: set[str] = set()

# The request each verb's sample sends (method, path), from the server's URL conf.
ROUTES: dict[str, tuple[str, str]] = {
    "get": ("GET", PATH),
    "replace": ("PUT", PATH),
    "delete": ("DELETE", PATH),
}


@pytest.mark.parametrize("verb", sorted(api.VERBS))
def test_redirect_cookie_verbs_return_the_type_they_declare(
    verb: str, returns_declared: Callable[..., None]
) -> None:
    returns_declared(api.VERBS[verb], SAMPLES[verb], verb in UNAVAILABLE)


def test_redirect_cookie_output_publishes_one_schema_per_verb() -> None:
    phases = sorted(str(params["phase"]) for params, _ in cli.output())
    assert phases == sorted(api.VERBS)


@pytest.mark.parametrize("verb", sorted(ROUTES))
def test_redirect_cookie_verbs_send_the_documented_request(
    verb: str, server: FakeServer
) -> None:
    api.VERBS[verb](**SAMPLES[verb])
    method, path = ROUTES[verb]
    sent = server.calls[0]
    assert (sent.method, sent.path) == (method, path)


def test_replace_sends_the_data_file_as_the_body(server: FakeServer) -> None:
    api.replace_cookie(data=Path("cookie.json"))
    assert server.last.json() == {
        "cookie_name": "lang",
        "cookie_value": "hi",
        "target": "https://hi.example.com",
    }


def test_get_prints_the_redirect(server: FakeServer, run_cli: Run) -> None:
    server.add(
        "GET",
        PATH,
        {
            "id": 1,
            "cookie_name": "lang",
            "cookie_value": "hi",
            "target": "https://hi.example.com",
        },
    )
    code, out, _ = run_cli(cli.main, ["get"])
    assert code == 0
    assert "lang" in out and "https://hi.example.com" in out


def test_get_with_no_redirect_is_the_servers_404(
    server: FakeServer, run_cli: Run
) -> None:
    """No rule and no site answer the same 404, so get reports it rather than guessing."""
    server.add(
        "GET",
        PATH,
        {
            "code": "not_found",
            "detail": "No CookieRedirectRule matches.",
            "status": 404,
        },
        status=404,
        content_type="application/problem+json",
    )
    code, out, err = run_cli(cli.main, ["get"])
    assert (code, out) == (2, "")
    assert "HTTP 404 not_found" in err


def test_delete_reports_the_site(run_cli: Run) -> None:
    code, out, _ = run_cli(cli.main, ["delete"])
    assert code == 0
    assert out == "Removed the homepage cookie redirect from example.com\n"
