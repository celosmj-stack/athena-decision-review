# ATHENA Decision Review v0.7 — migration baseline

Branch created from v0.6 commit `9ba517e1e127cdd9da8c816a5158850302800f11`.
All tracked source, tests, and history at that commit are retained unchanged.

## Verified to date
- GitHub fixture CI passed for the source commit.
- Standalone Pythonista fabricated-fixture suite: 15 tests passed, as reported by user.

## Not yet accepted
- Native Pythonista read-only research/audit export (interactive prompt blocked completion).
- End-to-end browser sidecar import and source privacy review.
- Production deployment or certification.

## v0.7 next gates
1. Replace interactive export prompt with explicit, unique local output path and clear progress/failure reporting.
2. Validate native ATHENA package discovery and read-only SQLite snapshot behavior on Pythonista.
3. Verify chronology, native provider configuration, history counts and matching audit cutoff with fabricated fixtures and local read-only integration.
4. Validate offline browser import, privacy minimization and ledger semantics.
5. Keep HORD, L0, separate daily/hourly evidence, 65% coverage threshold, entry/venue gates and manual benchmark approval unchanged.

No credentials, private evidence, uploads, trading, or automatic execution. This file is a migration record, not certification.
