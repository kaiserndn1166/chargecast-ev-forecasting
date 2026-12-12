"""Apply the frozen experiment to October. The workbook stays local."""
import json
import numpy as np
import pandas as pd

from src.prepare_data import norm, col
from src.rolling_trial import ROOT, OUT, PANEL, KEY, history, digest, fold, design

BOOK = ROOT / "data/raw/oct26.xlsx"
SHA = "5726bc335a806002a99931046274260b0f59a4a37efe358835b29ae01e978405"
SOURCE = "https://chargeplacescotland.org/wp-content/uploads/2026/11/October-Network-Performance-Sessions_Oct-26a.xlsx"


def load_lock():
    lock = json.loads((OUT/"locked_models.json").read_text())
    if (lock["cutoff"] != "2026-09-30" or lock["panel_sha256"] != digest(PANEL)
            or lock["code_sha256"] != digest(ROOT/"src/rolling_trial.py")):
        raise ValueError("Frozen design or panel mismatch")
    return lock


def october(p):
    if digest(BOOK) != SHA:
        raise ValueError("Check workbook version")
    df = pd.read_excel(BOOK, sheet_name=0)
    df.columns = [col(c) for c in df]
    audit = dict(source=SOURCE, sha256=SHA, rows=len(df))
    df["com_id"] = norm(df.charging_point_id)
    df["connector_id"] = norm(df.connector_id)
    df["start_time"] = pd.to_datetime(df.start_time, errors="coerce")
    for name in ("site_name","charging_type","currency"):
        df[name] = df[name].astype("string").str.strip()
    for name in ("consum","amount"):
        df[name] = pd.to_numeric(df[name], errors="coerce")
    df["duration_time"] = df.duration_time.astype("string")
    df = df.dropna(subset=["com_id", "start_time"])
    audit["missing_keys"] = audit["rows"] - len(df)
    fields = ["com_id","start_time","site_name","charging_type","connector_id","currency","consum","amount","duration_time"]
    df = df.drop_duplicates(fields)
    audit["duplicates"] = audit["rows"] - audit["missing_keys"] - len(df)
    df["reported_date"] = df.start_time.dt.normalize()
    dates = pd.date_range("2026-10-01", "2026-10-31")
    audit["outside_month"] = int((~df.reported_date.isin(dates)).sum())
    df = df[df.reported_date.isin(dates)]
    ids = p.com_id.unique()
    audit["outside_cohort"] = int((~df.com_id.isin(ids)).sum())
    keys = pd.MultiIndex.from_product([ids, dates], names=KEY)
    counts = df.groupby(KEY).size().reindex(keys, fill_value=0)
    a = counts.rename("observed_session_rows").reset_index()
    active = a.groupby("com_id").observed_session_rows.transform("sum").gt(0)
    blocked = a.reported_date.dt.day.isin([1,25,31])
    a["coverage_status"] = np.select([blocked, active], ["uncertain_time_boundary","assumed_observed"],
                                      default="unknown_whole_month")
    a["target_valid"] = active & ~blocked
    a["sessions_target"] = a.observed_session_rows.where(a.target_valid)
    a["zero_is_assumed"] = a.target_valid & a.sessions_target.eq(0)
    a["split"] = "holdout"
    a["recommended_period"] = True
    audit.update(in_cohort=int(counts.sum()), masked_starts=int(a.loc[blocked,"observed_session_rows"].sum()),
                 usable_starts=int(a.sessions_target.sum()), devices=len(ids))
    (OUT/"ingestion.json").write_text(json.dumps(audit, indent=2)+"\n")
    a.groupby("reported_date").observed_session_rows.sum().to_csv(OUT/"daily_counts.csv")
    print(audit, flush=True)
    return pd.concat([p[a.columns], a], ignore_index=True)


def main():
    lock = load_lock()
    raw = october(history())
    old, t1 = fold(design(raw, 0), 10, ["original"], classify=False, controls=False)
    winner = lock["winner"]
    new, t2 = fold(design(raw, 30), 10, list(dict.fromkeys(["original", winner])))
    old = old.set_index(KEY).rename(columns={"original":"old","eligible":"old_scope","y":"old_y","n90":"old_n90"})
    new = new.set_index(KEY)
    new["new"] = new[winner]
    df = new.join(old, validate="one_to_one")
    df["paired"] = df.eligible & df.old_scope
    b = df.loc[df.paired]
    assert b.y.eq(b.old_y).all() and len(b)
    df.to_csv(OUT/"holdout.csv.gz", compression={"method":"gzip","mtime":0})
    (OUT/"runtime.json").write_text(json.dumps(dict(old=t1, current=t2),indent=2)+"\n")
    print("Paired", len(b), t1, t2)


if __name__ == "__main__":
    main()
