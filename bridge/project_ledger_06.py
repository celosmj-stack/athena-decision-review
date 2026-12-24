"""Read-only ATHENA Ledger projection for Decision Review v0.6 development.

Produces a separate, redacted JSON sidecar. Does not alter existing v0.2 bridge
payload or upload it. No network, trading, startup writes, or production mutation.
Only explicitly run this file after reviewing its destination.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

STATES = {"H": "Hold", "O": "Observation", "R": "Release", "D": "Deploy"}
LEVELS = {"L0", "L1", "L2", "L3"}
PANEL = set(("BTC-USD ETH-USD SOL-USD ENA-USD USELESS-USD VVV-USD "
             "WLD-USD ONDO-USD AERO-USD CGLD-USD ALGO-USD SUI-USD "
             "NEAR-USD TAO-USD SKY-USD XLM-USD").split())

def utc(epoch):
    return datetime.fromtimestamp(float(epoch), timezone.utc).isoformat().replace("+00:00", "Z")

def project_batch(batch):
    """Project verified Ledger batch; fail closed on missing/ambiguous evidence."""
    data = batch["data"]
    if data.get("kind") != "POLICY_PREVIEW" or data.get("format") != "athena-ledger-v1":
        raise ValueError("Unsupported Ledger capture")
    if data.get("origin", {}).get("app_version") is None:
        raise ValueError("Missing source version")
    if not isinstance(data.get("decisions"), dict) or not isinstance(data.get("grades"), dict):
        raise ValueError("Missing decision or grade envelope")
    if not set(("86400", "3600")).issubset(data["grades"]):
        raise ValueError("Missing daily/hourly evidence")
    out = []
    for market, decision in sorted(data["decisions"].items()):
        pair = market.removeprefix("coinbase:spot:")
        if pair not in PANEL or market != "coinbase:spot:" + pair:
            continue
        if decision.get("state") not in STATES or decision.get("execution_authority") is not False:
            raise ValueError("Invalid HORD or execution authority")
        grades = {}
        for frame, label in (("86400", "daily"), ("3600", "hourly")):
            grade = data["grades"][frame].get(market)
            if not isinstance(grade, dict) or grade.get("level") not in LEVELS:
                raise ValueError("Missing/invalid " + label + " grade")
            grades[label] = {
                "level": grade["level"],
                "direction": grade.get("direction"),
            }
        out.append({
            "market": pair,
            "state": decision["state"],
            "hord": STATES[decision["state"]],
            "daily": grades["daily"],
            "hourly": grades["hourly"],
            "stage": decision.get("stage"),
            "execution_authority": False,
            "kind": "POLICY_PREVIEW",
            "as_of": utc(batch["as_of"]),
            "recorded_at": utc(batch["recorded_at"]),
            "batch_id": batch["batch_id"],
            "scope_id": batch["scope_id"],
            "origin_id": batch["origin_id"],
            "source_version": data["origin"]["app_version"],
            "hord_policy": data["origin"].get("hord_policy"),
            "evidence_policy": data["origin"].get("evidence_policy"),
        })
    return out

def export_ledger(path, limit=10):
    """Use ATHENA's native readonly Ledger verifier; write only new sidecar."""
    from athena import config, ledger
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be 1..100")
    db = ledger.open_database(config.paths().ledger, readonly=True)
    try:
        check = ledger.audit(db)
        if not check.get("ok"):
            raise ValueError("Ledger audit failed; export withheld")
        batches = ledger.recent(db, limit=limit)
        rows = [r for b in batches for r in project_batch(b)]
    finally:
        db.close()
    doc = {
        "schema": "athena-ledger-projection-0.6-candidate",
        "source": "ATHENA verified Ledger, read-only",
        "source_audit": "PASS",
        "records": rows,
    }
    target = Path(path).expanduser()
    if target.exists():
        raise FileExistsError("Refusing overwrite")
    payload = json.dumps(doc, indent=2, allow_nan=False).encode("utf-8")
    if len(payload) > 8_000_000:
        raise ValueError("Projection exceeds 8 MB")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as f:
        f.write(payload)
    return len(rows)

if __name__ == "__main__":
    print("ATHENA v0.6 | READ-ONLY LEDGER PROJECTION | NO ORDERS")
    destination = input("NEW sidecar JSON path (must not exist): ").strip()
    if not destination:
        raise SystemExit("Cancelled")
    print("Projected records:", export_ledger(destination))
    print("Not uploaded. Not production-certified. No database writes.")
