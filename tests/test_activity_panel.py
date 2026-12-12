import unittest
import pandas as pd
from src.activity_panel import activity_panel
from src.build_features import build_features


def example():
    days = pd.date_range("2026-01-25", periods=45)
    df = pd.DataFrame({"reported_date": days, "com_id": "A", "observed_session_rows": 0,
                       "coverage_status": "unknown_whole_month", "recommended_period": True,
                       "split": "train"})
    df.loc[[4, 24], "observed_session_rows"] = 2
    df.loc[7, "coverage_status"] = "known_network_gap"
    df.loc[6, "coverage_status"] = "uncertain_time_boundary"
    return df


class CoverageRules(unittest.TestCase):
    def test_cross_month_and_expiry(self):
        p = activity_panel(example(), 7)
        self.assertTrue(p.loc[:3, "sessions_target"].isna().all())
        self.assertEqual(p.loc[11, "sessions_target"], 0)
        self.assertFalse(p.loc[12, "target_valid"])
        self.assertFalse(p.loc[24, "forecast_eligible"])
        self.assertTrue(p.loc[24, "target_valid"])
        self.assertTrue(p.loc[25, "evaluation_eligible"])

    def test_masked_dates_do_not_restart_activity(self):
        df = example()
        df.loc[6:7, "observed_session_rows"] = 5
        p = activity_panel(df, 7)
        self.assertFalse(p.loc[6:7, "target_valid"].any())
        self.assertFalse(p.loc[12, "forecast_eligible"])

    def test_today_cannot_select_itself(self):
        df = example()
        a = activity_panel(df, 14)
        df.loc[24, "observed_session_rows"] = 0
        b = activity_panel(df, 14)
        self.assertEqual(a.loc[24, "forecast_eligible"], b.loc[24, "forecast_eligible"])
        self.assertNotEqual(a.loc[24, "target_valid"], b.loc[24, "target_valid"])

    def test_future_invariance(self):
        df = example()
        for window in (7, 14, 30, 60, 90):
            a = activity_panel(df.iloc[:21], window)
            b = activity_panel(df, window)
            pd.testing.assert_frame_equal(a, b.iloc[:21])
            pd.testing.assert_frame_equal(build_features(a, 30)[0], build_features(b, 30)[0].iloc[:21])

    def test_device_isolation(self):
        df = example()
        combined = pd.concat([df, df.assign(com_id="B", observed_session_rows=0)])
        p = activity_panel(combined, 30)
        self.assertFalse(p.loc[p.com_id.eq("B"), "target_valid"].any())

    def test_calendar_validation(self):
        with self.assertRaises(ValueError):
            activity_panel(example().drop(2), 7)
