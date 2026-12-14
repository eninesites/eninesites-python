"""CLI entry: python -m eninesites.site

Create/manage your site

A thin surface over ``api``: each verb is one ``_cmd_<verb>`` that calls one api function
and hands its result to a renderer. It decides nothing and prints nothing itself. Every
verb takes ``--json``: the api result as JSON, the shape ``output()`` publishes, instead of
the text view. ``main()`` is ``lib.cli.run``: an ``ApiError`` the api raises is printed on
stderr and its ``exit_code`` returned.
"""

# Every verb's parser block restates the shared --domain, --api-key, --base-url and
# --project-name flags, because racecar's audit reads each flag from that verb's own
# add_argument call; factoring them into a helper would hide them from it. The repetition
# across nouns is that form's, so pylint's duplicate-code check does not apply here.
# pylint: disable=duplicate-code

from __future__ import annotations

import argparse
from pathlib import Path

from eninesites.errors import ApiError
from eninesites.lib import dryrun
from eninesites.lib.cli import NounParser, print_commands, run
from eninesites.lib.renderer import json as json_renderer
from eninesites.schema import returns
from eninesites.site import api
from eninesites.site.lib.renderer import plaintext


def commands() -> list[tuple[str, str]]:
    """This node's sub-nouns, as (name, summary); its verbs are declared in subcommands()."""
    return []


def _print_commands() -> None:
    """This node's listing: its sub-nouns, then its verbs. The body is lib/cli.py's."""
    print_commands(__package__ or "eninesites.site", commands(), subcommands())


def _cmd_create(args: argparse.Namespace) -> int:
    result = api.create_site(
        name=args.name,
        subdomain=args.subdomain,
        domain=args.domain,
        email=args.email,
        phone=args.phone,
        street=args.street,
        city=args.city,
        region=args.region,
        postal_code=args.postal_code,
        country=args.country,
        template=args.template,
        theme=args.theme,
        plan=args.plan,
        api_key=args.api_key,
        base_url=args.base_url,
        project_name=args.project_name,
        data=args.data,
        dry_run=args.dry_run,
    )
    return json_renderer.show(args, result, plaintext.print_create)


def _cmd_list(args: argparse.Namespace) -> int:
    result = api.list_site(
        api_key=args.api_key, base_url=args.base_url, project_name=args.project_name
    )
    return json_renderer.show(args, result, plaintext.print_list)


def _cmd_dump(args: argparse.Namespace) -> int:
    result = api.dump_site(
        domain=args.domain,
        output=args.output,
        format_=args.format_,
        api_key=args.api_key,
        base_url=args.base_url,
        project_name=args.project_name,
    )
    return json_renderer.show(args, result, plaintext.print_dump)


def _cmd_load(args: argparse.Namespace) -> int:
    result = api.load_site(
        domain=args.domain,
        api_key=args.api_key,
        base_url=args.base_url,
        project_name=args.project_name,
        path=args.path,
        dry_run=args.dry_run,
    )
    return json_renderer.show(args, result, plaintext.print_load)


def _cmd_restore(args: argparse.Namespace) -> int:
    result = api.restore_site(
        domain=args.domain,
        api_key=args.api_key,
        base_url=args.base_url,
        project_name=args.project_name,
        path=args.path,
        dry_run=args.dry_run,
    )
    return json_renderer.show(args, result, plaintext.print_restore)


def _cmd_copy(args: argparse.Namespace) -> int:
    result = api.copy_site(
        domain=args.domain,
        to=args.to,
        name=args.name,
        plan=args.plan,
        api_key=args.api_key,
        base_url=args.base_url,
        project_name=args.project_name,
        dry_run=args.dry_run,
    )
    return json_renderer.show(args, result, plaintext.print_copy)


