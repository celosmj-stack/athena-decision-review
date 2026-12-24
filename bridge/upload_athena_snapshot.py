"""Explicit ATHENA snapshot upload from Pythonista. No startup network or DB writes.
Requires an existing JSON export from export_athena_036.py.
Never paste credentials into source code or GitHub.
"""
import console
import json
import ssl
import urllib.error
import urllib.request
from pathlib import Path

ENDPOINT = "https://athena-evidence-bridge.celosmj.workers.dev/evidence"
MAX_BYTES = 8_000_000
PANEL = set(("BTC-USD ETH-USD SOL-USD ENA-USD USELESS-USD VVV-USD "
             "WLD-USD ONDO-USD AERO-USD CGLD-USD ALGO-USD SUI-USD "
             "NEAR-USD TAO-USD SKY-USD XLM-USD").split())
FRAMES = {"1D", "1H", "15m"}

def prepare(path):
    file = Path(path).expanduser()
    if not file.is_file():
        raise FileNotFoundError("Export file not found: " + str(file))
    if file.stat().st_size > MAX_BYTES:
        raise ValueError("Export exceeds 8 MB server upload limit")
    raw = file.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if data.get("schema") != "athena-site-bridge-0.2":
        raise ValueError("Wrong bridge schema; use v0.36 exporter")
    if not isinstance(data.get("candles"), list) or not data["candles"]:
        raise ValueError("No candle records")
    for c in data["candles"]:
        if c.get("market") not in PANEL or c.get("timeframe") not in FRAMES:
            raise ValueError("Unsupported market or timeframe")
    return raw, data

def main():
    print("ATHENA · explicit secure upload · NO ORDERS")
    path = input("Existing export path: ").strip()
    raw, data = prepare(path)
    print("Export:", data.get("exported_at", "UNKNOWN"))
    print("Candles:", len(data["candles"]), "Bytes:", len(raw))
    print("This sends the entire selected snapshot to private Cloudflare KV.")
    if input("Type UPLOAD to authorize one network request: ").strip() != "UPLOAD":
        print("Cancelled. No network request.")
        return
    try:
        token = console.password_alert(
            "ATHENA secure upload",
            "Paste the NEW rotated UPLOAD_TOKEN. It will not be printed.",
            "Continue"
        ).strip()
    except KeyboardInterrupt:
        print("Cancelled. No network request.")
        return
    if len(token) < 32:
        print("Cancelled: token too short.")
        return
    request = urllib.request.Request(
        ENDPOINT, data=raw, method="PUT",
        headers={"Authorization": "Bearer " + token,
                 "Content-Type": "application/json",
                 "Accept": "application/json",
                 "User-Agent": "ATHENA-EvidenceBridge/0.2 (Pythonista; explicit-user-upload)"})
    del token
    try:
        with urllib.request.urlopen(request, timeout=25, context=ssl.create_default_context()) as response:
            body = response.read(4096).decode("utf-8", errors="replace")
            print("HTTP:", response.status)
            print("Response:", body)
    except urllib.error.HTTPError as error:
        body = error.read(4096).decode("utf-8", errors="replace")
        print("HTTP:", error.code)
        print("Response:", body)
        print("No success recorded.")
    except Exception as error:
        print("Upload failed:", type(error).__name__)
        print("No success recorded.")

if __name__ == "__main__":
    main()
