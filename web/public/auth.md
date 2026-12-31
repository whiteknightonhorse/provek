# provek.dev auth.md

## Audience

Any agent or program reading or writing provek.dev.

## Authentication: none

Every resource is public and served to anonymous requests. There is no registration, no API key, no OAuth authorization server, no token endpoint and no /.well-known/oauth-* metadata, because nothing is gated. Do not probe /agent/auth or any registration endpoint: none exists, and the 404 is the answer.

## Readable without credentials

- /data/registry.json
- /data/passports/<slug>.json (CORS-open)
- every page, with `Accept: text/markdown`
- /.well-known/api-catalog
- /.well-known/ai-catalog.json
- /llms.txt
- /.well-known/agent-skills/index.json

## The two anonymous writes

Both are anonymous and open to any caller, and both answer same-origin browser requests only: `/api/apply` sends no cross-origin allowance, and `/api/witness-submit` refuses a different Origin with 403. Neither takes a credential.

- `POST /api/apply` submits a public repository for verification. A request for a repository not yet in the registry is measured only after that repository shows the request's confirmation code on a line of its own in the file `.provek-request` at the root of its default branch; no credential is involved, and the code is in the POST answer and in `GET /api/apply/<id>`. Limited per IP at the edge (5 per 10 s). `GET /api/apply/<id>` reads the state of one request.
- `POST /api/witness-submit` asked the GenLayer Evidence Witness for a check, signed by the operator's key held server-side. As of 2026-12-22 it is switched off and answers 503 with the reason, because the contract's network moved; `GET` on the same route reports `enabled: false`. When it is on, it is limited to 3 per client per hour and 50 per UTC day for the whole service. See /witness/.

Every route, status code and body field of both is in /openapi.json, which declares no security scheme because none exists.

## If this changes

This file is the only statement of this site's authentication. A credential, a registration endpoint or OAuth metadata would be announced here first and recorded in DECISIONS.md.

## Security contact

/.well-known/security.txt
