import unittest
import numpy as np
from model.train import synthetic_data
from model.research import supervised, partitions, benchmark, residual_radius, climate_summary, HORIZONS
class ResearchTests(unittest.TestCase):
    def test_horizon_alignment(self):
        d=synthetic_data(900)
        for h in HORIZONS:
            f=supervised(d,h)
            self.assertAlmostEqual(f.iloc[0].target,d.iloc[72+h].temperature_c)
            self.assertAlmostEqual(f.iloc[0].seasonal,d.iloc[72-24+h].temperature_c)
            self.assertAlmostEqual(f.iloc[0].current,d.iloc[72].temperature_c)
            self.assertAlmostEqual(f.iloc[0].mean_24,d.iloc[49:73].temperature_c.mean())
    def test_purged_partitions(self):
        for h in HORIZONS:
            a,b,c=partitions(supervised(synthetic_data(900),h))
            self.assertLess(a.target_time.max(),b.timestamp.min())
            self.assertLess(b.target_time.max(),c.timestamp.min())
    def test_interval_quantile(self):
        self.assertEqual(residual_radius([0,1,2,3],[0,0,0,0]),3)
    def test_monthly_counts(self):
        self.assertEqual(sum(r["count"] for r in climate_summary(synthetic_data(900))),900)
    def test_benchmark(self):
        report=benchmark(synthetic_data(24*35))
        self.assertEqual(set(report["horizons"]),{"1","6","24"})
        for result in report["horizons"].values():
            self.assertEqual(len(result["models"]),4)
            self.assertEqual(result["selected_model"],min(result["models"],key=lambda k:result["models"][k]["validation"]["mae_c"]))
            for m in result["models"].values():
                self.assertTrue(np.isfinite(m["test"]["mae_c"]))
                self.assertTrue(0<=m["test_coverage_pct"]<=100)
            for r in result["sample"]:
                self.assertLessEqual(r["lower"],r[result["selected_model"]])
                self.assertGreaterEqual(r["upper"],r[result["selected_model"]])
if __name__=="__main__":unittest.main()
