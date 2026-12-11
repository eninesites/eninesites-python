---
name: replace
kind: verb
domain: [eninesites]
params: [cookie-name, cookie-value, target, domain, api-key, base-url, project-name, data, dry-run]
invocations: [""]
summary: "Set the site's homepage cookie redirect, replacing any"
pnode: [./README.md]
bearing: draft
---

# replace

The `--data` file holds all three fields:

    {"cookie_name": "lang", "cookie_value": "hi", "target": "https://hi.example.com"}

A GET or HEAD to `/` carrying the cookie `lang` with exactly the value `hi` answers 302 to the
target. A site has at most one cookie redirect, so this creates it or replaces it whole.
