import copy
import unittest
from bridge.minimize_verified_ledger_06 import minimize_projection

def fixture():
    return {"schema":"athena-ledger-projection-0.6-candidate",
            "source":"ATHENA verified Ledger, read-only",
            "source_audit":"PASS","disclosure":"REVIEW_ONLY_NO_TRADING",
            "records":[{"market":"SOL-USD","state":"O","hord":"Observation",
                        "daily":{"level":"L0","direction":"BULLISH"},
                        "hourly":{"level":"L0","direction":"UNDETERMINED"},
                        "stage":"OBSERVATION","execution_authority":False,
                        "kind":"POLICY_PREVIEW","as_of":"2026-12-20T10:00:00Z",
                        "recorded_at":"2026-12-20T10:01:00Z",
                        "batch_id":"PRIVATE-BATCH","scope_id":"PRIVATE-SCOPE",
                        "origin_id":"PRIVATE-ORIGIN","source_version":"0.36.0",
                        "hord_policy":"HORD-v1","evidence_policy":"L-v1"}]}

class MinimizerTests(unittest.TestCase):
    def test_minimizes_without_private_identifiers(self):
        source=fixture()
        result=minimize_projection(source)
        self.assertEqual(result["records"][0]["daily"]["level"],"L0")
        self.assertEqual(result["records"][0]["hourly"]["level"],"L0")\n        self.assertEqual(result["records"][0]["hourly"]["direction"],"UNDETERMINED")
        self.assertFalse(result["records"][0]["execution_authority"])
        import json
        output=json.dumps(result)
        for secret in ("PRIVATE-BATCH","PRIVATE-SCOPE","PRIVATE-ORIGIN","OBSERVATION"):
            self.assertNotIn(secret,output)
        self.assertEqual(source,fixture())

    def test_rejects_governance_and_chronology_errors(self):
        for mutate in (
            lambda x: x["records"][0].update(execution_authority=True),
            lambda x: x["records"][0].update(state="D",hord="Observation"),
            lambda x: x["records"][0].update(as_of="2026-12-21T00:00:00Z"),
            lambda x: x["records"][0]["daily"].update(level="L4"),\n            lambda x: x["records"][0]["daily"].update(direction="UNKNOWN"),
            lambda x: x["records"][0].update(account_id="private"),
            lambda x: x.update(source_audit="FAIL"),
            lambda x: x.update(records=[*x["records"]]*101),
        ):
            x=fixture()
            mutate(x)
            with self.subTest(x=x), self.assertRaises(ValueError):
                minimize_projection(x)

if __name__=="__main__":
    unittest.main()
