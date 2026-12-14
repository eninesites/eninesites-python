"""Every writable field the API takes as a plain value has a named flag.

Each row runs one write verb with all of its field flags set and checks the request body:
the flag's value arrives under the API's field name, as the type the API declares, nested
where the API nests it. A field that is free-form JSON (``config.footer``, a whole-site
import, a whole FAQ list) stays in ``--data`` or ``--path``. The table is written from the
API's request schemas, not read from the CLI.
"""

from __future__ import annotations

import importlib
from typing import Any, Callable

import pytest
from conftest import FakeServer

from eninesites.urlmap import __main__ as urlmap

ARTIFACT_FLAGS = [
    "--display-name", "Services",
    "--display-plural", "All services",
    "--short-title", "Svc",
    "--tagline", "What we do",
    "--description", "Our services",
    "--icon", "bi-gear",
    "--media", "7",
    "--link", "8",
    "--order", "2",
    "--navbar", "true",
    "--footer", "false",
    "--featured", "true",
    "--hide-from-homepage", "true",
    "--own-page", "false",
    "--html", "<p>hi</p>",
]  # fmt: skip
ARTIFACT_BODY = {
    "display_name": "Services",
    "display_plural": "All services",
    "short_title": "Svc",
    "tagline": "What we do",
    "description": "Our services",
    "icon": "bi-gear",
    "media": 7,
    "link": 8,
    "order": 2,
    "navbar": True,
    "footer": False,
    "is_featured": True,
    "is_meta": True,
    "is_routable": False,
    "html_content": "<p>hi</p>",
}
SEO_FLAGS = [
    "--canonical", "/artifact/about/",
    "--page-name", "About",
    "--page-title", "About us",
    "--description", "Who we are",
    "--keywords", "about, team",
]  # fmt: skip
SEO_BODY = {
    "canonical": "/artifact/about/",
    "page_name": "About",
    "page_title": "About us",
    "description": "Who we are",
    "keywords": "about, team",
}
URL_FLAGS = ["--url", "https://example.org/docs", "--label", "Docs", "--params", "a=1"]
URL_BODY = {"url": "https://example.org/docs", "label": "Docs", "params": "a=1"}
URLMAP_FLAGS = [
    "--site-path", "legal/terms",
    "--slug", "terms",
    "--projection", "detail",
    "--redirect", "true",
]  # fmt: skip
URLMAP_BODY = {
    "path": "legal/terms",
    "artifact": "terms",
    "projection": "detail",
    "is_canonical": False,
}
REDIRECT_FLAGS = ["--site-path", "academy", "--target", "https://academy.example.com"]
REDIRECT_BODY = {"path": "academy", "target": "https://academy.example.com"}
MAP_FLAGS = ["--artifact-id", "42", "--order", "1"]
MAP_BODY = {"artifact_b": 42, "order": 1}
CONFIGURE_FLAGS = [
    "--logo", "11", "--favicon", "12", "--hero-image", "0",
    "--social-links", "3, 5,8", "--cta", "Get a quote=/contact?from=home, Call=tel:+911",
    "--colors-primary-text", "#000001", "--colors-secondary-text", "#000002",
    "--colors-accent-text", "#000003", "--colors-body-text", "#000004",
    "--colors-dark-primary", "#100001", "--colors-dark-secondary", "#100002",
    "--colors-dark-accent", "#100003", "--colors-dark-body", "#100004",
    "--colors-dark-primary-text", "#200001", "--colors-dark-secondary-text", "#200002",
    "--colors-dark-accent-text", "#200003", "--colors-dark-body-text", "#200004",
    "--heading-font", "Inter, sans-serif", "--body-font", "Lora, serif",
    "--heading-weight", "700", "--corner-radius", "0.5rem",
    "--shadow", "0 2px 8px rgba(0,0,0,.1)", "--section-padding", "4rem",
    "--heading-letter-spacing", "-0.02em", "--custom-css", ".hero{color:red}",
    "--email", "hi@acme.example", "--phone", "+91 20 1234", "--subdomain", "acme",
    "--street", "1 Main St", "--city", "Pune", "--region", "MH",
    "--postal-code", "411001", "--country", "IN",
]  # fmt: skip
ADDRESS = {
    "streetAddress": "1 Main St",
    "addressLocality": "Pune",
    "addressRegion": "MH",
    "postalCode": "411001",
    "addressCountry": "IN",
}
CONFIGURE_BODY = {
    "config": {
        "logo": 11,
        "favicon": 12,
        "hero_image": 0,
        "social_links": [3, 5, 8],
        "cta": [
            {"label": "Get a quote", "action": "/contact?from=home"},
            {"label": "Call", "action": "tel:+911"},
        ],
    },
    "colors": {
        "fg_primary": "#000001",
        "fg_secondary": "#000002",
        "fg_accent": "#000003",
        "fg_body": "#000004",
        "dark_bg_primary": "#100001",
        "dark_bg_secondary": "#100002",
        "dark_bg_accent": "#100003",
        "dark_bg_body": "#100004",
        "dark_fg_primary": "#200001",
        "dark_fg_secondary": "#200002",
        "dark_fg_accent": "#200003",
        "dark_fg_body": "#200004",
    },
    "design": {
        "font_heading": "Inter, sans-serif",
        "font_body": "Lora, serif",
        "heading_weight": "700",
        "radius": "0.5rem",
        "shadow": "0 2px 8px rgba(0,0,0,.1)",
        "section_pad": "4rem",
        "tracking_heading": "-0.02em",
    },
    "style": {"custom_css": ".hero{color:red}"},
    "site": {
        "email": "hi@acme.example",
        "phone": "+91 20 1234",
        "subdomain": "acme",
        "address": ADDRESS,
    },
}

