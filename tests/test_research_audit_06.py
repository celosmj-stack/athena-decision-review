import unittest
from bridge.project_research_audit_06 import project_research, project_audit

class ResearchAuditTests(unittest.TestCase):
    def test_missing_research_is_not_zero(self):
        item = {"prior_dates":0,"need":30,"market":"coinbase:spot:SOL-USD","metric":"fees30","provider":"DefiLlama","feed":"llama:solana:fees","status":"NOT_FETCHED","reason":"no saved pull","reading":None,"usable":False}
        row=project_research([item],1798000000)[0]
        self.assertIsNone(row["value"])
        self.assertFalse(row["usable"])

    def test_future_known_rejected(self):
        item={"prior_dates":0,"need":30,"market":"coinbase:spot:SOL-USD","metric":"tvl","provider":"DefiLlama","feed":"a","status":"SUCCESS","reading":{"known_at":1798000001,"value":12},"usable":True}
        with self.assertRaises(ValueError):
            project_research([item],1798000000)

    def test_private_reading_detail_not_exported(self):
        item={"prior_dates":0,"need":30,"market":"coinbase:spot:SOL-USD","metric":"tvl","provider":"DefiLlama","feed":"a","status":"SUCCESS","reading":{"known_at":1797999999,"value":12,"detail":"SECRET_TEST_MARKER"},"usable":True}
        self.assertNotIn("SECRET_TEST_MARKER",repr(project_research([item],1798000000)))

    def test_audit_redacts_examples(self):
        result={"mode":"full","as_of":1798000000,"status":"PASS_WITH_GAPS","sections":[{"name":"Market storage","status":"PASS_WITH_GAPS","defects":{},"gaps":{"STALE":2},"counts":{"candles":4},"examples":[{"location":"SECRET_TEST_MARKER"}],"details":{"private":"SECRET_TEST_MARKER"}}]}
        projected=project_audit(result)
        self.assertNotIn("SECRET_TEST_MARKER",repr(projected))
        self.assertEqual(projected["status"],"PASS_WITH_GAPS")

    def test_nonfull_audit_rejected(self):
        with self.assertRaises(ValueError):
            project_audit({"mode":"freshness","as_of":1798000000,"status":"PASS","sections":[]})


    def fixture(self, **updates):
        row = {"market":"coinbase:spot:SOL-USD","metric":"chain_tvl","provider":"DefiLlama",
               "feed":"llama:solana:chain_tvl","status":"SUCCESS","reason":"",
               "reading":{"known_at":1797984000,"date_at":1797897600,"kind":"DAILY","value":12,"unit":"USD"},
               "usable":True,"prior_dates":30,"need":30,"history":"HISTORY_READY_FOR_REVIEW"}
        row.update(updates)
        return row

    def test_history_counts_and_date_at(self):
        row = project_research([self.fixture()], 1798000000)[0]
        self.assertEqual((row["prior_dates"],row["need"]),(30,30))
        self.assertIsNotNone(row["date_at"])

    def test_insufficient_history(self):
        row=project_research([self.fixture(prior_dates=4,history="INSUFFICIENT_DATED_HISTORY")],1798000000)[0]
        self.assertEqual(row["prior_dates"],4)
        self.assertEqual(row["history"],"INSUFFICIENT_DATED_HISTORY")

    def test_missing_not_zero_and_unconfigured(self):
        row=project_research([self.fixture(status="NOT_CONFIGURED",reading=None,usable=False,prior_dates=0)],1798000000)[0]
        self.assertIsNone(row["value"])
        self.assertIsNone(row["date_at"])
        self.assertEqual(row["status"],"NOT_CONFIGURED")

    def test_access_denied(self):
        row=project_research([self.fixture(status="ACCESS_DENIED",reading=None,usable=False)],1798000000)[0]
        self.assertEqual(row["status"],"ACCESS_DENIED")

    def test_chronology_rejects_date_after_known(self):
        with self.assertRaises(ValueError):
            project_research([self.fixture(reading={"known_at":1797897600,"date_at":1797984000,"kind":"DAILY","value":12})],1798000000)

    def test_daily_date_alignment(self):
        with self.assertRaises(ValueError):
            project_research([self.fixture(reading={"known_at":1797984000,"date_at":1797897601,"kind":"DAILY","value":12})],1798000000)

    def test_cutoff_mismatch(self):
        audit={"mode":"full","as_of":1798000001,"status":"PASS","sections":[]}
        with self.assertRaises(ValueError):
            project_audit(audit,1798000000)

    def test_matching_cutoff(self):
        audit={"mode":"full","as_of":1798000000,"status":"PASS","sections":[]}
        self.assertEqual(project_audit(audit,1798000000)["mode"],"full")

    def test_manual_benchmark_never_promoted(self):
        row=project_research([self.fixture(benchmark="APPROVED")],1798000000)[0]
        self.assertEqual(row["benchmark"],"AWAITING_REVIEW")

    def test_missing_counts_rejected(self):
        with self.assertRaises(ValueError):
            project_research([self.fixture(need=None)],1798000000)

    def test_no_execution_fields(self):
        row=project_research([self.fixture()],1798000000)[0]
        for key in ("hord","execution_authority","coverage","entry_gate","L0"):
            self.assertNotIn(key,row)

if __name__=="__main__":
    unittest.main()
