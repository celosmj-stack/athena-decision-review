"""ATHENA v0.6 offline, allowlisted preview from an already-verified Ledger projection.

Never opens ATHENA databases, performs network I/O, or uploads evidence.
The returned preview is for local privacy review ONLY; not approved for remote upload.
"""
import math
from datetime import datetime, timezone

SCHEMA = "athena-minimized-review-0.6-design"
LEVELS = frozenset(("L0", "L1", "L2", "L3"))
STATES = frozenset(("H", "O", "R", "D"))
# Source: ATHENA release/v0.36.0 athena/evidence.py grade() emits UNDETERMINED for L0.\nDIRECTIONS = frozenset(("BULLISH", "BEARISH", "CONFLICTED", "UNDETERMINED"))
MARKETS = frozenset(("BTC-USD ETH-USD SOL-USD ENA-USD USELESS-USD VVV-USD "
                     "WLD-USD ONDO-USD AERO-USD CGLD-USD ALGO-USD SUI-USD "
                     "NEAR-USD TAO-USD SKY-USD XLM-USD").split())
RECORD_KEYS = frozenset(("market", "state", "hord", "daily", "hourly", "stage",
                         "execution_authority", "kind", "as_of", "recorded_at",
                         "batch_id", "scope_id", "origin_id", "source_version",
                         "hord_policy", "evidence_policy"))
ROOT_KEYS = frozenset(("schema", "source", "source_audit", "disclosure", "records"))

def _timestamp(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("Timestamp must be UTC Z string")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Invalid timestamp") from exc
    if dt.utcoffset() != timezone.utc.utcoffset(dt):
        raise ValueError("Timestamp must be UTC")
    return dt

def _text(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 80:
        raise ValueError("Invalid provenance text")
    if any(ord(c) < 32 or ord(c) > 126 for c in value):
        raise ValueError("Invalid provenance characters")
    return value

def minimize_projection(source):
    if not isinstance(source, dict) or set(source) != ROOT_KEYS:
        raise ValueError("Unexpected projection envelope")
    if (source["schema"] != "athena-ledger-projection-0.6-candidate"
            or source["source_audit"] != "PASS"
            or source["disclosure"] != "REVIEW_ONLY_NO_TRADING"
            or not isinstance(source["records"], list)
            or len(source["records"]) > 100):
        raise ValueError("Unverified source")
    result = []
    for row in source["records"]:
        if not isinstance(row, dict) or set(row) != RECORD_KEYS:
            raise ValueError("Unknown or missing Ledger field")
        if (row["market"] not in MARKETS or row["state"] not in STATES
                or row["kind"] != "POLICY_PREVIEW"
                or row["execution_authority"] is not False):
            raise ValueError("Invalid governance record")
        if row["hord"] != {"H":"Hold","O":"Observation","R":"Release","D":"Deploy"}[row["state"]]:
            raise ValueError("HORD label mismatch")
        grades = {}
        for frame in ("daily", "hourly"):
            grade = row[frame]
            if not isinstance(grade, dict) or set(grade) != {"level", "direction"}:
                raise ValueError("Invalid evidence grade")
            if grade["level"] not in LEVELS or grade["direction"] not in DIRECTIONS:
                raise ValueError("Unsupported evidence grade")
            grades[frame] = {"level": grade["level"], "direction": grade["direction"]}
        as_of = _timestamp(row["as_of"])
        recorded = _timestamp(row["recorded_at"])
        if as_of > recorded:
            raise ValueError("Future-known decision")
        for field in ("batch_id", "scope_id", "origin_id"):
            _text(row[field])  # required in verified source, NEVER exported
        result.append({
            "market": row["market"], "state": row["state"],
            "daily": grades["daily"], "hourly": grades["hourly"],
            "as_of": row["as_of"], "recorded_at": row["recorded_at"],
            "source_version": _text(row["source_version"]),
            "hord_policy": _text(row["hord_policy"]),
            "evidence_policy": _text(row["evidence_policy"]),
            "execution_authority": False,
        })
    return {"schema": SCHEMA, "disclosure": "REVIEW_ONLY_NO_TRADING",
            "source_audit": "PASS", "execution_authority": False,
            "records": result}
