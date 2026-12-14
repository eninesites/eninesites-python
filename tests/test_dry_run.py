"""``--dry-run`` on every write verb: the write checked by the server, or shown unsent.

Generic over ``surface.jsonl``: every row of ``"kind": "write"`` is run against the fake
server for real (at most one request that is not a GET, which is what makes the one request
a dry run records the whole of what the verb would change), with ``--dry-run`` against a
server whose spec offers no dry run (nothing but GETs goes out, and the result is the
planned request), and with ``--dry-run`` against one whose spec offers it (the one write
goes out with ``?dry_run=true`` and the result carries the server's answer).
"""

from __future__ import annotations

import importlib
import json
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from conftest import FakeServer
from test_cli import _needed, _verbs

import eninesites.__main__ as root
import eninesites.site.__main__ as site
import eninesites.tag.__main__ as tag
from eninesites.lib import dryrun
from eninesites.lib.client import config
from eninesites.schema import conforms

Run = Callable[..., tuple[int, str, str]]

ROWS = [
    json.loads(line)
    for line in (Path(__file__).resolve().parents[1] / "surface.jsonl")
    .read_text()
    .splitlines()
    if line.strip()
]
WRITES = [row for row in ROWS if row["kind"] == "write"]

#: What a write verb needs beyond its required flags to reach its request, from the
#: sample files every test finds in its working directory (``conftest.SAMPLE_FILES``).
INPUT: dict[str, list[str]] = {
    "root.login": ["--api-key", "k" * 40],
    "site.load": ["--path", "site.json"],
    "site.restore": ["--path", "site.zip"],
    "site.configure": ["--theme", "bauhaus"],
    "site.select": ["--domain", "example.com"],
    "theme.custom.import": ["--name", "mine", "--path", "theme.json"],
    "artifact.create": ["--name", "about"],
    "artifact.update": ["--title", "About"],
    "artifact.design.update": ["--data", "design.json"],
    "artifact.aeo.create": ["--data", "aeo.json"],
    "artifact.aeo.update": ["--data", "aeo.json"],
    "artifact.map.create": ["--data", "map.json"],
    "artifact.map.update": ["--data", "order.json"],
    "artifact.url.update": ["--data", "order.json"],
    "artifact.image.attach": ["--media", "1"],
    "artifact.image.update": ["--order", "2"],
    "tag.create": ["--name", "docs"],
    "tag.update": ["--name", "manuals"],
    "url.create": ["--data", "url.json"],
    "url.update": ["--data", "label.json"],
    "urlmap.create": ["--data", "urlmap.json"],
    "urlmap.update": ["--data", "canonical.json"],
    "media.upload": ["--files", "logo.png"],
    "media.update": ["--data", "filename.json"],
    "seo.create": ["--data", "seopage.json"],
    "seo.update": ["--data", "seotitle.json"],
    "redirect.create": ["--data", "redirect.json"],
    "redirect.update": ["--data", "target.json"],
    "redirect.cookie.replace": ["--data", "cookie.json"],
}
#: Write verbs that, against the fake server's empty answers, have nothing to change: the
#: verb returns its ordinary result, dry run or not. Each is tested on its own below.
NOTHING_TO_CHANGE = {
    "artifact.role.unassign": "the role is not assigned, so nothing is sent",
    "root.logout": "no key is stored, so nothing is removed",
}


def command(row: dict[str, Any]) -> tuple[ModuleType, list[str]]:
    """The row's node and an argv that reaches its request."""
    module, verb = str(row["cli"]).removeprefix("python -m ").rsplit(" ", 1)
    node = importlib.import_module(f"{module}.__main__")
    needed = _needed(_verbs(node)[verb])
    given = INPUT.get(row["id"], [])
    for flag in given[
        ::2
    ]:  # a flag INPUT names replaces the made-up value _needed gave it
        if flag in needed:
            del needed[needed.index(flag) : needed.index(flag) + 2]
    return node, [verb, *needed, *given]


def not_available(node: ModuleType, verb: str) -> bool:
    """Whether the noun's api declares the verb has no REST endpoint."""
    return verb in getattr(node.api, "NOT_OVER_REST", ())


def test_the_marked_verbs_are_the_write_rows() -> None:
    """``dryrun.writes`` and ``surface.jsonl`` name the same 56 verbs: one cannot drift."""
    marked = set()
    for row in ROWS:
        node, argv = command(row)
        if dryrun.is_write(node.api.VERBS[argv[0]]):
            marked.add(row["id"])
    assert marked == {row["id"] for row in WRITES}
    assert len(marked) == 56


