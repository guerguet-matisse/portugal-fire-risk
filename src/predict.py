"""Forecast the risk for the next 7 days and write web/forecast.json.

Weather: ERA5 for the past year (needed by the drought indices), then the ECMWF
forecast, both from Open-Meteo.

Usage: python src/predict.py
"""
import pandas as pd

from dataset import FEATURES, add_calendar, weather_features
from weather import VARS, fetch, get_daily
from webdata import MUNI, export, save

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DAYS = 7


def cell_weather(lat: float, lon: float, today: pd.Timestamp) -> pd.DataFrame:
    # ERA5 is published about 5 days late: the forecast API fills the gap.
    day = lambda n: f"{today + pd.Timedelta(days=n):%Y-%m-%d}"
    past = fetch(lat, lon, day(-365), day(-6)).dropna()
    params = {"latitude": lat, "longitude": lon, "daily": ",".join(VARS), "past_days": 10,
              "forecast_days": DAYS, "timezone": "Europe/Lisbon"}
    recent = get_daily(FORECAST_URL, params | {"models": "ecmwf_ifs025"})
    if recent[VARS].isna().any(axis=None):
        recent = get_daily(FORECAST_URL, params)
    df = pd.concat([past, recent[~recent.date.isin(past.date)]], ignore_index=True)
    df["date"] = pd.to_datetime(df.date)
    if df[VARS].isna().any(axis=None) or (df.date.diff().dt.days.dropna() != 1).any():
        raise SystemExit(f"Incomplete weather for cell {lat}, {lon}")
    return df


def main():
    now = pd.Timestamp.now("Europe/Lisbon")
    today = now.tz_localize(None).normalize()
    muni = pd.read_csv(MUNI)
    cells = muni[["cell", "cell_lat", "cell_lon"]].drop_duplicates()
    frames = []
    for i, c in enumerate(cells.itertuples(), 1):
        frames.append(cell_weather(c.cell_lat, c.cell_lon, today).assign(cell=c.cell))
        if i % 20 == 0 or i == len(cells):
            print(f"weather: {i}/{len(cells)} cells", flush=True)
    w = weather_features(pd.concat(frames, ignore_index=True))
    df = add_calendar(muni.merge(w[w.date >= today], on="cell"))
    assert df[FEATURES].notna().all(axis=None)
    out = export(df, muni.muni_code.tolist())
    out["updated"] = now.isoformat(timespec="minutes")
    save(out, "forecast.json")


if __name__ == "__main__":
    main()
