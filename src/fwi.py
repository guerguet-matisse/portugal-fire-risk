"""Canadian Fire Weather Index (Van Wagner & Pickett 1985), vectorised by cell.

The official index uses noon weather. Only daily values are available here, so
daily maximum temperature, minimum humidity and maximum wind are used instead.
"""
import numpy as np
import pandas as pd

DAY_LENGTH = [6.5, 7.5, 9.0, 12.8, 13.9, 13.9, 12.4, 10.9, 9.4, 8.0, 7.0, 6.0]
DRYING = [-1.6, -1.6, -1.6, 0.9, 3.8, 5.8, 6.4, 5.0, 2.4, 0.4, -1.6, -1.6]
FWI_FEATURES = ["ffmc", "dmc", "dc", "isi", "bui", "fwi"]


def next_ffmc(t, h, w, p, prev):
    m = 147.2 * (101 - prev) / (59.5 + prev)
    r = np.maximum(p - 0.5, 1e-6)
    wet = m + 42.5 * r * np.exp(-100 / (251 - m)) * (1 - np.exp(-6.93 / r))
    wet += np.where(m > 150, 0.0015 * (m - 150) ** 2 * np.sqrt(r), 0)
    m = np.where(p > 0.5, np.minimum(wet, 250), m)
    common = 0.18 * (21.1 - t) * (1 - np.exp(-0.115 * h))
    dry_eq = 0.942 * h ** 0.679 + 11 * np.exp((h - 100) / 10) + common
    wet_eq = 0.618 * h ** 0.753 + 10 * np.exp((h - 100) / 10) + common

    def rate(x):
        k = 0.424 * (1 - x ** 1.7) + 0.0694 * np.sqrt(w) * (1 - x ** 8)
        return 10 ** (-k * 0.581 * np.exp(0.0365 * t))

    drying = dry_eq + (m - dry_eq) * rate(h / 100)
    wetting = wet_eq - (wet_eq - m) * rate((100 - h) / 100)
    m = np.where(m > dry_eq, drying, np.where(m < wet_eq, wetting, m))
    return np.clip(59.5 * (250 - m) / (147.2 + m), 0, 101)


def next_dmc(t, h, p, prev, month):
    r = np.maximum(0.92 * p - 1.27, 0)
    m = 20 + np.exp(5.6348 - prev / 43.43)
    log = np.log(np.maximum(prev, 1))
    b = np.where(prev <= 33, 100 / (0.5 + 0.3 * prev),
                 np.where(prev <= 65, 14 - 1.3 * log, 6.2 * log - 17.2))
    after = 244.72 - 43.43 * np.log(m + 1000 * r / (48.77 + b * r) - 20)
    d = np.where(p > 1.5, np.maximum(after, 0), prev)
    return d + 1.894e-4 * (np.maximum(t, -1.1) + 1.1) * (100 - h) * DAY_LENGTH[month - 1]


def next_dc(t, p, prev, month):
    r = np.maximum(0.83 * p - 1.27, 0)
    after = 400 * np.log(800 / (800 * np.exp(-prev / 400) + 3.937 * r))
    d = np.where(p > 2.8, np.maximum(after, 0), prev)
    v = 0.36 * (np.maximum(t, -2.8) + 2.8) + DRYING[month - 1]
    return d + 0.5 * np.maximum(v, 0)


def indices(ffmc, dmc, dc, w):
    m = 147.2 * (101 - ffmc) / (59.5 + ffmc)
    isi = 0.208 * np.exp(0.05039 * w) * 91.9 * np.exp(-0.1386 * m) * (1 + m ** 5.31 / 4.93e7)
    s = np.maximum(dmc + 0.4 * dc, 1e-9)
    bui = np.where(dmc <= 0.4 * dc, 0.8 * dmc * dc / s,
                   dmc - (1 - 0.8 * dc / s) * (0.92 + (0.0114 * dmc) ** 1.7))
    bui = np.maximum(bui, 0)
    fd = np.where(bui <= 80, 0.626 * bui ** 0.809 + 2,
                  1000 / (25 + 108.64 * np.exp(-0.023 * bui)))
    b = 0.1 * isi * fd
    fwi = np.where(b > 1, np.exp(2.72 * (0.434 * np.log(np.maximum(b, 1))) ** 0.647), b)
    return isi, bui, fwi


def add_fwi(w: pd.DataFrame) -> pd.DataFrame:
    """Add FWI_FEATURES to a table with cell, date, tmax, rhmin, wind, rain."""
    g = w.pivot(index="date", columns="cell", values=["tmax", "rhmin", "wind", "rain"])
    t, h, v, p = (g[c].to_numpy() for c in ["tmax", "rhmin", "wind", "rain"])
    h = np.clip(h, 1, 100)
    n = t.shape[1]
    f, d, c = np.full(n, 85.0), np.full(n, 6.0), np.full(n, 15.0)
    out = {k: np.empty_like(t) for k in FWI_FEATURES}
    for i, month in enumerate(g.index.month):
        f = next_ffmc(t[i], h[i], v[i], p[i], f)
        d = next_dmc(t[i], h[i], p[i], d, month)
        c = next_dc(t[i], p[i], c, month)
        for k, x in zip(FWI_FEATURES, (f, d, c, *indices(f, d, c, v[i]))):
            out[k][i] = x
    index = pd.MultiIndex.from_product([g.index, g["tmax"].columns], names=["date", "cell"])
    long = pd.DataFrame({k: x.ravel() for k, x in out.items()}, index).reset_index()
    return w.merge(long, on=["cell", "date"])
