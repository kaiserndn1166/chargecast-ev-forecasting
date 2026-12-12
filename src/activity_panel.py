"""Point-in-time coverage rules on the existing daily calendar."""
import pandas as pd

KEY = ["com_id", "reported_date"]
MASKS = ("known_network_gap", "uncertain_time_boundary")


def activity_panel(raw, days):
    p = raw.sort_values(KEY).reset_index(drop=True).copy()
    if p.duplicated(KEY).any() or not p.groupby("com_id").reported_date.diff().dropna().eq(pd.Timedelta(days=1)).all():
        raise ValueError("Expected a dense daily calendar per device")
    if not days:
        # Original retrospective control. Issue shadow predictions for all rows.
        p["forecast_eligible"] = True
    else:
        blocked = p.coverage_status.isin(MASKS)
        events = p.observed_session_rows.where(~blocked, 0)
        positive = events.gt(0)
        prior = positive.groupby(p.com_id, sort=False).shift(1, fill_value=False)
        recent = prior.groupby(p.com_id, sort=False).rolling(days, min_periods=1).max()
        p["forecast_eligible"] = recent.droplevel(0).sort_index().astype(bool)
        p["target_valid"] = ~blocked & (positive | p.forecast_eligible)
        p["sessions_target"] = events.where(p.target_valid)
        p["zero_is_assumed"] = p.target_valid & ~positive
        p.loc[~blocked, "coverage_status"] = "unknown"
        p.loc[positive, "coverage_status"] = "observed_positive"
        p.loc[p.zero_is_assumed, "coverage_status"] = "assumed_zero"
    p["evaluation_eligible"] = p.forecast_eligible & p.target_valid
    return p