def _cmd_configure(args: argparse.Namespace) -> int:
    result = api.configure_site(
        domain=args.domain,
        title=args.title,
        subtitle=args.subtitle,
        copyright_=args.copyright_,
        theme=args.theme,
        colors_primary=args.colors_primary,
        colors_secondary=args.colors_secondary,
        colors_accent=args.colors_accent,
        colors_body=args.colors_body,
        name=args.name,
        active=args.active,
        logo=args.logo,
        favicon=args.favicon,
        hero_image=args.hero_image,
        social_links=args.social_links,
        cta=args.cta,
        colors_primary_text=args.colors_primary_text,
        colors_secondary_text=args.colors_secondary_text,
        colors_accent_text=args.colors_accent_text,
        colors_body_text=args.colors_body_text,
        colors_dark_primary=args.colors_dark_primary,
        colors_dark_secondary=args.colors_dark_secondary,
        colors_dark_accent=args.colors_dark_accent,
        colors_dark_body=args.colors_dark_body,
        colors_dark_primary_text=args.colors_dark_primary_text,
        colors_dark_secondary_text=args.colors_dark_secondary_text,
        colors_dark_accent_text=args.colors_dark_accent_text,
        colors_dark_body_text=args.colors_dark_body_text,
        heading_font=args.heading_font,
        body_font=args.body_font,
        heading_weight=args.heading_weight,
        corner_radius=args.corner_radius,
        shadow=args.shadow,
        section_padding=args.section_padding,
        heading_letter_spacing=args.heading_letter_spacing,
        custom_css=args.custom_css,
        email=args.email,
        phone=args.phone,
        subdomain=args.subdomain,
        street=args.street,
        city=args.city,
        region=args.region,
        postal_code=args.postal_code,
        country=args.country,
        api_key=args.api_key,
        base_url=args.base_url,
        project_name=args.project_name,
        path=args.path,
        dry_run=args.dry_run,
    )
    return json_renderer.show(args, result, plaintext.print_configure)


def _cmd_select(args: argparse.Namespace) -> int:
    result = api.select_site(
        domain=args.domain,
        project_name=args.project_name,
        api_key=args.api_key,
        base_url=args.base_url,
        dry_run=args.dry_run,
    )
    return json_renderer.show(args, result, plaintext.print_select)


def _cmd_randomize_subdomain(args: argparse.Namespace) -> int:
    result = api.randomize_subdomain_site(
        domain=args.domain,
        api_key=args.api_key,
        base_url=args.base_url,
        project_name=args.project_name,
        dry_run=args.dry_run,
    )
    return json_renderer.show(args, result, plaintext.print_randomize_subdomain)


def _cmd_get(args: argparse.Namespace) -> int:
    result = api.get_site(
        domain=args.domain,
        api_key=args.api_key,
        base_url=args.base_url,
        project_name=args.project_name,
    )
    return json_renderer.show(args, result, plaintext.print_get)


def subcommands() -> list[tuple[str, str]]:
    """One (verb, summary) per verb: the one home of each verb's help text."""
    return [
        ("create", "Create a new site"),
        ("list", "List sites accessible to the authenticated user"),
        ("dump", "Download your site as a .zip backup or JSON data"),
        ("load", "Replace your site's content with a JSON export (media stays)"),
        ("restore", "Replace your site with a .zip backup (content and media)"),
        ("copy", "Duplicate the site into a new domain"),
        (
            "configure",
            (
                "Update site configuration, theme, colors, design tokens, and/or"
                " custom CSS"
            ),
        ),
        ("select", "Set a default site, so you can leave out --domain"),
        ("randomize-subdomain", "Randomize the site's subdomain"),
        ("get", "Show your site's name, whether it is online, its theme and headings"),
    ]


