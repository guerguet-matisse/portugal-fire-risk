"""Download daily ERA5 weather (Open-Meteo) for each municipality.

Municipalities sharing the same 0.25 degree ERA5 cell share one download.
Each cell is cached, so the script can be stopped and restarted at any time.

Usage: python src/weather.py [--limit N]
"""
import argparse
import time

import pandas as pd
import requests

from fires import OUT as FIRES, ROOT

URL = "https://archive-api.open-meteo.com/v1/archive"
RAW = ROOT / "data" / "raw" / "weather"
CELLS = ROOT / "data" / "processed" / "municipalities.csv"
OUT = ROOT / "data" / "processed" / "weather.csv"
STEP = 0.25
BATCH = 25
START_LAG = pd.Timedelta(days=92)  # history needed for drought features
VARS = ["temperature_2m_max", "relative_humidity_2m_min", "wind_speed_10m_max",
        "precipitation_sum", "et0_fao_evapotranspiration"]


class DailyLimit(Exception):
    pass


def municipalities(fires: pd.DataFrame) -> pd.DataFrame:
    """One row per municipality: median fire location and its ERA5 cell."""
    m = fires.groupby("muni_code").agg(
        municipality=("municipality", "first"), district=("district", "first"),
        lat=("lat", "median"), lon=("lon", "median"), fires=("fire_id", "size"),
    ).reset_index()
    m["cell_lat"] = (m["lat"] / STEP).round() * STEP
    m["cell_lon"] = (m["lon"] / STEP).round() * STEP
    m["cell"] = [f"{a:.2f}_{o:.2f}" for a, o in zip(m["cell_lat"], m["cell_lon"])]
    return m


def fetch(lat: float, lon: float, start: str, end: str) -> pd.DataFrame:
    return get_daily(URL, era5(start, end) | {"latitude": lat, "longitude": lon})


def era5(start: str, end: str) -> dict:
    return {"start_date": start, "end_date": end, "daily": ",".join(VARS), "models": "era5",
            "elevation": "nan", "timezone": "Europe/Lisbon"}


def get_daily(url: str, params: dict) -> pd.DataFrame:
    return to_frame(get_json(url, params))


def get_daily_many(url: str, params: dict, cells: pd.DataFrame) -> pd.DataFrame:
    """Daily weather of several cells (cell, cell_lat, cell_lon), BATCH per request."""
    frames = []
    for i in range(0, len(cells), BATCH):
        part = cells.iloc[i:i + BATCH]
        q = params | {"latitude": ",".join(map(str, part.cell_lat)),
                      "longitude": ",".join(map(str, part.cell_lon))}
        if "elevation" in params:
            q["elevation"] = ",".join([params["elevation"]] * len(part))
        data = get_json(url, q)
        data = data if isinstance(data, list) else [data]
        assert len(data) == len(part)
        frames += [to_frame(d).assign(cell=c) for d, c in zip(data, part.cell)]
        print(f"  {url.split('/')[2]}: {i + len(part)}/{len(cells)} cells", flush=True)
    return pd.concat(frames, ignore_index=True)


def to_frame(data: dict) -> pd.DataFrame:
    return pd.DataFrame(data["daily"]).rename(columns={"time": "date"})


def get_json(url: str, params: dict):
    errors = 0
    while True:
        try:
            r = requests.get(url, params=params, timeout=(10, 60))
        except requests.RequestException as e:
            errors += 1
            print(f"  network error {errors}/5: {type(e).__name__}", flush=True)
            if errors == 5:
                raise
            time.sleep(10 * errors)
            continue
        if r.status_code == 429:
            reason = r.text.lower()
            if "daily" in reason or "monthly" in reason:
                raise DailyLimit(r.text)
            wait = 600 if "hourly" in reason else 65
            print(f"  rate limit, waiting {wait}s", flush=True)
            time.sleep(wait)
            continue
        if r.status_code >= 500 and errors < 4:
            errors += 1
            print(f"  server error {r.status_code}, retry {errors}", flush=True)
            time.sleep(10 * errors)
            continue
        if not r.ok:
            raise SystemExit(f"Open-Meteo error {r.status_code}: {r.text}")
        return r.json()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, help="download at most N new cells")
    a = ap.parse_args()

    fires = pd.read_csv(FIRES, parse_dates=["date"])
    start = f"{pd.Timestamp(fires.date.min().year, 1, 1) - START_LAG:%Y-%m-%d}"
    end = f"{fires.date.max().year}-12-31"
    muni = municipalities(fires)
    muni.to_csv(CELLS, index=False)
    # Most fire-prone cells first, so a partial download is already useful.
    cells = (muni.groupby(["cell", "cell_lat", "cell_lon"])["fires"].sum()
             .sort_values(ascending=False).reset_index())

    RAW.mkdir(parents=True, exist_ok=True)
    path = lambda c: RAW / f"{c}_{start}_{end}.csv"
    todo = [c for c in cells.itertuples() if not path(c.cell).exists()][:a.limit]
    print(f"{len(cells)} cells, {len(todo)} to download ({start} to {end})")
    for i, c in enumerate(todo, 1):
        try:
            df = fetch(c.cell_lat, c.cell_lon, start, end)
        except DailyLimit:
            print("Daily quota reached: run the same command again tomorrow.")
            break
        tmp = path(c.cell).with_suffix(".tmp")
        df.to_csv(tmp, index=False)
        tmp.replace(path(c.cell))
        print(f"[{i}/{len(todo)}] {c.cell}: {len(df)} days, "
              f"{df[VARS].isna().sum().sum()} missing", flush=True)
        time.sleep(1)

    done = [c for c in cells.cell if path(c).exists()]
    if done:
        pd.concat([pd.read_csv(path(c)).assign(cell=c) for c in done]).to_csv(OUT, index=False)
    print(f"{len(done)}/{len(cells)} cells ready -> {OUT}")


if __name__ == "__main__":
    main()
