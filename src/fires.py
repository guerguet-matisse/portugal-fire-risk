"""Download and clean ICNF rural fire records for mainland Portugal.

Usage: python src/fires.py [--start 2013] [--end 2025]
"""
import argparse
import time
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pandas as pd
import requests

URL = "https://fogos.icnf.pt/localizador/webserviceocorrencias.asp"
NO_DATA = "Sistema sem dados"
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "icnf"
OUT = ROOT / "data" / "processed" / "fires.csv"

COLS = {
    "NCCO": "fire_id", "CONCELHO": "municipality", "DISTRITO": "district",
    "TIPO": "type", "TIPOCAUSA": "cause", "AREATOTAL": "area_ha",
    "LAT": "lat", "LON": "lon",
}
LAT_RANGE, LON_RANGE = (36.9, 42.2), (-9.6, -6.1)


def parse(content: bytes) -> pd.DataFrame:
    if NO_DATA.encode() in content:
        return pd.DataFrame()
    root = ET.fromstring(content)
    return pd.DataFrame([{f.tag: f.text for f in rec} for rec in root])


def fetch_month(year: int, month: int, retries: int = 3) -> pd.DataFrame:
    path = RAW / f"{year}_{month:02d}.xml"
    if path.exists():
        return parse(path.read_bytes())
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(URL, params={"ANO": year, "MES": month}, timeout=120)
            r.raise_for_status()
            df = parse(r.content)
            break
        except (requests.RequestException, ET.ParseError):
            if attempt == retries:
                raise
            time.sleep(5 * attempt)
    today = date.today()
    if (year, month) != (today.year, today.month):  # current month is incomplete
        path.write_bytes(r.content)
    time.sleep(1)
    return df


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.rename(columns=COLS)[list(COLS.values())].copy()
    # DATAALERTA changes format between years, ANO/MES/DIA do not.
    parts = raw[["ANO", "MES", "DIA"]].apply(pd.to_numeric, errors="coerce")
    parts.columns = ["year", "month", "day"]
    df.insert(1, "date", pd.to_datetime(parts, errors="coerce"))
    # INE is a parish code (DDCCPP): dropping PP gives the municipality.
    df.insert(2, "muni_code", pd.to_numeric(raw["INE"], errors="coerce") // 100)
    for c in ("area_ha", "lat", "lon"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    bad = ~(df["lat"].between(*LAT_RANGE) & df["lon"].between(*LON_RANGE))
    df.loc[bad, ["lat", "lon"]] = float("nan")
    df["municipality"] = df["municipality"].str.strip()

    df = df.dropna(subset=["fire_id", "date", "muni_code"]).drop_duplicates("fire_id")
    df["muni_code"] = df["muni_code"].astype(int)
    return df.sort_values(["date", "fire_id"]).reset_index(drop=True)


def main():
    today = date.today()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--start", type=int, default=2013)
    ap.add_argument("--end", type=int, default=today.year - 1)
    a = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames = []
    for y in range(a.start, a.end + 1):
        months = [m for m in range(1, 13) if (y, m) <= (today.year, today.month)]
        year = [fetch_month(y, m) for m in months]
        print(f"{y}: {sum(map(len, year))} records", flush=True)
        frames += [f for f in year if len(f)]
    if not frames:
        raise SystemExit("No records downloaded.")

    df = clean(pd.concat(frames, ignore_index=True))
    df.to_csv(OUT, index=False)
    print(f"{len(df)} fires, {df.muni_code.nunique()} municipalities, "
          f"{df.date.min():%Y-%m-%d} to {df.date.max():%Y-%m-%d} -> {OUT}")


if __name__ == "__main__":
    main()
