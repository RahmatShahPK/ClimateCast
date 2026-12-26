import unittest
import numpy as np
import pandas as pd
from model.train import synthetic_data,prepare,evaluate
class ForecastTest(unittest.TestCase):
    def test_target_alignment(self):
        d=synthetic_data(300)
        f=prepare(d)
        self.assertAlmostEqual(f.iloc[0].target,d.iloc[25].temperature_c)
        self.assertAlmostEqual(f.iloc[0].lag_24,d.iloc[0].temperature_c)
        self.assertEqual(f.iloc[0].target_time,d.iloc[25].timestamp)
    def test_duplicate_and_gap(self):
        d=synthetic_data(300)
        with self.assertRaises(ValueError):prepare(pd.concat([d,d.iloc[:1]]))
        with self.assertRaises(ValueError):prepare(d.drop(index=50))
    def test_invalid_value(self):
        d=synthetic_data(300);d.loc[1,"temperature_c"]=np.nan
        with self.assertRaises(ValueError):prepare(d)
    def test_chronological_and_finite(self):
        a=evaluate(synthetic_data(1200))
        self.assertLess(a["train_end"],a["test_start"])
        self.assertGreater(a["test_rows"],0)
        self.assertTrue(np.isfinite(a["model"]["mae_c"]))
        self.assertEqual(len(a["sample"]),72)
    def test_repeatable(self):
        self.assertEqual(evaluate(synthetic_data(500)),evaluate(synthetic_data(500)))
if __name__=="__main__":unittest.main()

class ArchiveTest(unittest.TestCase):
    def test_sqlite_upsert(self):
        import tempfile
        from pathlib import Path
        from model.archive import store_rows
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"weather.sqlite"
            store_rows(db,"city",[("2025-01-01T00:00",10.0)])
            result=store_rows(db,"city",[("2025-01-01T00:00",11.0),("2025-01-01T01:00",12.0)])
            self.assertEqual(result,[("2025-01-01T00:00",11.0),("2025-01-01T01:00",12.0)])
