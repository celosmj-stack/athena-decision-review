"""ATHENA v0.36 read-only evidence bridge.
Run explicitly in Pythonista from the ATHENA release directory.
Creates an export file ONLY at a user-specified destination.
Does not modify the ATHENA database or governance.
"""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from athena import config, storage

PANEL = ("BTC-USD ETH-USD SOL-USD ENA-USD USELESS-USD VVV-USD "
         "WLD-USD ONDO-USD AERO-USD CGLD-USD ALGO-USD SUI-USD "
         "NEAR-USD TAO-USD SKY-USD XLM-USD").split()
FRAMES = {"1D": 86400, "1H": 3600, "15m": 900}
LIMIT_PER_FRAME = 120

def iso(seconds):
    return datetime.fromtimestamp(float(seconds), timezone.utc).isoformat().replace("+00:00", "Z")

def export(path, pairs=PANEL, cutoff=None):
    """Read existing completed candles as-of UTC; no refresh or network calls."""
    source = config.paths().market
    if not Path(source).is_file():
        raise FileNotFoundError("ATHENA market database unavailable: " + str(source))
    if cutoff is None:
        cutoff = datetime.now(timezone.utc).timestamp()
    result = {"schema": "athena-site-bridge-0.2", "source": "ATHENA 0.36.0",
              "exported_at": iso(cutoff), "candles": [], "research": [],
              "reviews": [], "audits": [], "replays": [], "issues": [],
              "legacy1m": [], "revisions": []}
    # SQLite immutable URI: no journal creation, migration, or database write.
    uri = Path(source).resolve().as_uri() + "?mode=ro&immutable=1"
    db = sqlite3.connect(uri, uri=True)
    try:
        db.execute("BEGIN")
        for pair in pairs:
            if pair not in PANEL:
                raise ValueError("Market outside selected panel: " + pair)
            for label, seconds in FRAMES.items():
                market_id = "coinbase:spot:" + pair
                rows = storage.load_candles(db, market_id, seconds, cutoff)
                if not rows:
                    result["issues"].append({
                        "id": "MISSING:" + pair + ":" + label, "market": pair,
                        "timeframe": label, "status": "OPEN",
                        "reason": "INSUFFICIENT_HISTORY",
                        "details": "No eligible completed stored candles as-of cutoff",
                        "timestamp": iso(cutoff)})
                for r in rows[-LIMIT_PER_FRAME:]:
                    data = r["data"]
                    # ATHENA rows are [open epoch, low, high, open, close, volume]
                    # Verify source schema before mapping; never infer values.
                    if len(data) != 6:
                        result["issues"].append({
                            "id": "ROW_SHAPE:" + pair + ":" + label + ":" + str(data[0]),
                            "market": pair, "timeframe": label, "status": "OPEN",
                            "reason": "UNAVAILABLE", "details": "Unsupported candle row shape",
                            "timestamp": iso(cutoff)})
                        continue
                    result["candles"].append({
                        "market": pair, "timeframe": label, "timestamp": iso(data[0]),
                        "low": data[1], "high": data[2], "open": data[3],
                        "close": data[4], "volume": data[5],
                        "status": r["status"], "reason": r.get("quality_reason") or "",
                        "source": r.get("source"), "known_at": iso(r["known_at"]),
                        "revision_id": r["revision_id"],
                        "validation_id": r["validation_id"],
                        "batch_status": r["batch_status"]})
    finally:
        db.close()
    target = Path(path).expanduser()
    if target.exists():
        raise FileExistsError("Refusing to overwrite existing export: " + str(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    return len(result["candles"]), len(result["issues"]), target

if __name__ == "__main__":
    destination = input("New export JSON path (must not exist): ").strip()
    if not destination:
        raise SystemExit("Cancelled")
    count, gaps, output = export(destination)
    print("Exported", count, "candles;", gaps, "missing-frame items")
    print("File:", output)
    print("No ATHENA database writes; no network calls; no trading.")
