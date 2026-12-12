# ChargeCast offline preview

Open ChargeCast.html in a recent Chrome or Edge. Generate it with python -m dashboard.build from the repository root. The generated page embeds historical device forecasts locally. It contains September by default and adds October if reports/rolling/holdout.csv.gz is present. Keep it local when sharing the source.

Overview and Busy days use available predictions for the selected model. October uses the paired cohort and September uses the published matched cohort. Models requires all five forecasts on each row. The reference busy count is always four. Only the October LightGBM cutoff of 3.1 was selected on validation. Slider changes are exploratory. Devices uses the fixed cutoffs for October LightGBM, independent of slider changes.

Optional UI smoke test with Playwright and installed Chrome: python dashboard/check.py. Screenshots are generated beside the preview. The Streamlit entry point stays unchanged.
