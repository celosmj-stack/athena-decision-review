"""Pure fixture checks; no ATHENA database or network needed."""
import unittest
from bridge.project_ledger_06 import project_batch

def fixture(level="L0", state="O"):
    market = "coinbase:spot:BTC-USD"
    return {
        "batch_id": "a" * 64, "scope_id": "b" * 64, "origin_id": "c" * 64,
        "as_of": 1798000000, "recorded_at": 1798000010,
        "data": {
            "kind": "POLICY_PREVIEW", "format": "athena-ledger-v1",
            "origin": {"app_version": "0.36.0", "hord_policy": "p", "evidence_policy": "e"},
            "decisions": {market: {"state": state, "execution_authority": False}},
            "grades": {
                "86400": {market: {"level": level, "direction": "BEARISH"}},
                "3600": {market: {"level": "L2", "direction": "BULLISH"}},
            },
        },
    }

class ProjectionTests(unittest.TestCase):
    def test_preserves_l0_and_separate_hourly(self):
        row = project_batch(fixture())[0]
        self.assertEqual(row["daily"]["level"], "L0")
        self.assertEqual(row["hourly"]["level"], "L2")
        self.assertEqual(row["state"], "O")
        self.assertFalse(row["execution_authority"])

    def test_does_not_promote_deploy_to_authority(self):
        row = project_batch(fixture(state="D"))[0]
        self.assertEqual(row["hord"], "Deploy")
        self.assertFalse(row["execution_authority"])

    def test_missing_grade_fails_closed(self):
        f = fixture()
        del f["data"]["grades"]["3600"]
        with self.assertRaises(ValueError):
            project_batch(f)

    def test_execution_authority_true_rejected(self):
        f = fixture()
        f["data"]["decisions"]["coinbase:spot:BTC-USD"]["execution_authority"] = True
        with self.assertRaises(ValueError):
            project_batch(f)

    def test_invalid_grade_rejected(self):
        with self.assertRaises(ValueError):
            project_batch(fixture(level="L4"))


    def test_missing_source_policy_rejected(self):
        f = fixture()
        del f["data"]["origin"]["hord_policy"]
        with self.assertRaises(ValueError):
            project_batch(f)

    def test_future_cutoff_rejected(self):
        f = fixture()
        f["recorded_at"] = f["as_of"] - 1
        with self.assertRaises(ValueError):
            project_batch(f)

    def test_nonfinite_timestamp_rejected(self):
        f = fixture()
        f["as_of"] = float("nan")
        with self.assertRaises(ValueError):
            project_batch(f)

    def test_missing_direction_rejected(self):
        f = fixture()
        f["data"]["grades"]["3600"]["coinbase:spot:BTC-USD"].pop("direction")
        with self.assertRaises(ValueError):
            project_batch(f)

    def test_no_raw_payload_leak(self):
        f = fixture()
        f["data"]["decisions"]["coinbase:spot:BTC-USD"]["private_note"] = "SECRET_TEST_MARKER"
        row = project_batch(f)[0]
        self.assertNotIn("SECRET_TEST_MARKER", repr(row))
        self.assertEqual(row["kind"], "POLICY_PREVIEW")

if __name__ == "__main__":
    unittest.main()
