"""Score each scenario, its overlap with the control and a fixed six-way sample."""
import numpy as np
import pandas as pd

from src.coverage_refit import OUT, KEY, WINDOWS, MODELS
from src.compare_models import load_matched_forecasts


def score(df, model):
    y = df.y_true
    pred = df[model]
    e = pred - y
    busy, alert = y.ge(4), pred.ge(4)
    hit = (busy & alert).sum()
    b = e[busy]
    return dict(rows=len(df), devices=df.index.get_level_values(0).nunique(),
                dates=df.index.get_level_values(1).nunique(), zeros=y.eq(0).sum(),
                mae=e.abs().mean(), rmse=np.sqrt(e.pow(2).mean()), bias=e.mean(),
                p95=e.abs().quantile(.95), zero_mae=e[y.eq(0)].abs().mean(),
                positive_mae=e[y.gt(0)].abs().mean(), busy_rows=len(b),
                busy_rmse=np.sqrt(b.pow(2).mean()), busy_bias=b.mean(), under=(b < 0).mean(),
                alerts=alert.sum(), hits=hit, precision=hit/max(1, alert.sum()),
                recall=hit/max(1, busy.sum()), f1=2*hit/max(1, busy.sum()+alert.sum()),
                macro_mae=e.abs().groupby(level=0).mean().mean())


def main():
    matched, summary, scores, changes = {}, [], [], []
    raw = pd.read_csv(OUT.parents[1] / "data/processed/daily_panel.csv.gz", dtype={"com_id": str})
    first = raw.loc[raw.observed_session_rows.gt(0) & raw.target_valid].groupby("com_id").reported_date.min()
    for d in WINDOWS:
        x = pd.read_csv(OUT / f"pred_{d}.csv.gz", dtype={"com_id": str}).set_index(KEY, verify_integrity=True)
        x = x.sort_index()
        good = x[x.evaluation_eligible]
        matched[d] = good.dropna(subset=MODELS)
        missed = x[~x.forecast_eligible & x.y_true.gt(0)]
        new = missed.index.get_level_values(0).map(first) == missed.index.get_level_values(1)
        summary.append(dict(days=d, eligible=len(good), starts=good.y_true.sum(),
                            excluded_positive=len(missed), excluded_starts=missed.y_true.sum(),
                            excluded_busy=missed.y_true.ge(4).sum(), excluded_devices=missed.index.get_level_values(0).nunique(),
                            first_seen=int(new.sum()), returning=int((~new).sum())))
        for m in MODELS:
            scores.append(dict(days=d, sample="own", model=m, **score(good.dropna(subset=[m]), m)))
    control = matched[0]
    published = load_matched_forecasts()[0].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(control[published.columns], published, check_dtype=False, atol=1e-6, rtol=0)
    common = control.index
    for x in matched.values():
        common = common.intersection(x.index)
    for d, x in matched.items():
        pair = control.index.intersection(x.index)
        a, b = control.loc[pair], x.loc[pair]
        pd.testing.assert_series_equal(a.y_true, b.y_true)
        sparse = a.prior_labels.lt(60)
        samples = {"matched": x, "common": x.loc[common], "old_pair": a, "new_pair": b,
                   "old_sparse": a[sparse], "new_sparse": b[sparse],
                   "old_dense": a[~sparse], "new_dense": b[~sparse]}
        for m in MODELS:
            diff = (a[m]-a.y_true).abs() - (b[m]-b.y_true).abs()
            delta = dict(days=d, model=m, pair=len(pair), lost=len(control)-len(pair), gained=len(x)-len(pair))
            for level, name in enumerate(["devices", "dates"]):
                avg = diff.groupby(level=level).mean()
                delta[name] = len(avg)
                delta[name+"_won"] = int((avg>1e-9).sum())
                delta[name+"_lost"] = int((avg< -1e-9).sum())
            changes.append(delta)
            for name, sample in samples.items():
                if len(sample):
                    scores.append(dict(days=d, sample=name, model=m, **score(sample, m)))
    for name, records in [("metrics", scores), ("changes", changes), ("scope", summary)]:
        pd.DataFrame(records).to_csv(OUT / (name+".csv"), index=False, float_format="%.9f")
    print("Published forecasts reproduced within 1e-6. Six-way rows:", len(common))


if __name__ == "__main__":
    main()
