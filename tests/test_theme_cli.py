"""The theme noun: each verb sends its documented request and returns its declared type.

What every node shares (bare invocation, argument errors) is tested once, over all nodes,
in ``test_cli.py``. This file holds what only theme knows. The API is the fake ``server``
fixture in ``conftest.py``; nothing here reaches a real host.
"""

from __future__ import annotations

from typing import Any, Callable

import pytest
from conftest import FakeServer

from eninesites.theme import __main__ as cli
from eninesites.theme import api

# One real call per verb, for the test that checks each result against its type.
SAMPLES: dict[str, dict[str, Any]] = {
    "list": {},
}

# The request each verb's sample sends (method, path), from the server's URL conf.
ROUTES: dict[str, tuple[str, str]] = {
    "list": ("GET", "/api/v1/site/example.com/themes/"),
}


@pytest.mark.parametrize("verb", sorted(api.VERBS))
def test_theme_verbs_return_the_type_they_declare(
    verb: str, returns_declared: Callable[..., None]
) -> None:
    returns_declared(api.VERBS[verb], SAMPLES[verb], False)


def test_theme_output_publishes_one_schema_per_verb() -> None:
    phases = sorted(str(params["phase"]) for params, _ in cli.output())
    assert phases == sorted(api.VERBS)


@pytest.mark.parametrize("verb", sorted(ROUTES))
def test_theme_verbs_send_the_documented_request(verb: str, server: FakeServer) -> None:
    api.VERBS[verb](**SAMPLES[verb])
    method, path = ROUTES[verb]
    sent = server.calls[0]
    assert (sent.method, sent.path) == (method, path)


@pytest.mark.parametrize("verb", ["create", "delete", "check", "review"])
def test_the_servers_admin_verbs_are_not_offered(
    verb: str, run_cli: Callable[..., tuple[int, str, str]]
) -> None:
    # Creating, deleting, checking and reviewing themes are the server operator's.
    code, out, err = run_cli(cli.main, [verb])
    assert (code, out) == (2, "")
    assert f"unknown verb '{verb}'" in err
