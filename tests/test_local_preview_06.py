"""Static safety contract for local-only v0.6 research/audit preview."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "research-audit-preview-06.html").read_text(encoding="utf-8")

class LocalPreviewContract(unittest.TestCase):
    def test_schema_and_governance(self):
        for token in ("athena-research-audit-0.6-candidate",
                      "REVIEW_ONLY_NO_TRADING", "AWAITING_REVIEW",
                      "PASS_WITH_GAPS", "8000000"):
            self.assertIn(token, HTML)
    def test_no_network_or_storage_apis(self):
        for token in ("fetch(", "XMLHttpRequest", "sendBeacon(", "localStorage",
                      "sessionStorage", "indexedDB", "WebSocket(", "eval("):
            self.assertNotIn(token, HTML)
    def test_no_sensitive_fields_rendered(self):
        self.assertIn("integerSummary(s.gaps||{})", HTML)
        self.assertIn("integerSummary(s.defects||{})", HTML)
        self.assertNotIn("r.value", HTML)
        self.assertNotIn("r.provider", HTML)
        self.assertNotIn("r.feed", HTML)

if __name__ == "__main__":
    unittest.main()
