---
pnode: [README.md]
---

# Changelog

All notable changes to this project are documented in this file. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 0.4.0 - 2026-12-14

### Added

- feat(cli)!: name site design, colour and address fields; FAQ flags (0197156)
- feat(cli): have the server check a --dry-run write (5663adc)

## 0.3.0 - 2026-12-11

### Added

- feat(cli)!: name every plain field, and drop the server's admin commands (9ba7bb8)
- feat(cli)!: add artifact tag get; drop aeo --url, site propose/build (a28b777)

## 0.2.1 - 2026-12-10

### Changed

- build: describe the package for PyPI (66e102a)

### Documentation

- docs: link the lexicon by its GitHub address (352ccbb)

## 0.2.0 - 2026-12-09

### Added

- An `eninesites` command, so a pipx install works: `eninesites site list` runs
  `python -m eninesites.site list`. Before this pipx refused the package, which declared no
  command, and could not reach `python -m eninesites` in its own environment either.

- A browser login approved with "Can make changes" unticked (server API 5.8) can only read.
  `login` now says so, `config` shows it (`access`, `read_only`), and a write refused for it
  says to log in again and leave the box ticked, instead of the server's advice to make a new
  token.

- `redirect list|create|get|update|delete`: a site's path redirects. A request to a path the
  site has no page for, or to anything under it, answers 302 to an https address on a
  subdomain of the site's domains. `create --data` takes `{"path": ..., "target": ...}`; a
  blank `path` covers every path the site has no page for. `redirect cookie get|replace|delete`
  manages the one homepage cookie redirect: a visit to `/` carrying a cookie with an exact
  value is sent to the target. Both send `--data` as given, and the server's 400 names any
  field it refuses.

- `site configure --name` renames a site and `site configure --active true|false` puts it
  online or takes it offline without deleting it (server API 5.5 and 5.6). The server
  refuses the switch on the free plan and to an editor. `site get` shows a site's name,
  whether it is online, its subdomain, theme, headings and contact details; `--json` adds
  its colors, design tokens and custom CSS.

- Every command waits out the API's per-minute rate limit instead of stopping. On a `429`
  with a `Retry-After` of at most 120 seconds the client sleeps that long and sends the call
  again, up to 5 times; the server refuses a limited call before doing anything and does not
  count it, so resending a write is safe. A longer wait is the per-day limit, reported at once
  with the time to wait in hours and minutes. Generated scripts such as `create.sh` make
  hundreds of writes in a row, and before this the first `429` stopped them half-way.

- `login` signs in through the browser, like the eninesites MCP connector. Later commands
  send the stored token as `Bearer` and renew it when the server says it has expired. `logout`
  revokes it, and logging in with a key replaces it. `config` shows which kind of login a
  profile uses (`auth`) and when its token expires.

