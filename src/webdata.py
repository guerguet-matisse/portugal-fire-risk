"""Build the static data of the map: municipalities and the 2024-2025 replay.

Run it once after training. The daily forecast is made by predict.py.

Usage: python src/webdata.py
"""
import json

import lightgbm as lgb
import numpy as np
import pandas as pd

from dataset import FEATURES, MIN_HA, OUT as DATASET, PRIOR_DAYS
from fires import OUT as FIRES, ROOT
from train import MODEL, climatology
from weather import CELLS

WEB = ROOT / "web"
MUNI = ROOT / "models" / "municipalities.csv"
GROUPS = {
    "place": ["hist_rate", "lat", "lon"],
    "season": ["doy_sin", "doy_cos", "weekend"],
    "dry_air": ["rhmin", "rhmin_7d", "vpd", "ffmc", "isi", "fwi"],
    "heat": ["tmax", "tmax_7d", "et0"],
    "wind": ["wind"],
    "drought": ["rain", "rain_7d", "rain_30d", "rain_90d", "balance_30d", "balance_90d",
                "dry_days", "dmc", "dc", "bui"],
}


def export(df: pd.DataFrame, codes: list) -> dict:
    """Risk (1 = 0.01%) and grouped SHAP values (1 = 0.01) by day and municipality."""
    df = df.sort_values(["date", "muni_code"])
    dates = df.date.drop_duplicates()
    shape = (len(dates), len(codes))
    assert df.muni_code.to_numpy().reshape(shape).tolist() == [codes] * len(dates)
    model = lgb.Booster(model_file=MODEL)
    shap = pd.DataFrame(model.predict(df[FEATURES], pred_contrib=True)[:, :-1], columns=FEATURES)
    why = np.stack([shap[c].sum(axis=1) for c in GROUPS.values()], axis=1)
    risk = model.predict(df[FEATURES])
    return {
        "dates": dates.dt.strftime("%Y-%m-%d").tolist(),
        "groups": list(GROUPS),
        "risk": (risk * 1e4).round().astype(int).reshape(shape).tolist(),
        "why": (why * 100).round().astype(int).reshape(*shape, -1).tolist(),
    }


def save(data, name: str):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (WEB / name).write_text(text, encoding="utf-8")
    print(f"web/{name}: {len(text) / 1e3:.0f} kB")


def main():
    assert sorted(sum(GROUPS.values(), [])) == sorted(FEATURES)
    df = pd.read_pickle(DATASET)
    muni = pd.read_csv(CELLS).sort_values("muni_code")
    muni["municipality"] = muni.municipality.str.replace(
        r" (De|Da|Do|Das|Dos|E|A) ", lambda m: m[0].lower(), regex=True)
    codes = muni.muni_code.tolist()

    # Fire rate over all known years, used as history for the coming year.
    g = df.groupby("muni_code").target.agg(["sum", "size"])
    muni["hist_rate"] = ((g["sum"] + PRIOR_DAYS * df.target.mean()) / (g["size"] + PRIOR_DAYS)).values
    muni[["muni_code", "municipality", "district", "lat", "lon", "cell_lat", "cell_lon",
          "cell", "hist_rate"]].to_csv(MUNI, index=False)

    past = df[df.year <= 2023]
    grid = pd.DataFrame([(c, pd.Timestamp(2023, m, 1)) for c in codes for m in range(1, 13)],
                        columns=["muni_code", "date"])
    usual = (climatology(past, grid) * 1e4).round().astype(int).reshape(-1, 12).tolist()
    save([{"code": m.muni_code, "name": m.municipality, "district": m.district, "usual": u}
          for m, u in zip(muni.itertuples(), usual)], "municipalities.json")

    fires = pd.read_csv(FIRES, parse_dates=["date"])
    fires = fires[(fires.area_ha >= MIN_HA)]
    for year in (2024, 2025):
        d = df[(df.year == year) & df.date.dt.month.between(7, 9)]
        out = export(d, codes)
        f = fires[fires.date.between(d.date.min(), d.date.max())].dropna(subset=["lat"])
        out["fires"] = [[(r.date - d.date.min()).days, codes.index(r.muni_code), round(r.lat, 3),
                         round(r.lon, 3), round(r.area_ha)] for r in f.itertuples()]
        out["observed"] = d.groupby("date").target.sum().tolist()
        save(out, f"replay_{year}.json")


if __name__ == "__main__":
    main()
