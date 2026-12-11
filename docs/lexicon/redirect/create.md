---
name: create
kind: verb
domain: [eninesites]
params: [site-path, target, domain, api-key, base-url, project-name, data, dry-run]
invocations: [""]
summary: "Redirect a path, and everything under it, to an https address"
pnode: [./README.md]
bearing: draft
---

# create

The `--data` file holds `path` and `target`:

    {"path": "academy", "target": "https://academy.example.com"}

A request to `/academy`, or to anything under it, that the site has no page for answers 302 to
the target plus the rest of the path. A blank `path` covers every path the site has no page
for. The target must be an https address on a subdomain of one of the site's domains, with no
query string or fragment. The server refuses anything else with a 400 that names the field.
