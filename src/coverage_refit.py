"""Run from repo root with python -m src.coverage_refit."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import pandas as pd

from src.activity_panel import KEY, activity_panel
from src.build_features import build_features
from src.models import ridge, poisson

ROOT = Path(__file__).resolve().parents[1]
FIXED = ROOT / "src/models/lightgbm/fixed_train"
sys.path.insert(0, str(FIXED))
from evaluate_final_test import fit_lgbm_fixed_trees
from evaluation import filter_split
sys.path.pop(0)

OUT = ROOT / "reports/sensitivity"
WINDOWS = (0, 30, 7, 14, 60, 90)
MODELS = ["lightgbm_fixed", "ridge", "poisson_local90", "mean7", "lag7"]


def forecast(p):
    f, cols = build_features(p, 30)
    # Preserve the published CSV parser's float conversions, including split ties.
    with TemporaryDirectory(dir=OUT) as tmp:
        file = Path(tmp) / "features.csv"
        f.to_csv(file, index=False)
        del f
        f = pd.read_csv(file, dtype={"com_id": str}, parse_dates=["reported_date"])
    fit = pd.concat([filter_split(f, s) for s in ("train", "validation")], ignore_index=True)
    test = f.loc[f.split.eq("test")]
    cfg = json.loads((FIXED / "best_lgbm_config.json").read_text())
    pred, _, _ = fit_lgbm_fixed_trees(fit, test, cols, cfg["params"], cfg["best_iteration_30d"])
    result = p.loc[test.index, KEY + ["sessions_target", "forecast_eligible", "target_valid",
                                      "evaluation_eligible", "coverage_status", "observed_session_rows"]].copy()
    result["lightgbm_fixed"] = pred.round(6)
    count = p.target_valid.groupby(p.com_id).shift(1).groupby(p.com_id).rolling(90, min_periods=1).sum()
    result["prior_labels"] = count.droplevel(0).sort_index().loc[test.index]
    for name, col in [("lag7", "lag_7"), ("mean7", "rolling_mean_7")]:
        result[name] = test[col].where(result.prior_labels.ge(7)).round(6)
    del f, fit, test
    # Fit only on valid targets. Score eligibility is independent of fitting.
    features = ridge.make_features(p)
    forecast_frame = p.copy()
    forecast_frame.loc[p.split.eq("test"), "target_valid"] = True
    r = ridge.forecast(forecast_frame, features, pd.Timestamp("2026-09-01"), "2026-09-30", 90, 10)
    result["ridge"] = r.y_pred
    wide = p.pivot(index="reported_date", columns="com_id", values="sessions_target")
    dates, _, predictions = poisson.roll(wide, "test", [28])
    local = pd.DataFrame(predictions[28, 90, "device_specific"], index=dates, columns=wide.columns)
    result["poisson_local90"] = local.T.to_numpy().ravel()
    return result.rename(columns={"sessions_target": "y_true"})


def main():
    OUT.mkdir(exist_ok=True)
    raw = pd.read_csv(ROOT / "data/processed/daily_panel.csv.gz", dtype={"com_id": str},
                      parse_dates=["reported_date"])
    rows = []
    for days in WINDOWS:
        start = perf_counter()
        print("Starting", days, flush=True)
        p = activity_panel(raw, days)
        result = forecast(p)
        result.to_csv(OUT / f"pred_{days}.csv.gz", index=False)
        for split, frame in [("all", p), *p.groupby("split")]:
            rows.append(dict(days=days, split=split, rows=len(frame), valid=frame.target_valid.sum(),
                             zeros=frame.zero_is_assumed.sum(), eligible=frame.evaluation_eligible.sum(),
                             devices=frame.loc[frame.evaluation_eligible, "com_id"].nunique(),
                             seconds=round(perf_counter()-start, 2)))
        pd.DataFrame(rows).to_csv(OUT / "coverage.csv", index=False)
        print(rows[-1], flush=True)


if __name__ == "__main__":
    main()
