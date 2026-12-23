# ATHENA Option A — on-demand authenticated refresh (v0.5)

## Deployment status
Website client committed. **Not connected to a server**: the user must provision a trusted private HTTPS evidence endpoint. Do not point the website at GitHub raw files, GitHub API, Pythonista localhost, or an unauthenticated public JSON feed and call it secure.

## Contract
- GET https://<private-host>/evidence
- Authorization: Bearer <short-lived-scoped-token>
- Accept: application/json
- 200 response Content-Type: application/json
- JSON schema: `athena-site-bridge-0.2`, `candles` array required; optional `research`, `reviews`, `audits`, `replays`, `issues`, `legacy1m`, `revisions`.
- Server should enforce token expiration, read-only access, CORS allow-origin `https://celosmj-stack.github.io`, rate limits, TLS, response size limits, no secrets in logs, no cache, and authentication before responding.
- Reject redirects. Return 401/403 on invalid credentials. Avoid exposing raw private records beyond explicitly authorized scope.
- Browser makes **no requests on load**, only when the user presses Refresh in Manual review mode. Offline/Audit never initiate refresh.
- Credentials are never stored in localStorage or JSON export. A token is sent only to the endpoint the user enters and confirms. Beware untrusted endpoints.
- The current browser merge validates candle keys, timestamps, and numeric close, but it is not a complete provenance/signature verifier. Do not treat remote data as certified until server-side checks exist.
- Browser import is ephemeral; manual export or local save is separate.
- **No server, background worker, ATHENA production code modification, or automatic collector is deployed.**

## Pythonista limitation
A static GitHub Pages site cannot wake Pythonista or read its private SQLite file. A server can serve a snapshot only after Pythonista explicitly exports and securely uploads it. Building that upload path requires choosing an authenticated private hosting provider and a scoped authorization mechanism. Do not put evidence JSON or API tokens in the public website repository.

## Difference report
Website v0.4 → v0.5: added manual HTTPS refresh controls, bearer-token-in-memory, CORS fetch, strict response schema, bounded request and offline/audit guard. Unchanged: production ATHENA v0.36, HORD, Ledger, no automatic trading, no background tasks. Pending: provision backend, authenticate, validate end-to-end, test malformed/stale/replayed snapshots and security.