@pytest.mark.parametrize("row", WRITES, ids=[row["id"] for row in WRITES])
def test_a_dry_run_sends_no_write(
    row: dict[str, Any], server: FakeServer, run_cli: Run
) -> None:
    node, argv = command(row)
    code, out, err = run_cli(node.main, [*argv, "--dry-run", "--json"])
    assert [c.method for c in server.calls if c.method != "GET"] == []
    if not_available(node, argv[0]):
        assert (code, json.loads(err)["code"]) == (2, "not_available")
        return
    assert (code, err) == (0, ""), err
    result = json.loads(out)
    if row["id"] in NOTHING_TO_CHANGE:
        assert not dryrun.is_planned(result)
        return
    assert conforms(result, dryrun.PlannedRequest) == [], result
    assert result["method"] in ("POST", "PUT", "PATCH", "DELETE", "WRITE", "REMOVE")


@pytest.mark.parametrize("row", WRITES, ids=[row["id"] for row in WRITES])
def test_a_write_verb_sends_at_most_one_write(
    row: dict[str, Any], server: FakeServer, run_cli: Run
) -> None:
    """The premise of ``--dry-run``: one recorded request is all a verb would change."""
    node, argv = command(row)
    run_cli(node.main, [*argv, "--json"])
    assert len([c for c in server.calls if c.method != "GET"]) <= 1


def test_a_dry_run_prints_the_request_as_text(run_cli: Run) -> None:
    node, argv = command(next(r for r in WRITES if r["id"] == "artifact.create"))
    code, out, _ = run_cli(node.main, [*argv, "--dry-run"])
    assert code == 0
    assert out.startswith("would send: POST /api/v1/site/example.com/artifacts/\n")
    assert out.rstrip().endswith("Dry run: nothing was sent or written.")


def test_select_under_dry_run_saves_nothing(run_cli: Run) -> None:
    code, out, _ = run_cli(
        site.main, ["select", "--domain", "example.com", "--dry-run", "--json"]
    )
    assert code == 0
    assert json.loads(out)["method"] == "WRITE"
    assert not config.config_path().exists()


def test_login_under_dry_run_stores_no_key(server: FakeServer, run_cli: Run) -> None:
    code, out, _ = run_cli(
        root.main, ["login", "--api-key", "k" * 40, "--dry-run", "--json"]
    )
    planned = json.loads(out)
    assert code == 0
    assert [c.method for c in server.calls] == ["GET"]
    assert planned["method"] == "WRITE"
    assert "k" * 40 not in out  # the key is shown redacted, never whole
    assert not config.config_path().exists()


def test_logout_under_dry_run_removes_nothing(run_cli: Run) -> None:
    config.update_profile("default", api_key="k" * 40)
    before = config.config_path().read_text()
    code, out, _ = run_cli(root.main, ["logout", "--dry-run", "--json"])
    assert code == 0
    assert json.loads(out)["method"] == "REMOVE"
    assert config.config_path().read_text() == before


def test_unassign_under_dry_run_plans_the_put(server: FakeServer, run_cli: Run) -> None:
    node = importlib.import_module("eninesites.artifact.role.__main__")
    argv = ["unassign", *_needed(_verbs(node)["unassign"])]
    code_index = argv.index("--role") + 1 if "--role" in argv else None
    run_cli(node.main, [*argv, "--json"])  # learn the path the verb reads
    path = server.calls[0].path
    server.calls.clear()
    role = argv[code_index] if code_index else "x"
    server.add("GET", path, {"roles": [role]})
    code, out, err = run_cli(node.main, [*argv, "--dry-run", "--json"])
    assert (code, err) == (0, ""), err
    assert json.loads(out)["method"] == "PUT"
    assert [(c.method, c.path) for c in server.calls] == [
        ("GET", path),
        ("GET", "/api/v1/openapi.json"),
    ]


def test_done_passes_a_result_and_refuses_a_plan() -> None:
    planned = dryrun.Planned("DELETE", "/api/v1/x/").record()
    with pytest.raises(TypeError, match="planned request"):
        dryrun.done(planned)
    assert dryrun.done({"domain": "example.com"}) == {"domain": "example.com"}


#: Verbs whose dry run is decided before any request: a local file change, or a login.
LOCAL = {"root.login", "root.logout", "site.select"}
CHECKABLE = [r for r in WRITES if r["id"] not in LOCAL | set(NOTHING_TO_CHANGE)]
TAGS = "/api/v1/site/example.com/tags/"
#: The server's spec, where it publishes it and how it names its dry-run parameter.
SPEC_PATH = "/api/v1/openapi.json"
DRY_RUN = "#/components/parameters/dry_run"


def offering(method: str, path: str) -> dict[str, Any]:
    """A server spec that offers a dry run for exactly ``method path``."""
    params = [{"$ref": DRY_RUN}]
    return {"paths": {path: {method.lower(): {"parameters": params}}}}


def refused(code: str, detail: str) -> dict[str, Any]:
    """A problem-details body as the server writes it."""
    return {
        "type": "about:blank",
        "title": "x",
        "status": 400,
        "code": code,
        "detail": detail,
    }


