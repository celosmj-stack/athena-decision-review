import unittest
from bridge.project_research_audit_06 import project_research, project_audit

class ResearchAuditTests(unittest.TestCase):
    def test_missing_research_is_not_zero(self):
        item = {"market":"coinbase:spot:SOL-USD","metric":"fees30","provider":"DefiLlama","feed":"llama:solana:fees","status":"NOT_FETCHED","reason":"no saved pull","reading":None,"usable":False}
        row=project_research([item],1798000000)[0]
        self.assertIsNone(row["value"])
        self.assertFalse(row["usable"])

    def test_future_known_rejected(self):
        item={"market":"coinbase:spot:SOL-USD","metric":"tvl","provider":"DefiLlama","feed":"a","status":"SUCCESS","reading":{"known_at":1798000001,"value":12},"usable":True}
        with self.assertRaises(ValueError):
            project_research([item],1798000000)

    def test_private_reading_detail_not_exported(self):
        item={"market":"coinbase:spot:SOL-USD","metric":"tvl","provider":"DefiLlama","feed":"a","status":"SUCCESS","reading":{"known_at":1797999999,"value":12,"detail":"SECRET_TEST_MARKER"},"usable":True}
        self.assertNotIn("SECRET_TEST_MARKER",repr(project_research([item],1798000000)))

    def test_audit_redacts_examples(self):
        result={"mode":"full","as_of":1798000000,"status":"PASS_WITH_GAPS","sections":[{"name":"Market storage","status":"PASS_WITH_GAPS","defects":{},"gaps":{"STALE":2},"counts":{"candles":4},"examples":[{"location":"SECRET_TEST_MARKER"}],"details":{"private":"SECRET_TEST_MARKER"}}]}
        projected=project_audit(result)
        self.assertNotIn("SECRET_TEST_MARKER",repr(projected))
        self.assertEqual(projected["status"],"PASS_WITH_GAPS")

    def test_nonfull_audit_rejected(self):
        with self.assertRaises(ValueError):
            project_audit({"mode":"freshness","as_of":1798000000,"status":"PASS","sections":[]})

if __name__=="__main__":
    unittest.main()
