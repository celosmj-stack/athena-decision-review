"""ATHENA v0.6 candidate: offline, explicit, source-backed record enrichment.

Input 1: existing v0.36 evidence export (read-only).
Input 2: manually prepared, verified ATHENA source-record bundle (read-only).
Output: new JSON file, never overwrite. No database, network or trading access.

This tool does NOT infer governance from candles or calculate HORD.
It only transfers records with explicit provenance and validates required fields.
"""
import json
from pathlib import Path
from datetime import datetime, timezone

COLLECTIONS = {
    "research": ("market", "timeframe", "metric", "value", "status", "reason", "timestamp"),
    "reviews": ("market", "hord", "level", "rationale", "timestamp"),
    "audits": ("market", "check", "result", "reason", "timestamp"),
    "replays": ("market", "timestamp", "hord", "level", "technical", "outcome", "reason"),
    "issues": ("id", "market", "timeframe", "status", "reason", "details", "timestamp"),
}
PANEL = set(("BTC-USD ETH-USD SOL-USD ENA-USD USELESS-USD VVV-USD "
             "WLD-USD ONDO-USD AERO-USD CGLD-USD ALGO-USD SUI-USD "
             "NEAR-USD TAO-USD SKY-USD XLM-USD").split())
FRAMES = {"1D", "1H", "15m"}
HORD = {"Hold", "Observation", "Release", "Deploy"}
LEVELS = {"L1", "L2", "L3"}

def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def verify_record(kind, record):
    if not isinstance(record, dict):
        raise ValueError(kind + ": record must be an object")
    missing = [key for key in COLLECTIONS[kind] if key not in record or record[key] is None]
    if missing:
        raise ValueError(kind + ": missing " + ", ".join(missing))
    if record["market"] not in PANEL:
        raise ValueError(kind + ": market outside selected panel")
    if "timeframe" in record and record["timeframe"] not in FRAMES:
        raise ValueError(kind + ": invalid timeframe")
    if "hord" in record and record["hord"] not in HORD:
        raise ValueError(kind + ": invalid HORD")
    if "level" in record and record["level"] not in LEVELS:
        raise ValueError(kind + ": invalid evidence level")
    if "timestamp" in record:
        ts = record["timestamp"]
        if not isinstance(ts, str) or not ts.endswith("Z"):
            raise ValueError(kind + ": timestamp must be UTC ISO8601 ending Z")
        try:
            datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(kind + ": invalid timestamp")
    # Provenance is mandatory for imported governance and analytical records.
    # Source identity is not a claim of verification: it must be checked upstream.
    for field in ("source_system", "source_record_id", "known_at"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(kind + ": missing provenance " + field)
    if not record["known_at"].endswith("Z"):
        raise ValueError(kind + ": known_at must be UTC")
    try:
        datetime.fromisoformat(record["known_at"].replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(kind + ": invalid known_at")
    if kind == "reviews" and not str(record["rationale"]).strip():
        raise ValueError(kind + ": rationale required")
    return record

def enrich(snapshot_path, source_bundle_path, output_path):
    base = read_json(snapshot_path)
    bundle = read_json(source_bundle_path)
    if base.get("schema") != "athena-site-bridge-0.2" or not isinstance(base.get("candles"), list):
        raise ValueError("Expected v0.36 candle snapshot")
    if bundle.get("schema") != "athena-reviewed-records-0.6":
        raise ValueError("Expected explicit reviewed source bundle")
    if any(base.get(k) for k in COLLECTIONS):
        raise ValueError("Base already has auxiliary records; refusing ambiguous merge")
    out = dict(base)
    seen = set()
    for kind in COLLECTIONS:
        records = bundle.get(kind, [])
        if not isinstance(records, list):
            raise ValueError(kind + " must be a list")
        checked = []
        for rec in records:
            verify_record(kind, rec)
            ident = (kind, rec["source_system"], rec["source_record_id"])
            if ident in seen:
                raise ValueError("Duplicate source record: " + repr(ident))
            seen.add(ident)
            checked.append(rec)
        out[kind] = checked
    out["bridge_enrichment"] = {
        "version": "0.6-candidate",
        "method": "explicit-source-backed-import",
        "status": "UNVERIFIED_UNTIL_SOURCE_AUDIT",
        "source_bundle": Path(source_bundle_path).name
    }
    target = Path(output_path).expanduser()
    if target.exists():
        raise FileExistsError("Refusing overwrite: " + str(target))
    payload = json.dumps(out, indent=2, allow_nan=False).encode("utf-8")
    if len(payload) > 8_000_000:
        raise ValueError("Exceeds current Worker 8 MB limit; no output written")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as f:
        f.write(payload)
    return {k: len(out[k]) for k in COLLECTIONS}

if __name__ == "__main__":
    print("ATHENA 0.6 | OFFLINE REVIEWED RECORD ENRICHMENT | NO ORDERS")
    a = input("Existing v0.36 JSON snapshot: ").strip()
    b = input("Reviewed source records JSON: ").strip()
    c = input("NEW output JSON path: ").strip()
    if not (a and b and c):
        raise SystemExit("Cancelled")
    print("Records copied:", enrich(a, b, c))
    print("No production database writes, network calls, or trading.")