@pytest.mark.parametrize("row", CHECKABLE, ids=[row["id"] for row in CHECKABLE])
def test_a_dry_run_the_server_offers_is_sent_for_it_to_check(
    row: dict[str, Any], server: FakeServer, run_cli: Run
) -> None:
    node, argv = command(row)
    run_cli(node.main, [*argv, "--json"])
    write = next(c for c in server.calls if c.method != "GET")
    upload = write.headers.get("content-type", "").startswith("multipart/")
    server.calls.clear()
    server.add("GET", SPEC_PATH, offering(write.method, write.path))
    server.add(write.method, write.path, {"answered": True})
    code, out, err = run_cli(node.main, [*argv, "--dry-run", "--json"])
    assert (code, err) == (0, ""), err
    result = json.loads(out)
    sent = [(c.method, c.path, c.query.get("dry_run")) for c in server.calls]
    sent = [c for c in sent if c[0] != "GET"]
    if upload:
        assert sent == []
        assert (result["checked"], result["reason"]) == (False, dryrun.UPLOAD)
        return
    assert sent == [(write.method, write.path, ["true"])]
    assert (result["checked"], result["answer"]) == (True, {"answered": True})
    assert "dry_run" not in (result["query"] or {})


def test_a_write_the_server_refuses_fails_under_dry_run(
    server: FakeServer, run_cli: Run
) -> None:
    server.add("GET", SPEC_PATH, offering("POST", TAGS))
    server.add(
        "POST",
        TAGS,
        refused("validation_error", "A tag with this name exists."),
        status=400,
        content_type="application/problem+json",
    )
    code, out, err = run_cli(
        tag.main, ["create", "--name", "docs", "--dry-run", "--json"]
    )
    assert (code, out) == (2, "")
    assert json.loads(err)["code"] == "validation_error"


def test_a_write_the_server_cannot_dry_run_is_shown_unchecked(
    server: FakeServer, run_cli: Run
) -> None:
    server.add("GET", SPEC_PATH, offering("POST", TAGS))
    server.add(
        "POST",
        TAGS,
        refused("dry_run_unsupported", "This write changes files on disk."),
        status=400,
        content_type="application/problem+json",
    )
    code, out, _ = run_cli(
        tag.main, ["create", "--name", "docs", "--dry-run", "--json"]
    )
    result = json.loads(out)
    assert code == 0
    assert (result["checked"], result["reason"]) == (False, dryrun.UNSUPPORTED)


def test_without_the_servers_spec_no_write_is_sent(
    server: FakeServer, run_cli: Run
) -> None:
    server.add("GET", SPEC_PATH, None, status=404)
    code, out, _ = run_cli(
        tag.main, ["create", "--name", "docs", "--dry-run", "--json"]
    )
    result = json.loads(out)
    assert code == 0
    assert [c.method for c in server.calls] == ["GET"]
    assert (result["checked"], result["reason"]) == (False, dryrun.NOT_OFFERED)


def test_a_checked_dry_run_prints_the_servers_answer(
    server: FakeServer, run_cli: Run
) -> None:
    server.add("GET", SPEC_PATH, offering("POST", TAGS))
    server.add("POST", TAGS, {"slug": "docs"})
    code, out, _ = run_cli(tag.main, ["create", "--name", "docs", "--dry-run"])
    assert code == 0
    assert out.startswith(f"checked: POST {TAGS}\n")
    assert '"slug": "docs"' in out
    assert out.rstrip().endswith("rolled it back; nothing was saved.")


SPEC = {
    "paths": {
        "/api/v1/site/{site}/tags/": {
            "get": {},
            "post": {"parameters": [{"$ref": DRY_RUN}]},
        },
        "/api/v1/site/{site}/tags/{tag_slug}/": {
            "parameters": [{"name": "dry_run", "in": "query"}],
            "delete": {},
        },
        "/api/v1/site/{site}/{rest}/": {"post": {"parameters": [{"$ref": DRY_RUN}]}},
        "/api/v1/site/{site}/media/": {"post": {}},
    }
}


@pytest.mark.parametrize(
    ("method", "path", "expected"),
    [
        ("POST", "/api/v1/site/a.example/tags/", True),
        ("DELETE", "/api/v1/site/a.example/tags/docs/", True),
        ("PATCH", "/api/v1/site/a.example/tags/docs/", False),
        ("POST", "/api/v1/site/a.example/media/", False),
        ("POST", "/api/v1/site/a.example/tags/x/y/", False),
    ],
)
def test_offered_reads_the_operation_the_path_matches_most_closely(
    method: str, path: str, expected: bool
) -> None:
    assert dryrun.offered(SPEC, method, path) is expected


@pytest.mark.parametrize("spec", [None, {}, {"paths": []}, "not a spec"])
def test_offered_is_false_without_a_readable_spec(spec: object) -> None:
    assert dryrun.offered(spec, "POST", "/api/v1/site/a.example/tags/") is False
