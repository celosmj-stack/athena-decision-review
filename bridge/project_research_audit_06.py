"""ATHENA v0.6 offline research/audit summary projection. Explicit run only.

Uses native ATHENA read-only research and audit interfaces. Outputs a separate
redacted sidecar, not the public candle bridge schema. No network or DB writes.
"""
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

def utc(value):
    return datetime.fromtimestamp(float(value), timezone.utc).isoformat().replace("+00:00", "Z")

def project_research(items, cutoff):
    rows = []
    for item in items:
        # ATHENA's inspected research source is SOL-specific.
        if item.get("market") != "coinbase:spot:SOL-USD":
            raise ValueError("Unexpected research market")
        reading = item.get("reading")
        known = reading.get("known_at") if isinstance(reading, dict) else None
        if known is not None and (not isinstance(known, (int,float)) or known > cutoff):
            raise ValueError("Future-known research reading")
        rows.append({
            "market": "SOL-USD", "metric": item["metric"],
            "provider": item["provider"], "feed": item["feed"],
            "status": item["status"], "reason": item.get("reason") or "",
            "value": reading.get("value") if isinstance(reading,dict) else None,
            "unit": reading.get("unit") if isinstance(reading,dict) else None,
            "known_at": utc(known) if known is not None else None,
            "usable": item.get("usable") is True,
            "history": item.get("history"),
            "benchmark": "AWAITING_REVIEW",
        })
    return rows

def project_audit(result):
    if result.get("mode") != "full":
        raise ValueError("Full audit required")
    sections = []
    for item in result.get("sections", []):
        sections.append({
            "name": item["name"], "status": item["status"],
            "defects": item.get("defects", {}),
            "gaps": item.get("gaps", {}),
            "counts": item.get("counts", {}),
        })
    return {
        "as_of": utc(result["as_of"]), "status": result["status"],
        "mode": "full", "sections": sections,
    }

def run(destination):
    from athena import config, research, audit
    paths = config.paths()
    cutoff = datetime.now(timezone.utc).timestamp()
    p = Path(paths.research).resolve()
    if not p.is_file():
        raise FileNotFoundError("Research database missing")
    # Open existing DB read-only. Do not call research.open_cache (creates schema).
    db = sqlite3.connect(p.as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        items = research.report(db, {}, cutoff)
    finally:
        db.close()
    result = audit.run(
        paths.root, paths.market, paths.research, paths.ledger,
        mode="full", cutoff=cutoff)
    doc = {
        "schema": "athena-research-audit-0.6-candidate",
        "source": "ATHENA native read-only research and audit",
        "research": project_research(items, cutoff),
        "audit": project_audit(result),
        "disclosure": "REVIEW_ONLY_NO_TRADING",
    }
    target = Path(destination).expanduser()
    if target.exists():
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
