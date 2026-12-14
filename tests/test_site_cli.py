"""The site noun: each verb sends its documented request and returns its declared type.

What every node shares (bare invocation, argument errors) is tested once, over all nodes,
in ``test_cli.py``. This file holds what only site knows. The API is the fake ``server``
fixture in ``conftest.py``; nothing here reaches a real host.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import pytest
from conftest import FakeServer

from eninesites.errors import ApiError
from eninesites.lib import dryrun
from eninesites.site import __main__ as cli
from eninesites.site import api

# One real call per verb, for the test that checks each result against its type.
SAMPLES: dict[str, dict[str, Any]] = {
    "create": {
        "name": "Acme",
        "domain": "acme.example",
        "theme": "bauhaus",
        "plan": Path("free"),
    },
    "list": {},
    "dump": {"format_": "json"},
    "load": {"path": Path("site.json")},
    "restore": {"path": Path("site.zip")},
    "copy": {"to": "copy.example", "plan": Path("free")},
    "configure": {"title": "Acme", "colors_primary": "#112233"},
    "select": {"domain": "other.example"},
    "randomize-subdomain": {},
    "get": {},
}

# Verbs with no REST endpoint: they refuse instead of returning.
UNAVAILABLE: set[str] = set()

# The request each verb's sample sends (method, path), from the server's URL conf.
ROUTES: dict[str, tuple[str, str]] = {
    "create": ("POST", "/api/v1/site/"),
    "list": ("GET", "/api/v1/site/"),
    "dump": ("GET", "/api/v1/site/example.com/"),
    "load": ("POST", "/api/v1/site/example.com/"),
    "restore": ("POST", "/api/v1/site/example.com/"),
    "copy": ("POST", "/api/v1/site/example.com/copy/"),
    "configure": ("POST", "/api/v1/site/example.com/configure/"),
    "get": ("GET", "/api/v1/site/example.com/configure/"),
    "randomize-subdomain": ("POST", "/api/v1/site/example.com/random-subdomain/"),
}


@pytest.mark.parametrize("verb", sorted(api.VERBS))
def test_site_verbs_return_the_type_they_declare(
    verb: str, returns_declared: Callable[..., None]
) -> None:
    returns_declared(api.VERBS[verb], SAMPLES[verb], verb in UNAVAILABLE)


def test_site_output_publishes_one_schema_per_verb() -> None:
    phases = sorted(str(params["phase"]) for params, _ in cli.output())
    assert phases == sorted(api.VERBS)


@pytest.mark.parametrize("verb", sorted(ROUTES))
def test_site_verbs_send_the_documented_request(verb: str, server: FakeServer) -> None:
    api.VERBS[verb](**SAMPLES[verb])
    method, path = ROUTES[verb]
    sent = server.calls[0]
    assert (sent.method, sent.path) == (method, path)


# -- site specifics ---------------------------------------------------------------------


def test_create_sends_the_theme_as_config(server: FakeServer) -> None:
    server.add("POST", "/api/v1/site/", {"domain": "acme.example"}, status=201)
    assert api.create_site(**SAMPLES["create"]) == {"domain": "acme.example"}
    assert server.last.json() == {
        "domain": "acme.example",
        "name": "Acme",
        "plan": "free",
        "config": {"theme": {"name": "bauhaus", "path": "bauhaus/templates"}},
    }


def test_dump_saves_under_the_servers_file_name(server: FakeServer) -> None:
    server.add(
        "GET",
        "/api/v1/site/example.com/",
        raw=b'{"domain": "example.com"}',
        content_type="application/json",
        headers={"content-disposition": 'attachment; filename="example.com.json"'},
    )
    result = api.dump_site(format_="json")
    assert result == {
        "domain": "example.com",
        "format": "json",
        "path": "example.com.json",
        "bytes": 25,
    }
    assert Path("example.com.json").read_bytes() == b'{"domain": "example.com"}'
    assert server.last.query == {"dl": ["json"]}


# The server answers any other ``dl`` with a 400; yaml, csv and media were dropped (#165).
@pytest.mark.parametrize("fmt", ["xml", "yaml", "csv", "media"])
def test_dump_refuses_a_format_the_server_does_not_serve(fmt: str) -> None:

    with pytest.raises(ApiError, match="--format"):
        api.dump_site(format_=fmt)


def test_load_sends_the_json_as_the_body_and_points_a_zip_at_restore(
    server: FakeServer,
) -> None:

    api.load_site(path=Path("site.json"))
    assert server.last.json() == {"content": []}
    with pytest.raises(ApiError, match="site restore"):
        api.load_site(path=Path("site.zip"))


def test_restore_sends_the_archive_and_no_mode(server: FakeServer) -> None:
    result = dryrun.done(api.restore_site(path=Path("site.zip")))
    assert result == {"domain": "example.com", "file": "site.zip"}
    assert not server.last.query
    assert server.last.body is not None and b'filename="site.zip"' in server.last.body


def test_configure_nests_flags_over_the_file(server: FakeServer) -> None:
    server.add(
        "POST", "/api/v1/site/example.com/configure/", {"updated": ["theme", "config"]}
    )
    result = api.configure_site(
        path=Path("config.json"), title="Acme", colors_body="#ffffff"
    )
    assert server.last.json() == {
        "theme": "bauhaus",
        "config": {"title": "Acme"},
        "colors": {"bg_body": "#ffffff"},
    }
    assert result == {"domain": "example.com", "updated": ["theme", "config"]}


def test_configure_lays_the_address_over_the_files_address(
    server: FakeServer, tmp_path: Path
) -> None:
    source = tmp_path / "config.json"
    source.write_text(
        '{"site": {"address": {"streetAddress": "1 Main St", "addressLocality": "Pune"}}}'
    )
    api.configure_site(path=source, city="Mumbai", country="")
    assert server.last.json() == {
        "site": {
            "address": {
                "streetAddress": "1 Main St",
                "addressLocality": "Mumbai",
                "addressCountry": "",
            }
        }
    }


def test_configure_empty_lists_remove_the_buttons_and_links(server: FakeServer) -> None:
    api.configure_site(cta="", social_links="")
    assert server.last.json() == {"config": {"cta": [], "social_links": []}}


@pytest.mark.parametrize(
    ("given", "why"),
    [
        ({"cta": "Get a quote"}, "--cta 'Get a quote': expected label=action"),
        ({"cta": "=/contact"}, "--cta '=/contact': expected label=action"),
        ({"social_links": "3,x"}, "--social-links 'x': expected a whole number"),
        ({"logo": "big"}, "--logo 'big': expected a whole number"),
    ],
)
def test_configure_refuses_a_malformed_list_or_id(
    given: dict[str, Any], why: str, server: FakeServer
) -> None:
    with pytest.raises(ApiError, match=why):
        api.configure_site(**given)
    assert not server.calls


def test_configure_renames_the_site_and_takes_it_offline(server: FakeServer) -> None:
    server.add("POST", "/api/v1/site/example.com/configure/", {"updated": ["site"]})
    result = api.configure_site(name="Acme Studio", active="false")
    assert server.last.json() == {"site": {"name": "Acme Studio", "is_active": False}}
    assert result == {"domain": "example.com", "updated": ["site"]}
    api.configure_site(active="true")
    assert server.last.json() == {"site": {"is_active": True}}


def test_configure_refuses_an_active_that_is_not_true_or_false(
    server: FakeServer,
) -> None:
    with pytest.raises(ApiError, match="--active 'maybe': expected true or false"):
        api.configure_site(active="maybe")
    assert not server.calls


def test_get_shows_the_name_online_state_and_the_servers_sections(
    server: FakeServer,
) -> None:
    server.add(
        "GET",
        "/api/v1/site/example.com/configure/",
        {
            "site": {
                "name": "Acme Studio",
                "is_active": False,
                "subdomain": "acme",
                "subdomain_editable": False,
                "email": "hi@acme.example",
                "phone": None,
                "address": {"addressLocality": "Pune"},
            },
            "config": {"title": "Acme", "subtitle": None, "copyright": "2026"},
            "theme": "brut",
            "colors": None,
            "design": {"radius": "4px"},
            "style": None,
        },
    )
    result = api.get_site()
    assert result["name"] == "Acme Studio" and result["is_active"] is False
    assert (result["subdomain"], result["theme"]) == ("acme", "brut")
    assert result["subdomain_editable"] is False
    assert (result["title"], result["subtitle"], result["copyright"]) == (
        "Acme",
        None,
        "2026",
    )
    assert result["address"] == {"addressLocality": "Pune"}
    assert result["design"] == {"radius": "4px"} and result["colors"] is None


def test_get_prints_offline_as_online_no(
    server: FakeServer, run_cli: Callable[..., tuple[int, str, str]]
) -> None:
    server.add(
        "GET",
        "/api/v1/site/example.com/configure/",
        {"site": {"name": "Acme", "is_active": False}, "config": None, "theme": None},
    )
    code, out, err = run_cli(cli.main, ["get"])
    assert (code, err) == (0, "")
    assert "online" in out and "no" in out.split("online", 1)[1].splitlines()[0]


def test_select_checks_the_site_then_stores_it_for_later_commands(
    monkeypatch: pytest.MonkeyPatch, server: FakeServer
) -> None:
    monkeypatch.delenv("ENINESITES_SITE")
    api.select_site(domain=" Chosen.Example ")
    assert (server.last.method, server.last.path) == (
        "GET",
        "/api/v1/site/chosen.example/configure/",
    )
    api.randomize_subdomain_site()
    assert server.last.path == "/api/v1/site/chosen.example/random-subdomain/"


@pytest.mark.parametrize(
    ("status", "detail"),
    [(404, "Not found."), (403, "You don't have access to this site.")],
)
def test_select_refuses_a_site_the_server_rejects_and_saves_nothing(
    monkeypatch: pytest.MonkeyPatch, server: FakeServer, status: int, detail: str
) -> None:
    from eninesites.lib.client import config  # pylint: disable=import-outside-toplevel

    monkeypatch.delenv("ENINESITES_SITE")
    server.add(
        "GET",
        "/api/v1/site/typo.example/configure/",
        {"detail": detail},
        status=status,
    )
    before = config.load()
    with pytest.raises(ApiError, match="typo.example was not saved"):
        api.select_site(domain="typo.example")
    assert config.load() == before


def test_copy_needs_a_destination() -> None:

    with pytest.raises(ApiError, match="--to"):
        api.copy_site()


@pytest.mark.parametrize("verb", ["propose", "build"])
def test_the_chat_only_verbs_are_not_offered(
    verb: str, run_cli: Callable[..., tuple[int, str, str]]
) -> None:
    # Proposing and building a site are chat tools; the REST API has no endpoint for them.
    code, out, err = run_cli(cli.main, [verb])
    assert (code, out) == (2, "")
    assert f"unknown verb '{verb}'" in err


@pytest.mark.parametrize("verb", ["delete", "check", "review"])
def test_the_servers_admin_verbs_are_not_offered(
    verb: str, run_cli: Callable[..., tuple[int, str, str]]
) -> None:
    # Deleting, checking and reviewing a site are the server operator's, not a client's.
    code, out, err = run_cli(cli.main, [verb])
    assert (code, out) == (2, "")
    assert f"unknown verb '{verb}'" in err


def test_the_cli_sends_the_path_and_has_no_file_switch(
    server: FakeServer, run_cli: Callable[..., tuple[int, str, str]]
) -> None:
    code, _, err = run_cli(cli.main, ["load", "--path", "site.json", "--json"])
    assert (code, err) == (0, "")
    assert server.last.json() == {"content": []}
    code, out, err = run_cli(cli.main, ["load", "--file"])
    assert (code, out) == (2, "")
    assert "unrecognized arguments: --file" in err


# Flags no REST endpoint takes: the server-only flags, and restore's merge/clobber
# modes, which the server dropped (a restore always replaces).
NOT_OVER_REST_FLAGS: list[tuple[str, str]] = [
    ("create", "--user"),
    ("create", "--sample"),
    ("load", "--name"),
    ("load", "--user"),
    ("load", "--email"),
    ("restore", "--name"),
    ("restore", "--user"),
    ("restore", "--plan"),
    ("restore", "--mode"),
    ("copy", "--user"),
]


@pytest.mark.parametrize("verb,flag", NOT_OVER_REST_FLAGS)
def test_a_flag_no_endpoint_takes_is_not_offered(
    verb: str, flag: str, run_cli: Callable[..., tuple[int, str, str]]
) -> None:
    code, out, err = run_cli(cli.main, [verb, flag, "x"])
    assert (code, out) == (2, "")
    assert f"unrecognized arguments: {flag} x" in err