# (node, argv, the fields the request body must carry)
CASES: list[tuple[str, list[str], dict[str, Any]]] = [
    ("artifact", ["create", "--name", "svc", *ARTIFACT_FLAGS], ARTIFACT_BODY),
    (
        "artifact",
        [
            "update",
            "--slug",
            "svc",
            "--name",
            "svc2",
            "--pnode",
            "home",
            *ARTIFACT_FLAGS,
        ],
        {"name": "svc2", "parent": "home", **ARTIFACT_BODY},
    ),
    (
        "artifact.design",
        [
            "update", "--slug", "svc",
            "--icon-template", "i1", "--card-template", "c1", "--list-template", "l1",
            "--section-view", "icon", "--catalog-view", "list",
        ],
        {
            "icon_template": "i1",
            "card_template": "c1",
            "list_template": "l1",
            "section_view": "icon",
            "catalog_view": "list",
        },
    ),  # fmt: skip
    ("artifact.map", ["create", "--slug", "svc", *MAP_FLAGS], MAP_BODY),
    ("artifact.map", ["update", "--slug", "svc", "--id", "3", *MAP_FLAGS], MAP_BODY),
    (
        "artifact.url",
        ["update", "--slug", "svc", "--id", "3", "--name", "docs", "--order", "4"],
        {"external_url": "docs", "order": 4},
    ),
    ("media", ["update", "--slug", "m1", "--filename", "hero"], {"filename": "hero"}),
    ("redirect", ["create", *REDIRECT_FLAGS], REDIRECT_BODY),
    ("redirect", ["update", "--id", "3", *REDIRECT_FLAGS], REDIRECT_BODY),
    (
        "redirect.cookie",
        [
            "replace", "--cookie-name", "lang", "--cookie-value", "hi",
            "--target", "https://hi.example.com",
        ],
        {"cookie_name": "lang", "cookie_value": "hi", "target": "https://hi.example.com"},
    ),  # fmt: skip
    ("seo", ["create", *SEO_FLAGS], SEO_BODY),
    ("seo", ["update", "--id", "3", *SEO_FLAGS], SEO_BODY),
    ("url", ["create", *URL_FLAGS], URL_BODY),
    ("url", ["update", "--name", "docs", *URL_FLAGS], URL_BODY),
    ("urlmap", ["create", *URLMAP_FLAGS], URLMAP_BODY),
    ("urlmap", ["update", "--id", "3", *URLMAP_FLAGS], URLMAP_BODY),
    (
        "site",
        ["create", "--name", "Acme", "--subdomain", "acme"],
        {"subdomain": "acme"},
    ),
    ("site", ["configure", *CONFIGURE_FLAGS], CONFIGURE_BODY),
    (
        "site",
        [
            "create", "--name", "Acme", "--template", "agency",
            "--street", "1 Main St", "--city", "Pune", "--region", "MH",
            "--postal-code", "411001", "--country", "IN",
        ],
        {"template": "agency", "address": ADDRESS},
    ),  # fmt: skip
    (
        "artifact.map",
        ["update", "--slug", "svc", "--id", "3", "--source-artifact-id", "9"],
        {"artifact_a": 9},
    ),
]


@pytest.mark.parametrize(
    "node,argv,fields", CASES, ids=[f"{n} {a[0]}" for n, a, _ in CASES]
)
def test_each_field_flag_sends_its_field(
    node: str,
    argv: list[str],
    fields: dict[str, Any],
    server: FakeServer,
    run_cli: Callable[..., tuple[int, str, str]],
) -> None:
    cli = importlib.import_module(f"eninesites.{node}.__main__")
    code, _, err = run_cli(cli.main, [*argv, "--json"])
    assert (code, err) == (0, "")
    sent = server.last.json()
    assert {k: sent.get(k) for k in fields} == fields


def test_redirect_false_keeps_the_address_canonical(
    server: FakeServer, run_cli: Callable[..., tuple[int, str, str]]
) -> None:
    argv = ["update", "--id", "3", "--redirect", "false", "--json"]
    assert run_cli(urlmap.main, argv)[0] == 0
    assert server.last.json() == {"is_canonical": True}


@pytest.mark.parametrize(
    "node,flag,why",
    [
        ("artifact.design", "--section-view", "invalid choice: 'x'"),
        ("artifact.map", "--artifact-id", "expected a whole number"),
    ],
)
def test_a_view_or_id_flag_refuses_a_bad_value(
    node: str, flag: str, why: str, run_cli: Callable[..., tuple[int, str, str]]
) -> None:
    cli = importlib.import_module(f"eninesites.{node}.__main__")
    argv = ["update", "--slug", "a", "--id", "1", flag, "x"]
    if node == "artifact.design":
        argv.remove("--id")
        argv.remove("1")
    code, out, err = run_cli(cli.main, argv)
    assert (code, out) == (2, "")
    assert why in err
