# ATHENA 0.36.0 → Decision Review (explicit offline bridge)

Source inspected: `celosmj-stack/ATHENA`, branch `release/v0.36.0`, especially `athena/storage.py`, `athena/quality.py`, `run_evidence.py`, and `run_research.py`.

## Status
The bridge script is committed in this website repository, **not installed in Pythonista**. The site already accepts its `candles` and `issues` JSON arrays via Choose File. This is **manual, read-only file transfer**, not continuous synchronization or live site access to Pythonista.

## Use
1. In Pythonista, place `bridge/export_athena_036.py` beside the installed v0.36.0 `athena` package (or otherwise make the package importable).
2. Run it explicitly, entering a new JSON export path in your Documents directory. It refuses overwriting existing exports.
3. Move the JSON through iOS Files to your device browser; open the public Decision Review website and use Choose File.
4. Check the Evidence tab and Validation tab. Export a backup of browser review records. Browser local storage is device-specific.

## Guarantees and limitations
- No automatic orders, governance mutations, network calls, background jobs, or database writes on startup.
- SQLite opened with `mode=ro&immutable=1` and the exporter only reads existing completed 1D/1H/15m candles as of its cutoff.
- **Important:** SQLite immutable mode does not observe concurrent WAL changes reliably. Close ATHENA and ensure a checkpointed database before export; otherwise the export can be stale or incomplete. This needs a dedicated acceptance test on the user's Pythonista installation.
- The latest eligible revision comes from `storage.load_candles` and retains quality reason, source, known-at, validation ID and revision ID.
- Last 120 completed candles per market/frame exported; incremental history in ATHENA remains owned by ATHENA. Website imports merge by key; repeated imports of non-candle arrays may duplicate validation items.
- Research, audit, replay and HORD records are **not** extracted yet. Empty arrays mean not exported, **not zero evidence**. Historical 1m stays in ATHENA; no routine 1m export.
- Site data is **not** published to GitHub. Do not commit evidence JSON to the public repository.
- No Pythonista execution or end-to-end integration test has been run. The bridge must be validated against the actual installed database and website before declaring it connected.

## Difference report
New file: `bridge/export_athena_036.py`. No ATHENA production source changes. No changes to HORD, ledger, entry gates or governance. Pending: test with Pythonista, improve duplicate handling and provenance UI, add independently validated read-only research/audit/replay adapters.
