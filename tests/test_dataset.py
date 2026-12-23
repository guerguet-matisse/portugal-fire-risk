import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dataset import FEATURES, build
from weather import VARS


def test_build():
    days = pd.date_range("2012-10-01", "2015-12-31")
    w = pd.DataFrame({"cell": "c", "date": days, **{v: 1.0 for v in VARS}})
    w.loc[w.date == "2014-06-01", "precipitation_sum"] = 0.0
    m = pd.DataFrame({"muni_code": [1], "municipality": ["A"], "lat": [41.0],
                      "lon": [-8.0], "cell": ["c"]})
    f = pd.DataFrame({"muni_code": 1, "area_ha": [5.0, 5.0, 0.1],
                      "date": pd.to_datetime(["2013-01-02", "2014-08-01", "2014-08-02"])})
    d = build(f, m, w).set_index("date")
    assert len(d) == 730 and d[FEATURES].notna().all().all()
    assert d.index[d.target == 1].tolist() == [pd.Timestamp("2014-08-01")]
    assert d.dry_days["2014-06-01"] == 1 and d.dry_days["2014-06-02"] == 0
    # 2014 history only knows the 2013 fire: this year's fire must not leak.
    assert abs(d.hist_rate["2014-08-01"] - 1 / 365) < 1e-9
