---
name: update
kind: verb
domain: [eninesites]
params: [id, site-path, target, domain, api-key, base-url, project-name, data, dry-run]
invocations: [""]
summary: "Change a path redirect's path or target"
pnode: [./README.md]
bearing: draft
---

# update

The `--data` file holds the fields to change, `path`, `target` or both:

    {"target": "https://learn.example.com"}
