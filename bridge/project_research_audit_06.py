"""ATHENA v0.6 offline research/audit summary projection. Explicit run only.

Uses native ATHENA read-only research and audit interfaces. Outputs a separate
redacted sidecar, not the public candle bridge schema. No network or DB writes.
"""
import json
import math
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

def check_epoch(value, cutoff, label):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or value > cutoff:
        raise ValueError('Invalid or future ' + label)
    return value

def utc(value):
    return datetime.fromtimestamp(float(value), timezone.utc).isoformat().replace("+00:00", "Z")

def project_research(items, cutoff):
    check_epoch(cutoff, cutoff, 'cutoff')
    rows = []
    for item in items:
        # ATHENA's inspected research source is SOL-specific.
        if item.get("market") != "coinbase:spot:SOL-USD":
            raise ValueError("Unexpected research market")
        reading = item.get("reading")
        if reading is not None and not isinstance(reading, dict):
            raise ValueError('Invalid reading')
        reading = reading or {}
        known = reading.get('known_at')
        date = reading.get('date_at')
        if known is not None:
            check_epoch(known, cutoff, 'known_at')
        if date is not None:
            check_epoch(date, cutoff, 'date_at')
            if known is None or date > known:
                raise ValueError('Research date later than knowledge timestamp')
            if reading.get('kind') == 'DAILY' and (date % 86400 != 0 or date >= int(cutoff // 86400) * 86400):
                raise ValueError('Incomplete or unaligned daily research date')
        prior, need = item.get('prior_dates'), item.get('need')
        if type(prior) is not int or prior < 0 or type(need) is not int or need < 1:
            raise ValueError('Native dated-history counts required')
        value = reading.get('value')
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
            raise ValueError('Invalid research value')
        if item.get('usable') is True and (value is None or known is None):
            raise ValueError('Usable research requires a known reading')
        rows.append({
            "market": "SOL-USD", "metric": item["metric"],
            "provider": item["provider"], "feed": item["feed"],
            "status": item["status"], "reason": item.get("reason") or "",
            "value": value,
            "unit": reading.get("unit"),
            "known_at": utc(known) if known is not None else None,
            "date_at": utc(date) if date is not None else None,
            "kind": reading.get("kind"),
            "usable": item.get("usable") is True,
            "history": item.get("history"), "prior_dates": prior, "need": need,
            "fresh": item.get("fresh") is True,
            "returned_in_latest": item.get("returned_in_latest") is True,
            "benchmark": "AWAITING_REVIEW",
        })
    return rows

def project_audit(result, cutoff=None):
    if result.get("mode") != "full":
        raise ValueError("Full audit required")
    as_of = result["as_of"]
    check_epoch(as_of, as_of, "audit as_of")
    if cutoff is not None and abs(as_of - cutoff) > 0.000001:
        raise ValueError("Research and audit cutoffs differ")
    sections = []
    for item in result.get("sections", []):
        sections.append({
            "name": item["name"], "status": item["status"],
            "defects": item.get("defects", {}),
            "gaps": item.get("gaps", {}),
            "counts": item.get("counts", {}),
        })
    return {
        "as_of": utc(as_of), "status": result["status"],
        "mode": "full", "sections": sections,
    }

def run(destination):
    from athena import config, research, audit
    paths = config.paths()
    cutoff = datetime.now(timezone.utc).timestamp()
    p = Path(paths.research).resolve()
    if not p.is_file():
        raise FileNotFoundError("Research database missing")
    # Native configuration controls feed availability; never serialize secrets.
    provider_config = research.configuration()
    # Open existing DB read-only. Do not call research.open_cache (creates schema).
    db = sqlite3.connect(p.as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        items = research.report(db, provider_config, cutoff)
    finally:
        db.close()
    result = audit.run(
        paths.root, paths.market, paths.research, paths.ledger,
        mode="full", cutoff=cutoff)
    doc = {
        "schema": "athena-research-audit-0.6-candidate",
        "source": "ATHENA native read-only research and audit",
        "research": project_research(items, cutoff),
        "audit": project_audit(result, cutoff),
        "disclosure": "REVIEW_ONLY_NO_TRADING",
    }
    target = Path(destination).expanduser()
    if target.exists() or target.is_symlink():
        raise FileExistsError("Refusing overwrite")
    payload = json.dumps(doc, indent=2, allow_nan=False).encode("utf-8")
    if len(payload) > 8_000_000:
        raise ValueError("Sidecar exceeds 8 MB")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as f:
        f.write(payload)
    return len(doc["research"]), len(doc["audit"]["sections"]), doc["audit"]["status"]

if __name__ == "__main__":
    print("ATHENA v0.6 | RESEARCH + AUDIT | READ ONLY | NO ORDERS")
    path = input("NEW sidecar JSON path: ").strip()
    if not path:
        raise SystemExit("Cancelled")
    n, sections, status = run(path)
    print("Research rows:", n)
    print("Audit sections:", sections)
    print("Audit status:", status)
    print("No network, database writes or upload.")
