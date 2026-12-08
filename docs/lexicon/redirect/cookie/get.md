---
name: get
kind: verb
domain: [eninesites]
params: [domain, api-key, base-url, project-name]
invocations: [""]
summary: "Get the site's homepage cookie redirect"
pnode: [./README.md]
bearing: draft
---

# get

A site with no cookie redirect answers 404, the same answer as a site that does not exist, so
this exits 2 with the server's message rather than printing an empty record.
