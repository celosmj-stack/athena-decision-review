# ATHENA Evidence Bridge — locked starter

This Cloudflare Worker is intentionally **deny-by-default**. Every request returns HTTP 403 with `status: LOCKED`. No evidence, tokens, databases, scheduled triggers, or storage are configured.

## Deploy
The existing Cloudflare Worker is `athena-evidence-bridge`. To connect it to GitHub, use Cloudflare's Workers dashboard Git integration (if offered) and select `celosmj-stack/athena-decision-review`. The Worker source is under `cloudflare/`; set its root directory to `cloudflare` when the integration supports this. If Cloudflare does not support linking the existing Worker or a subdirectory, do not overwrite another service; ask for the deployment screen and use a compatible deployment path.

Alternatively, a trusted development environment with Wrangler and Cloudflare authorization can deploy `cloudflare/wrangler.toml`. Do not commit Cloudflare credentials.

## Verify
GET `https://athena-evidence-bridge.celosmj.workers.dev/` must return HTTP 403 with `LOCKED`. Until that verification succeeds, the previously deployed Hello World may remain public. Never upload evidence to the Hello World Worker.

## Next
Provision private storage, separate upload and read credentials, strict CORS and snapshot validation, and tests before enabling the site's refresh. The site currently expects a short-lived bearer token and a GET /evidence endpoint; this starter intentionally does not implement either.

## Governance
No ATHENA production code or database writes, no background jobs, no automatic trading, no HORD changes.
