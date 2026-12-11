"""The aeo noun: each verb sends its documented request and returns its declared type.

What every node shares (bare invocation, argument errors) is tested once, over all nodes,
in ``test_cli.py``. This file holds what only aeo knows. The API is the fake ``server``
fixture in ``conftest.py``; nothing here reaches a real host.
"""

from __future__ import annotations

from typing import Any, Callable

import pytest
from conftest import FakeServer

from eninesites.aeo import __main__ as cli
from eninesites.aeo import api
from eninesites.aeo.lib.renderer import plaintext

# One real call per verb, for the test that checks each result against its type.
SAMPLES: dict[str, dict[str, Any]] = {
    "inspect": {},
}

# Verbs with no REST endpoint: they refuse instead of returning.
UNAVAILABLE: set[str] = set()

# The request each verb's sample sends (method, path), from the server's URL conf.
ROUTES: dict[str, tuple[str, str]] = {
    "inspect": ("GET", "/api/v1/site/example.com/aeo/"),
}


@pytest.mark.parametrize("verb", sorted(api.VERBS))
def test_aeo_verbs_return_the_type_they_declare(
    verb: str, returns_declared: Callable[..., None]
) -> None:
    returns_declared(api.VERBS[verb], SAMPLES[verb], verb in UNAVAILABLE)


def test_aeo_output_publishes_one_schema_per_verb() -> None:
    phases = sorted(str(params["phase"]) for params, _ in cli.output())
    assert phases == sorted(api.VERBS)


@pytest.mark.parametrize("verb", sorted(ROUTES))
def test_aeo_verbs_send_the_documented_request(verb: str, server: FakeServer) -> None:
    api.VERBS[verb](**SAMPLES[verb])
    method, path = ROUTES[verb]
    sent = server.calls[0]
    assert (sent.method, sent.path) == (method, path)


def test_inspect_takes_no_url(run_cli: Callable[..., tuple[int, str, str]]) -> None:
    # One page by URL is the server's internal inspector, not part of the public API.
    code, out, err = run_cli(cli.main, ["inspect", "--url", "https://example.com/"])
    assert (code, out) == (2, "")
    assert "--url" in err


def test_inspect_text_shows_only_the_columns_the_server_sent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    plaintext.print_inspect(
        {"count": 1, "results": [{"url": "https://x.example/", "json_ld": [{}]}]}
    )
    header = capsys.readouterr().out.splitlines()[0].split()
    assert header == ["URL", "JSON_LD"]
    plaintext.print_inspect(
        {
            "count": 1,
            "results": [
                {
                    "url": "https://x.example/",
                    "view": "detail",
                    "page_artifacts": [{"id": 1, "name": "intro", "slug": "intro"}],
                    "json_ld": [{}],
                }
            ],
        }
    )
    header = capsys.readouterr().out.splitlines()[0].split()
    assert header == ["URL", "VIEW", "ARTIFACTS", "JSON_LD"]
