"""Select on historical months only. No holdout workbook is read by this module."""
import hashlib
import json
from time import perf_counter

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.coverage_refit import ROOT, FIXED, KEY, activity_panel, build_features, poisson, ridge
from train_lgbm_shared import prepare_features

OUT = ROOT / "reports/rolling"
PANEL = ROOT / "data/processed/daily_panel.csv.gz"
PARAMS = json.loads((FIXED / "best_lgbm_config.json").read_text())["params"]
GRID = {"original": {}, "compact": {"num_leaves": 15, "learning_rate": .04},
        "count": {"objective": "poisson", "learning_rate": .04},
        "weighted": {"learning_rate": .04}}
TREES = {"original": 304, "compact": 140, "count": 180, "weighted": 140, "classifier": 140}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def history():
    p = pd.read_csv(PANEL, dtype={"com_id": str}, parse_dates=["reported_date"])
    if p.reported_date.max() != pd.Timestamp("2026-09-30"):
        raise ValueError("Expected the original September cutoff")
    return p


def design(raw, days):
    p = activity_panel(raw, days)
    f, cols = build_features(p, 30)
    n = p.target_valid.groupby(p.com_id).shift(1).groupby(p.com_id).rolling(90, min_periods=1).sum()
    f["n90"] = n.droplevel(0).sort_index()
    return p, f, cols, ridge.make_features(p)


def fold(data, month, candidates, classify=True, controls=True):
    p, f, cols, rf = data
    start = pd.Timestamp(2026, month, 1)
    end = start + pd.offsets.MonthEnd()
    train = f.loc[f.label_eligible & f.reported_date.lt(start)]
    test = f.loc[f.reported_date.between(start, end)]
    assert train.reported_date.max() < test.reported_date.min()
    x, z, cats = prepare_features(train, test, cols, use_com_id=True)
    y = train.sessions_target
    out = test[KEY + ["sessions_target", "n90"]].rename(columns={"sessions_target": "y"})
    out["eligible"] = p.loc[test.index, "evaluation_eligible"]
    timing = {}
    for name in list(candidates) + (["classifier"] if classify else []):
        begin = perf_counter()
        params = dict(PARAMS, **GRID.get(name, {}))
        binary = name == "classifier"
        if binary:
            params.update(objective="binary", learning_rate=.04)
        model = (lgb.LGBMClassifier if binary else lgb.LGBMRegressor)(
            **params, random_state=42, n_jobs=3, verbosity=-1, n_estimators=TREES[name])
        model.fit(x, y.ge(4).astype(int) if binary else y, categorical_feature=cats,
                  sample_weight=np.where(y >= 4, 1.5, 1.) if name == "weighted" else None)
        out[name] = model.predict_proba(z)[:, 1] if binary else model.predict(z).clip(0)
        timing[name] = round(perf_counter()-begin, 3)
    if controls:
        out["mean7"] = test.rolling_mean_7.where(test.n90.ge(7))
        out["lag7"] = test.lag_7.where(test.n90.ge(7))
        r = ridge.forecast(p, rf, start, end, 90, 10)
        out["ridge"] = r.y_pred
        wide = p.pivot(index="reported_date", columns="com_id", values="sessions_target")
        preds = []
        for date in pd.date_range(start, end):
            past = wide.loc[date-pd.Timedelta(days=90):date-pd.Timedelta(days=1)]
            preds.append(poisson.forecast_origin(past.to_numpy(), past.index.dayofweek.to_numpy(),
                                                 date.dayofweek, [28])[28, "device_specific"])
        out["poisson"] = np.asarray(preds).T.ravel()
    return out, timing


def alert(y, pred):
    b, a = np.asarray(y) >= 4, np.asarray(pred, dtype=bool)
    tp = int((a & b).sum())
    return dict(tp=tp, fp=int(a.sum()-tp), fn=int(b.sum()-tp), tn=int((~a & ~b).sum()),
                precision=tp/max(1,a.sum()), recall=tp/max(1,b.sum()),
                f1=2*tp/max(1,a.sum()+b.sum()), f2=5*tp/max(1,a.sum()+4*b.sum()))


def tune(df, col):
    grid = np.arange(1, 20)/20 if col == "classifier" else np.arange(1, 4.51, .05).round(2)
    scores = pd.DataFrame([dict(model=col, threshold=t, **alert(df.y, df[col]>=t)) for t in grid])
    acceptable = scores.loc[scores.precision.ge(.65)]
    if acceptable.empty:
        raise ValueError("No threshold meets the preselected precision floor")
    return scores, float(acceptable.sort_values(["f2","precision"], ascending=False).iloc[0].threshold)


def select(raw, months):
    cutoff = pd.Timestamp(2026, max(months), 1) + pd.offsets.MonthEnd()
    data = design(raw.loc[raw.reported_date.le(cutoff)], 30)
    folds, metrics = [], []
    for month in months:
        print("Validation", month, flush=True)
        frame, _ = fold(data, month, GRID)
        frame = frame[frame.eligible]
        folds.append(frame)
        for name in [*GRID, "ridge", "poisson", "mean7", "lag7"]:
            x = frame.dropna(subset=[name])
            e = x[name] - x.y
            metrics.append(dict(month=month, model=name, rows=len(x), mae=e.abs().mean(),
                                rmse=np.sqrt(e.pow(2).mean()), busy_rmse=np.sqrt(e[x.y>=4].pow(2).mean())))
    cv = pd.DataFrame(metrics)
    avg = cv.groupby("model").rmse.mean().loc[list(GRID)]
    winner = avg.idxmin()
    df = pd.concat(folds)
    grids, thresholds = [], {}
    for name in [winner, "classifier"]:
        curve, thresholds[name] = tune(df, name)
        grids.append(curve)
    return cv, pd.concat(grids), dict(months=months, cutoff=str(cutoff.date()), winner=winner,
        thresholds=thresholds, mean_rmse=avg.to_dict(), params=PARAMS, candidates=GRID, trees=TREES,
        panel_sha256=digest(PANEL), code_sha256=digest(ROOT/"src/rolling_trial.py"),
        policy="30d, 4+ starts, mean monthly RMSE, pooled F2 with precision >=0.65, seed 42")


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrospective", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    cv, thresholds, lock = select(history(), [6,7,8] if args.retrospective else [6,7,8,9])
    cv.to_csv(OUT/"validation.csv", index=False)
    thresholds.to_csv(OUT/"thresholds.csv", index=False)
    (OUT/"locked_models.json").write_text(json.dumps(lock, indent=2)+"\n")
    print(lock, flush=True)


if __name__ == "__main__":
    main()