- The README (under "For agents and scripts") and AGENTS.md now point to the private
  [eninesites-examples](https://github.com/eninesites/eninesites-examples) repository:
  eninesites' sample sites built and edited with this CLI, one folder per site.

- `artifact.url list|attach|get|update|detach`: an item's external URLs, in order. `attach
  --name` links a saved URL (`url list`), with `--order` to place it; `update --data` reorders
  it or points it at another saved URL; `detach` leaves the saved URL in the catalog.

- `url list --url <address>` finds the saved URL an address already is, matched the way the
  catalog dedupes, so a link can be found before `artifact.url attach` uses it.

- `python -m eninesites.plan list`: the subscription plans you can create a site on, cheapest
  first. Each slug is a value `site create --plan` and `site copy --plan` accept.

- `--dry-run` on every write verb: the request the verb would send, returned as its result
  and not sent.
- `python -m eninesites describe`: every command, its flags and its output schema, as data.
- `theme custom import --activate true` makes the imported custom theme the live one; left
  out (or `false`), the live theme stays, as the server does since its API 3.0.0. The result now says whether it
  did (`active`) and which theme was live before (`previous_theme`), so the switch can be undone
  with `site configure --theme`.
- Under `--json`, a refusal is one JSON document on stderr (`status`, `code`, `detail`,
  `errors`, `method`, `path`), carrying the server's problem details instead of flattening
  them into a sentence; a usage error is the same document with `code` `usage`.
- `theme custom delete --name <label>` deletes a custom theme and its templates. The server
  refuses (409) a theme that is public, live on any site, or another theme's parent.
- `user remove --username <name>` takes a member off the site; their account, other sites
  and tokens stay. The server refuses (409) to remove the site's last admin.
- `artifact.image attach --order` places a gallery image (without it, the image goes last),
  and `artifact.image update --id --order` moves one. Gallery rows now carry `order`.

### Changed

- **Breaking:** logging in with an API key now needs `login --with-token` (hidden prompt or
  stdin) or `login --api-key <key>`. A script that pipes its key to a bare `login` must add
  `--with-token`; without it the CLI starts a browser login, which gives up after 5 minutes
  where no browser answers.

- `site load` and `site restore` follow the server's API 2.2.0, where both replace the whole
  site: `load` sends a `.json` export as the request body and keeps the media library (every
  media name in it must already be there); `restore` uploads a `.zip` backup and replaces the
  content and media. Neither merges any more. `site dump --format` takes `json` (still the
  default) or `zip`; the server dropped `yaml`, `csv` and `media`.

- A write verb's api function returns `<Result> | PlannedRequest` and takes `dry_run`; a
  Python caller indexes the result through `eninesites.lib.dryrun.done(result)`, which
  returns `<Result>` and raises `TypeError` on a planned request.

- racecar's delivered files synced to `4f4a72b6`. The package gains `lib/error/`, racecar's
  error packet schema and its types, which nothing uses yet. `lib/cli.py` is racecar's own
  again: racecar now exits 2 on a missing required argument, as this CLI already did.

- racecar's delivered files synced to `ccd3547`; `pylint` pinned to 4.0.9, the version racecar
  lints its delivered files under.

- Every noun, verb and flag has real help text in `--help` and `describe`, in place of
  `TODO — what X means`. Each text is its word's summary in `docs/lexicon/`, and a test fails
  when the two differ. `--domain`, `--slug` and `--json` are reworded: `--slug` said "artifact"
  where it also names a media item or a tag.

### Removed

- `site restore --mode`: the server dropped `merge` and `clobber`, and a restore always
  replaces.

- The `page` and `chat` nouns (`page crawl`, `chat stream`, `chat magic-link`). Every verb on
  them only refused: crawling a page is a server chat tool with no REST endpoint, and the chat
  endpoints accept a browser session, never an API key. They no longer appear in the command
  listing or in `describe`.

- Flags that only the server's own `manage.py` takes, and that every command here refused:
  `site create --user --sample`, `site load --name --user --email`,
  `site restore --name --user --plan`, `site copy --user` and `audit run --limit`. Passing one
  now reads as an unknown flag.

### Fixed

- Under `--json`, `plan list` and the `artifact.url` commands print a refusal as one JSON
  document on stderr, as every other command does; they printed a plain-text line.

- `site create --help` and `site configure --help` no longer say `--theme` defaults to
  `bauhaus`. The CLI sends no theme when the flag is left out, and a site created without one
  has no theme and shows unstyled; an agent that trusted the help built such a site.

- `site restore` describes itself as restoring a .zip backup; its help repeated `site load`'s.

- The SEO page commands work, as `python -m eninesites.seo`: the noun was `seo-page`, which
  racecar built as an unimportable package.

- `--id`, `--format` and `--copyright` show as `ID`, `FORMAT` and `COPYRIGHT` in usage instead
  of `ID_`, `FORMAT_` and `COPYRIGHT_`.

### Added

- feat(cli): make every command usable by an agent (e3ada06)
- feat(cli)!: remove the page and chat nouns (abb9a5e)
- feat(cli)!: remove the flags no REST endpoint takes (ba9f9bd)
- feat(theme): let theme custom import leave the live theme alone (4049ec2)
- feat(site)!: match site load, restore and dump to API 2.2.0 (c14f007)
- feat(plan): add plan list for the plans a site can be created on (dc2f46c)
- feat(url): find the saved URL a web address already is (09933e9)
- feat(artifact): add artifact.url for an item's external URLs (ebc417b)
- feat(theme): add theme custom delete (c77e8de)
- feat(user): add user remove (db12369)
- feat(artifact): place and move an artifact's gallery images (b5b8e88)
- feat(cli): add login --browser, the MCP connector's OAuth login (9e71915)
- feat(cli): wait out a 429 and send the request again (70bd392)
- feat(cli)!: make browser login the default, keys need --with-token (1df26e6)
- feat(redirect): add redirect list, create, get, update and delete (251ada0)
- feat(redirect): add redirect cookie get, replace and delete (954d720)
- feat(site): add site get, and --name and --active to site configure (a8df10f)
- feat(cli): add the eninesites command and report read-only logins (f9c2e3c)
- feat(cli): spell every command the way the eninesites command was typed (4015675)

### Changed

- chore: apply racecar standards, synced to racecar 4f4a72b6 (ec80f02)
- build: cap pytest below 9.2 so the test lint stops crashing (c2b6f4d)
- chore: sync racecar's check scripts to 153e25ab (3738950)

### Fixed

- fix(theme): say theme custom import keeps the live theme by default (6785f36)
- fix(cli): revoke a browser login at /o/revoke_token/ (9fd6874)
- fix(cli): drop the false bauhaus default from --theme help (333ed5d)

### Documentation

- docs(cli): give every noun, verb and flag real help text (9b4a439)
- docs(cli): describe site restore as restoring a backup (2607173)
- docs(site): say site create makes up a domain on any plan (c72fbaa)
- docs: point the README and AGENTS.md to the examples repository (f5c02c1)
- docs: describe eninesites-examples as the sample sites (137d594)
- docs: name the API in code comments, not the server's source (2406375)

## 0.1.0 - 2026-10-05

### Added

- The `eninesites` package: a client of the eninesites REST API, usable as a Python library
  (`from eninesites.<noun> import api`) and as a command line (`python -m eninesites.<noun> <verb>`).
- Token authentication: `login`, `logout` and `config`, `--api-key`, `--base-url`,
  `--project-name`, `ENINESITES_*` environment variables and profiles in
  `~/.config/eninesites/config.toml`.
- Commands for sites, themes, custom themes, artifacts and their roles, maps, tags, images,
  design and AEO data; site tags, URLs, URL maps, media, users, audits and AEO inspection.
