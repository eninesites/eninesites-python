"""The artifact aeo noun: each verb sends its documented request and returns its declared type.

What every node shares (bare invocation, argument errors) is tested once, over all nodes,
in ``test_cli.py``. This file holds what only artifact aeo knows. The API is the fake ``server``
fixture in ``conftest.py``; nothing here reaches a real host.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import pytest
from conftest import FakeServer

from eninesites.artifact.aeo import __main__ as cli
from eninesites.artifact.aeo import api
from eninesites.artifact.aeo.lib.results import AeoRow
from eninesites.errors import ApiError

# One real call per verb, for the test that checks each result against its type.
SAMPLES: dict[str, dict[str, Any]] = {
    "get": {"slug": "services"},
    "create": {"slug": "services", "data": Path("aeo.json")},
    "update": {"slug": "services", "data": Path("aeo.json")},
    "delete": {"slug": "services"},
}

# Verbs with no REST endpoint: they refuse instead of returning.
UNAVAILABLE: set[str] = set()

# The request each verb's sample sends (method, path), from the server's URL conf.
ROUTES: dict[str, tuple[str, str]] = {
    "get": ("GET", "/api/v1/site/example.com/artifacts/services/aeo/"),
    "create": ("POST", "/api/v1/site/example.com/artifacts/services/aeo/"),
    "update": ("PATCH", "/api/v1/site/example.com/artifacts/services/aeo/"),
    "delete": ("DELETE", "/api/v1/site/example.com/artifacts/services/aeo/"),
}


@pytest.mark.parametrize("verb", sorted(api.VERBS))
def test_artifact_aeo_verbs_return_the_type_they_declare(
    verb: str, returns_declared: Callable[..., None]
) -> None:
    returns_declared(api.VERBS[verb], SAMPLES[verb], verb in UNAVAILABLE)


def test_artifact_aeo_output_publishes_one_schema_per_verb() -> None:
    phases = sorted(str(params["phase"]) for params, _ in cli.output())
    assert phases == sorted(api.VERBS)


@pytest.mark.parametrize("verb", sorted(ROUTES))
def test_artifact_aeo_verbs_send_the_documented_request(
    verb: str, server: FakeServer
) -> None:
    api.VERBS[verb](**SAMPLES[verb])
    method, path = ROUTES[verb]
    sent = server.calls[0]
    assert (sent.method, sent.path) == (method, path)


AEO = "/api/v1/site/example.com/artifacts/services/aeo/"
FAQS = {
    "faqs": [
        {"id": 1, "question": "Open Sundays?", "answer": "No."},
        {"id": 2, "question": "Parking?", "answer": "Yes."},
    ]
}


def test_create_adds_one_faq_and_keeps_the_others(server: FakeServer) -> None:
    server.add("GET", AEO, FAQS)
    api.create_aeo(slug="services", question=" Wifi? ", answer="Free.")
    assert server.last.method == "POST"
    assert server.last.json() == {
        "faqs": [*FAQS["faqs"], {"question": "Wifi?", "answer": "Free."}]
    }


def test_update_changes_one_faq_by_id(server: FakeServer) -> None:
    server.add("GET", AEO, FAQS)
    api.update_aeo(slug="services", id_="2", answer="Only on weekdays.")
    assert server.last.method == "PATCH"
    assert server.last.json() == {
        "faqs": [
            FAQS["faqs"][0],
            {"id": 2, "question": "Parking?", "answer": "Only on weekdays."},
        ]
    }


@pytest.mark.parametrize(
    ("verb", "given", "why"),
    [
        ("create", {"question": "Wifi?"}, "--answer is required"),
        ("create", {}, "nothing to add; pass --question and --answer, or --data"),
        ("update", {"answer": "No."}, "--id is required"),
        ("update", {"id_": "2"}, "pass --question or --answer to change FAQ 2"),
        ("update", {}, "nothing to update; pass --id with --question or --answer"),
    ],
)
def test_faq_flags_refuse_an_incomplete_request(
    verb: str, given: dict[str, str], why: str, server: FakeServer
) -> None:
    with pytest.raises(ApiError, match=why):
        api.VERBS[verb](slug="services", **given)
    assert not server.calls


def test_update_names_an_faq_the_artifact_does_not_have(server: FakeServer) -> None:
    server.add("GET", AEO, FAQS)
    with pytest.raises(ApiError, match="services has no FAQ 9"):
        api.update_aeo(slug="services", id_="9", question="Gone?")
    assert [c.method for c in server.calls] == ["GET"]


def test_get_returns_the_faqs_and_nothing_else(server: FakeServer) -> None:
    server.add("GET", AEO, FAQS)
    assert api.get_aeo(slug="services")["aeo"] == FAQS
    assert set(AeoRow.__annotations__) == {"faqs"}
