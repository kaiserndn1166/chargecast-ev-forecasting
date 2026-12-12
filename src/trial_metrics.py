"""Paired October estimates and calendar moving-block percentile intervals."""
import json
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, auc, precision_recall_curve
from src.rolling_trial import OUT, alert

METHODS = ["old","original","new","ridge","poisson","mean7","lag7"]


def reg(x, m):
    x = x.dropna(subset=[m,"y"])
    e = x[m]-x.y
    b = e[x.y>=4]
    return dict(model=m, rows=len(x), devices=x.com_id.nunique(), dates=x.reported_date.nunique(),
                mae=e.abs().mean(), rmse=np.sqrt(e.pow(2).mean()), bias=e.mean(),
                device_mae=e.abs().groupby(x.com_id).mean().mean(), p95=e.abs().quantile(.95),
                busy=len(b), busy_rmse=np.sqrt(b.pow(2).mean()), busy_bias=b.mean(), under=(b<0).mean(),
                zero_mae=e[x.y.eq(0)].abs().mean(), positive_mae=e[x.y.gt(0)].abs().mean(),
                observed=x.y.sum(), predicted=x[m].sum())


def boot(x, m, n, kind, block):
    # Draw all devices for each sampled date, retaining masked days as calendar gaps.
    dates = pd.date_range("2026-10-02", "2026-10-30")
    y = x.y.to_numpy()
    arrays = []
    for col in (m, n):
        v = x[col].to_numpy()
        if kind == "reg":
            e = v-y
            arrays.extend([abs(e), e**2, e**2*(y>=4), np.ones(len(e)), y>=4])
        else:
            arrays.extend([v*(y>=4), v, y>=4])
    daily = pd.DataFrame(np.array(arrays).T, index=x.reported_date).groupby(level=0).sum()
    vals = daily.reindex(dates, fill_value=0).to_numpy()
    rng = np.random.default_rng(42)
    starts = rng.integers(len(dates)-block+1, size=(10000, int(np.ceil(len(dates)/block))))
    idx = (starts[:,:,None]+np.arange(block)).reshape(10000,-1)[:,:len(dates)]
    sampled = np.vstack([vals.sum(axis=0), vals[idx].sum(axis=1)])
    def calc(a):
        if kind == "reg":
            ae, se, bs, total, busy = a.T
            return dict(mae=ae/total, rmse=np.sqrt(se/total), busy_rmse=np.sqrt(bs/busy))
        tp, alerts, busy = a.T
        return dict(precision=tp/alerts, recall=tp/busy, f2=5*tp/(alerts+4*busy))
    left, right = map(calc, np.hsplit(sampled,2))
    for metric in left:
        diff = left[metric]-right[metric]
        lo, hi = np.quantile(diff[1:], [.025,.975])
        yield dict(method=m, reference=n, block=block, metric=metric, delta=diff[0], low=lo, high=hi)


def main():
    lock = json.loads((OUT/"locked_models.json").read_text())
    d = pd.read_csv(OUT/"holdout.csv.gz", dtype={"com_id":str}, parse_dates=["reported_date"])
    p = d[d.paired].copy()
    all5 = p.dropna(subset=METHODS)
    samples = {"paired":p,"all_models":all5,"sparse":p[p.old_n90<60],"dense":p[p.old_n90>=60]}
    results = [dict(sample=s, **reg(x,m)) for s,x in samples.items() for m in METHODS]
    results += [dict(sample="own", **reg(d[d.old_scope].assign(y=lambda f:f.old_y),"old")),
                dict(sample="own", **reg(d[d.eligible],"new"))]
    pd.DataFrame(results).to_csv(OUT/"regression.csv",index=False)
    thresholds = lock["thresholds"]
    specs = {"old4":("old",4), "new4":("new",4), "tuned":("new",thresholds[lock["winner"]]),
             "binary":("classifier",thresholds["classifier"])}
    specs["old_same_threshold"] = ("old", thresholds[lock["winner"]])
    scores = []
    for name,(col,t) in specs.items():
        p[name] = p[col].ge(t).astype(int)
        prec, rec, _ = precision_recall_curve(p.y.ge(4), p[col])
        scores.append(dict(method=name, threshold=t, **alert(p.y,p[name]),
                           ap=average_precision_score(p.y.ge(4),p[col]), pr_auc=auc(rec,prec),
                           brier=brier_score_loss(p.y.ge(4),p[col]) if col=="classifier" else np.nan))
    pd.DataFrame(scores).to_csv(OUT/"alerts.csv",index=False)
    intervals = []
    for k in (3,7,14):
        for other in ["old","original","mean7","lag7","poisson","ridge"]:
            intervals.extend(boot(p.dropna(subset=[other]), "new",other,"reg",k))
        for name,other in [("binary","old4"),("tuned","old4"),("binary","tuned"),
                           ("tuned","old_same_threshold")]:
            intervals.extend(boot(p,name,other,"alerts",k))
    pd.DataFrame(intervals).to_csv(OUT/"bootstrap.csv",index=False)
    diff = (p.old-p.y).abs()-(p.new-p.y).abs()
    for key in ["com_id","reported_date"]:
        avg = diff.groupby(p[key]).mean()
        print(key, len(avg), "wins", (avg>1e-9).sum(), "losses", (avg< -1e-9).sum())
    print("old only", (d.old_scope & ~d.eligible).sum(), "new only", (d.eligible & ~d.old_scope).sum(),
          "missed positives", ((~d.eligible)&(d.old_y>0)).sum(), "missed busy", ((~d.eligible)&(d.old_y>=4)).sum())
    print("prevalence",p.y.ge(4).mean(),"mean probability",p.classifier.mean())


if __name__ == "__main__":
    main()
