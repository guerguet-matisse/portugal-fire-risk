"""Forecast the risk for the next 7 days and write web/forecast.json.

Weather: ERA5 for the past year (needed by the drought indices), then the ECMWF
forecast, both from Open-Meteo.

The past year is kept in models/recent_weather.csv, so that a daily run only
downloads the missing days. Refresh this file with --save-history.

Usage: python src/predict.py [--save-history]
"""
import argparse

import pandas as pd

from dataset import FEATURES, add_calendar, weather_features
from weather import URL as ERA5_URL, VARS, era5, get_daily_many
from webdata import MUNI, export, save

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HISTORY = MUNI.with_name("recent_weather.csv")
DAYS = 7


def all_weather(cells: pd.DataFrame, history: pd.DataFrame, today: pd.Timestamp) -> tuple:
    """Return the ERA5 days of the past year, and these days plus the forecast."""
    # ERA5 is published about 5 days late: the forecast API fills the gap.
    day = lambda n: f"{today + pd.Timedelta(days=n):%Y-%m-%d}"
    past, start = history[history.date >= day(-365)], day(-365)
    if len(past):
        start = f"{pd.Timestamp(past.groupby('cell').date.max().min()) + pd.Timedelta(days=1):%Y-%m-%d}"
    if start <= day(-6):
        new = get_daily_many(ERA5_URL, era5(start, day(-6)), cells).dropna()
        past = pd.concat([past, new]) if len(past) else new
        past = past.drop_duplicates(["cell", "date"])
    params = {"daily": ",".join(VARS), "past_days": 10, "forecast_days": DAYS,
              "timezone": "Europe/Lisbon"}
    recent = get_daily_many(FORECAST_URL, params | {"models": "ecmwf_ifs025"}, cells)
    if recent[VARS].isna().any(axis=None):
        print("  ECMWF incomplete: using the default forecast model", flush=True)
        recent = get_daily_many(FORECAST_URL, params, cells)
    full = pd.concat([past, recent]).drop_duplicates(["cell", "date"])  # ERA5 first
    full = full.assign(date=pd.to_datetime(full.date)).sort_values(["cell", "date"], ignore_index=True)
    gaps = full.groupby("cell").date.diff().dt.days.dropna() != 1
    if full[VARS].isna().any(axis=None) or gaps.any() or full.cell.nunique() != len(cells):
        raise SystemExit("Incomplete weather")
    return past, full


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--save-history", action="store_true")
    a = ap.parse_args()

    now = pd.Timestamp.now("Europe/Lisbon")
    today = now.tz_localize(None).normalize()
    muni = pd.read_csv(MUNI)
    cells = muni[["cell", "cell_lat", "cell_lon"]].drop_duplicates()
    history = pd.read_csv(HISTORY) if HISTORY.exists() else pd.DataFrame(columns=["cell", "date", *VARS])
    past, full = all_weather(cells, history, today)
    if a.save_history:
        past.sort_values(["cell", "date"])[["cell", "date", *VARS]].to_csv(HISTORY, index=False)
    w = weather_features(full)
    df = add_calendar(muni.merge(w[w.date >= today], on="cell"))
    assert df[FEATURES].notna().all(axis=None)
    out = export(df, muni.muni_code.tolist())
    out["updated"] = now.isoformat(timespec="minutes")
    save(out, "forecast.json")


if __name__ == "__main__":
    main()
