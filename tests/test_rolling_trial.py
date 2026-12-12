import unittest
from unittest.mock import patch
import pandas as pd
from src.rolling_trial import OUT, alert, select, tune
from src.october_holdout import load_lock


class RollingTests(unittest.TestCase):
    def test_cutoff_applied_before_features(self):
        raw = pd.DataFrame({"reported_date":pd.to_datetime(["2026-09-30","2026-10-01"])})
        with patch("src.rolling_trial.design", side_effect=StopIteration) as design:
            with self.assertRaises(StopIteration):
                select(raw,[6,7,8,9])
            self.assertEqual(design.call_args.args[0].reported_date.tolist(), [pd.Timestamp("2026-09-30")])

    def test_precision_constraint(self):
        x = pd.DataFrame({"y":[0,0,4,5],"classifier":[.1,.2,.4,.8]})
        _, t = tune(x,"classifier")
        self.assertTrue(.2 < t <= .4)
        self.assertEqual(alert(x.y,x.classifier>=t)["tp"],2)

    def test_lock_matches_validation(self):
        lock = load_lock()
        scores = pd.read_csv(OUT/"validation.csv")
        self.assertEqual(sorted(scores.month.unique()), [6,7,8,9])
        means = scores.groupby("model").rmse.mean()
        self.assertEqual(lock["winner"],means.loc[list(lock["candidates"])].idxmin())
        curves = pd.read_csv(OUT/"thresholds.csv")
        for model,t in lock["thresholds"].items():
            options = curves[(curves.model==model)&(curves.precision>=.65)]
            self.assertAlmostEqual(options.loc[options.threshold==t,"f2"].item(),options.f2.max())

    def test_paired_october(self):
        reg = pd.read_csv(OUT/"regression.csv")
        pair = reg[(reg["sample"]=="paired") & reg.model.isin(["old","new"])]
        self.assertEqual(len(pair),2)
        for key in ["observed","devices","dates","rows","busy"]:
            self.assertEqual(pair[key].nunique(),1)
        alerts = pd.read_csv(OUT/"alerts.csv")
        self.assertTrue((alerts.tp+alerts.fn==pair.busy.iloc[0]).all())
        self.assertTrue((alerts.tp+alerts.fn+alerts.fp+alerts.tn==pair.rows.iloc[0]).all())
