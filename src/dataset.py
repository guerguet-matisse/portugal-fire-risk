"""Build the training table: one row per municipality and day.

Target: 1 if at least one fire of MIN_HA hectares or more started that day.

Usage: python src/dataset.py
"""
import numpy as np
import pandas as pd

from fires import OUT as FIRES, ROOT
from fwi import FWI_FEATURES, add_fwi
from weather import CELLS, OUT as WEATHER

OUT = ROOT / "data" / "processed" / "dataset.pkl"
MIN_HA = 1.0
PRIOR_DAYS = 365  # smoothing strength for the historical fire rate

WEATHER_FEATURES = ["tmax", "rhmin", "wind", "rain", "et0", "vpd", "tmax_7d", "rhmin_7d",
                    "rain_7d", "rain_30d", "rain_90d", "balance_30d", "balance_90d",
                    "dry_days"]
FEATURES = WEATHER_FEATURES + FWI_FEATURES + ["doy_sin", "doy_cos", "weekend", "lat", "lon", "hist_rate"]


def weather_features(w: pd.DataFrame) -> pd.DataFrame:
    w = w.rename(columns={
        "temperature_2m_max": "tmax", "relative_humidity_2m_min": "rhmin",
        "wind_speed_10m_max": "wind", "precipitation_sum": "rain",
        "et0_fao_evapotranspiration": "et0"}).sort_values(["cell", "date"])
    # Afternoon vapour pressure deficit (kPa), Tetens formula.
    w["vpd"] = 0.6108 * np.exp(17.27 * w.tmax / (w.tmax + 237.3)) * (1 - w.rhmin / 100)
    w["bal"] = w.rain - w.et0

    def roll(col, n, how):
        return w.groupby("cell")[col].rolling(n).agg(how).droplevel(0)

    w["tmax_7d"], w["rhmin_7d"] = roll("tmax", 7, "mean"), roll("rhmin", 7, "mean")
    for n in (7, 30, 90):
        w[f"rain_{n}d"] = roll("rain", n, "sum")
    for n in (30, 90):
        w[f"balance_{n}d"] = roll("bal", n, "sum")
    wet = w.rain.ge(1).groupby(w.cell).cumsum()
    w["dry_days"] = w.groupby([w.cell, wet]).cumcount()
    return add_fwi(w)[["cell", "date"] + WEATHER_FEATURES + FWI_FEATURES]


def add_history(df: pd.DataFrame) -> pd.DataFrame:
    """Fire rate of each municipality over PREVIOUS years only (no leakage)."""
    y = df.groupby(["muni_code", "year"]).target.agg(["sum", "size"]).reset_index()
    past = y.groupby("muni_code")[["sum", "size"]].cumsum() - y[["sum", "size"]]
    total = y.groupby("year")[["sum", "size"]].sum().cumsum().shift()
    prior = y.year.map(total["sum"] / total["size"])
    y["hist_rate"] = (past["sum"] + PRIOR_DAYS * prior) / (past["size"] + PRIOR_DAYS)
    return df.merge(y[["muni_code", "year", "hist_rate"]], on=["muni_code", "year"])


def add_calendar(df: pd.DataFrame) -> pd.DataFrame:
    angle = 2 * np.pi * df.date.dt.day_of_year / 365.25
    return df.assign(doy_sin=np.sin(angle), doy_cos=np.cos(angle),
                     weekend=(df.date.dt.day_of_week >= 5).astype(int))


def build(fires: pd.DataFrame, muni: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    first = pd.Timestamp(fires.date.min().year, 1, 1)
    df = muni[["muni_code", "municipality", "lat", "lon", "cell"]].merge(
        weather_features(weather), on="cell")
    df = df[df.date >= first]
    big = fires.loc[fires.area_ha >= MIN_HA, ["muni_code", "date"]].drop_duplicates()
    df = df.merge(big.assign(target=1), on=["muni_code", "date"], how="left")
    df["target"] = df.target.fillna(0).astype(int)
    df["year"] = df.date.dt.year
    df = add_history(add_calendar(df))
    # The first year has no past: it only serves as history.
    return df[df.year > first.year].sort_values(["date", "muni_code"]).reset_index(drop=True)


def main():
    df = build(pd.read_csv(FIRES, parse_dates=["date"]), pd.read_csv(CELLS),
               pd.read_csv(WEATHER, parse_dates=["date"]))
    df.to_pickle(OUT)
    print(f"{len(df)} rows, {df.muni_code.nunique()} municipalities, "
          f"{df.target.mean():.2%} fire days, {df[FEATURES].isna().sum().sum()} missing -> {OUT}")


if __name__ == "__main__":
    main()