# One add_argument per lexicon param of each verb: the lexicon decides the length.
def parser() -> argparse.ArgumentParser:  # pylint: disable=too-many-statements
    """Build the parser without parsing: the audit and --help both read this."""
    p = NounParser(
        prog="python -m eninesites.site",
        description="Create/manage your site",
        nodes=commands(),
    )
    sub = p.verbs(subcommands(), dest="phase")

    p_create = sub.add_parser("create")
    p_create.add_argument(
        "--name", help="Name of the site, theme, artifact, tag or URL"
    )
    p_create.add_argument("--subdomain", help="Subdomain for your site")
    p_create.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_create.add_argument("--email", help="Contact email for your site")
    p_create.add_argument("--phone", help="Contact phone for your site")
    p_create.add_argument("--street", help="Street address for your site")
    p_create.add_argument("--city", help="City for your site's address")
    p_create.add_argument("--region", help="State or region for your site's address")
    p_create.add_argument(
        "--postal-code", help="Postal or ZIP code for your site's address"
    )
    p_create.add_argument("--country", help="Country for your site's address")
    p_create.add_argument(
        "--template",
        help=(
            "Starter content to build the site from"
            " (e.g. agency, company, designer, student); not a theme"
        ),
    )
    p_create.add_argument(
        "--theme", help="Theme for your site, by name from theme list"
    )
    p_create.add_argument(
        "--plan",
        type=Path,
        help="Subscription plan for your site, from plan list (default: free)",
    )
    p_create.add_argument("--api-key", help="Your API key (overrides the stored one)")
    p_create.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_create.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_create.add_argument(
        "--data", type=Path, help="JSON file with extra fields (- reads from stdin)"
    )
    p_create.set_defaults(func=_cmd_create)

    p_list = sub.add_parser("list")
    p_list.add_argument("--api-key", help="Your API key (overrides the stored one)")
    p_list.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_list.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_list.set_defaults(func=_cmd_list)

    p_dump = sub.add_parser("dump")
    p_dump.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_dump.add_argument(
        "--output", type=Path, help="Where to save the file (default: current folder)"
    )
    p_dump.add_argument(
        "--format",
        dest="format_",
        metavar="FORMAT",
        help="File format: json (default) or zip",
    )
    p_dump.add_argument("--api-key", help="Your API key (overrides the stored one)")
    p_dump.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_dump.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_dump.set_defaults(func=_cmd_dump)

    p_load = sub.add_parser("load")
    p_load.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_load.add_argument("--api-key", help="Your API key (overrides the stored one)")
    p_load.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_load.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_load.add_argument("--path", type=Path, help="File to upload")
    p_load.set_defaults(func=_cmd_load)

    p_restore = sub.add_parser("restore")
    p_restore.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_restore.add_argument("--api-key", help="Your API key (overrides the stored one)")
    p_restore.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_restore.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_restore.add_argument("--path", type=Path, help="File to upload")
    p_restore.set_defaults(func=_cmd_restore)

    p_copy = sub.add_parser("copy")
    p_copy.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_copy.add_argument(
        "--to", required=True, help="Domain for the new copy of your site"
    )
    p_copy.add_argument("--name", help="Name of the site, theme, artifact, tag or URL")
    p_copy.add_argument(
        "--plan",
        type=Path,
        help="Subscription plan for your site, from plan list (default: free)",
    )
    p_copy.add_argument("--api-key", help="Your API key (overrides the stored one)")
    p_copy.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_copy.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_copy.set_defaults(func=_cmd_copy)

    p_configure = sub.add_parser("configure")
    p_configure.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_configure.add_argument("--title", help="Title for your site or content")
    p_configure.add_argument("--subtitle", help="Subtitle for your site")
    p_configure.add_argument(
        "--copyright",
        dest="copyright_",
        metavar="COPYRIGHT",
        help="Footer copyright text for your site",
    )
    p_configure.add_argument(
        "--theme", help="Theme for your site, by name from theme list"
    )
    p_configure.add_argument("--colors-primary", help="Primary background color")
    p_configure.add_argument("--colors-secondary", help="Secondary background color")
    p_configure.add_argument("--colors-accent", help="Accent background color")
    p_configure.add_argument("--colors-body", help="Page background color")
    p_configure.add_argument(
        "--name", help="Name of the site, theme, artifact, tag or URL"
    )
    p_configure.add_argument(
        "--active",
        help="Put your site online (true) or take it offline (false); not on the free plan",
    )
    p_configure.add_argument(
        "--logo", help="Media id for the site's logo, from media list; 0 removes it"
    )
    p_configure.add_argument(
        "--favicon",
        help="Media id for the site's favicon, from media list; 0 removes it",
    )
    p_configure.add_argument(
        "--hero-image",
        help="Media id for the homepage hero image, from media list; 0 removes it",
    )
    p_configure.add_argument(
        "--social-links",
        help='Social link ids from url list, comma-separated, in order ("" removes them)',
    )
    p_configure.add_argument(
        "--cta",
        help='Homepage buttons as label=action, comma-separated ("" removes them)',
    )
    p_configure.add_argument(
        "--colors-primary-text", help="Text color on the primary background"
    )
    p_configure.add_argument(
        "--colors-secondary-text", help="Text color on the secondary background"
    )
    p_configure.add_argument(
        "--colors-accent-text", help="Text color on the accent background"
    )
    p_configure.add_argument("--colors-body-text", help="Page text color")
    p_configure.add_argument(
        "--colors-dark-primary", help="Primary background color in dark mode"
    )
    p_configure.add_argument(
        "--colors-dark-secondary", help="Secondary background color in dark mode"
    )
    p_configure.add_argument(
        "--colors-dark-accent", help="Accent background color in dark mode"
    )
    p_configure.add_argument(
        "--colors-dark-body", help="Page background color in dark mode"
    )
    p_configure.add_argument(
        "--colors-dark-primary-text",
        help="Text color on the primary background in dark mode",
    )
    p_configure.add_argument(
        "--colors-dark-secondary-text",
        help="Text color on the secondary background in dark mode",
    )
    p_configure.add_argument(
        "--colors-dark-accent-text",
        help="Text color on the accent background in dark mode",
    )
    p_configure.add_argument(
        "--colors-dark-body-text", help="Page text color in dark mode"
    )
    p_configure.add_argument(
        "--heading-font", help='Font for headings, e.g. "Inter, sans-serif"'
    )
    p_configure.add_argument(
        "--body-font", help='Font for body text, e.g. "Inter, sans-serif"'
    )
    p_configure.add_argument("--heading-weight", help="Heading font weight, e.g. 700")
    p_configure.add_argument("--corner-radius", help="Corner radius, e.g. 0.5rem")
    p_configure.add_argument(
        "--shadow", help='Card shadow, e.g. "0 2px 8px rgba(0,0,0,.1)"'
    )
    p_configure.add_argument(
        "--section-padding", help="Space around page sections, e.g. 4rem"
    )
    p_configure.add_argument(
        "--heading-letter-spacing", help="Heading letter spacing, e.g. -0.02em"
    )
    p_configure.add_argument(
        "--custom-css", help='Custom CSS for your site, as text ("" removes it)'
    )
    p_configure.add_argument("--email", help="Contact email for your site")
    p_configure.add_argument("--phone", help="Contact phone for your site")
    p_configure.add_argument("--subdomain", help="Subdomain for your site")
    p_configure.add_argument("--street", help="Street address for your site")
    p_configure.add_argument("--city", help="City for your site's address")
    p_configure.add_argument("--region", help="State or region for your site's address")
    p_configure.add_argument(
        "--postal-code", help="Postal or ZIP code for your site's address"
    )
    p_configure.add_argument("--country", help="Country for your site's address")
    p_configure.add_argument(
        "--api-key", help="Your API key (overrides the stored one)"
    )
    p_configure.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_configure.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_configure.add_argument("--path", type=Path, help="File to upload")
    p_configure.set_defaults(func=_cmd_configure)

    p_select = sub.add_parser("select")
    p_select.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_select.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_select.add_argument("--api-key", help="Your API key (overrides the stored one)")
    p_select.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_select.set_defaults(func=_cmd_select)

    p_randomize_subdomain = sub.add_parser("randomize-subdomain")
    p_randomize_subdomain.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_randomize_subdomain.add_argument(
        "--api-key", help="Your API key (overrides the stored one)"
    )
    p_randomize_subdomain.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_randomize_subdomain.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_randomize_subdomain.set_defaults(func=_cmd_randomize_subdomain)

    p_get = sub.add_parser("get")
    p_get.add_argument(
        "--domain", help="Your site's domain (overrides the one set by site select)"
    )
    p_get.add_argument("--api-key", help="Your API key (overrides the stored one)")
    p_get.add_argument(
        "--base-url", help="Server to talk to (default: https://eninesites.com)"
    )
    p_get.add_argument(
        "--project-name", help="Config profile to use (default: default)"
    )
    p_get.set_defaults(func=_cmd_get)

    for verb_parser in sub.choices.values():
        json_renderer.add_flag(verb_parser)
    for name, verb_parser in sub.choices.items():
        if dryrun.is_write(api.VERBS[name]):
            dryrun.add_flag(verb_parser)
    return p


def main(argv: list[str] | None = None) -> int:
    """Run one verb; with none, list the sub-nouns, or print the help when there are none."""
    listing = _print_commands if commands() else None
    return run(
        parser(),
        argv,
        refusal=ApiError,
        error=plaintext.error,
        listing=listing,
        json_error=json_renderer.error,
    )


def output() -> list[tuple[dict[str, object], dict[str, object]]]:
    """(params, schema) per verb, generated from each api function's return type."""
    return [({"phase": verb}, returns(fn)) for verb, fn in sorted(api.VERBS.items())]


if __name__ == "__main__":
    raise SystemExit(main())
