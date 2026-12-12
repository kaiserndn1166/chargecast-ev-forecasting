"""Run python -m dashboard.build from the repository root to build an offline preview."""
import base64
import gzip
import json
from pathlib import Path
import pandas as pd
from src.compare_models import load_matched_forecasts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def encode(df, columns):
    frame = df[["com_id", "reported_date", "y", *columns]].copy()
    frame["reported_date"] = pd.to_datetime(frame.reported_date).dt.day
    return json.loads(frame.to_json(orient="values", double_precision=12))


def build():
    sep = load_matched_forecasts()[0].rename(columns={"y_true":"y"})
    months = {"September": encode(sep, ["lightgbm_fixed", "ridge", "poisson_local90", "mean7", "lag7"])}
    file = ROOT / "reports/rolling/holdout.csv.gz"
    if file.exists():
        oct_data = pd.read_csv(file, dtype={"com_id":str})
        months["October"] = encode(oct_data[oct_data.paired], ["new","ridge","poisson","mean7","lag7"])
    packed = gzip.compress(json.dumps(months, separators=(",",":")).encode(), mtime=0)
    html = (HERE / "template.html").read_text(encoding="utf8")
    html = html.replace("/*STYLE*/", (HERE/"style.css").read_text(encoding="utf8"))
    html = html.replace("/*APP*/", (HERE/"app.js").read_text(encoding="utf8"))
    (HERE/"ChargeCast.html").write_text(html.replace("__DATA__",base64.b64encode(packed).decode()),encoding="utf8")


if __name__ == "__main__":
    build()
