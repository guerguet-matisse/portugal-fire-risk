import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import weather


def test_cells():
    f = pd.DataFrame({"fire_id": [1, 2, 3], "muni_code": [1, 1, 2], "district": "D",
                      "municipality": ["A", "A", "B"], "lat": [41.0, 41.1, 41.06],
                      "lon": [-8.0, -8.1, -8.04]})
    m = weather.municipalities(f)
    assert m.cell.tolist() == ["41.00_-8.00", "41.00_-8.00"]
    assert m.fires.tolist() == [2, 1]


def test_rate_limits(monkeypatch):
    ok = NS(status_code=200, ok=True, json=lambda: {"daily": {"time": ["2020-01-01"]}})
    replies = [NS(status_code=429, text="Minutely API request limit exceeded"), ok,
               NS(status_code=429, text="Daily API request limit exceeded")]
    waits = []
    monkeypatch.setattr(weather.requests, "get", lambda *a, **k: replies.pop(0))
    monkeypatch.setattr(weather.time, "sleep", waits.append)
    assert len(weather.fetch(41, -8, "2020-01-01", "2020-01-01")) == 1
    assert waits == [65]
    with pytest.raises(weather.DailyLimit):
        weather.fetch(41, -8, "2020-01-01", "2020-01-01")


def test_many_cells(monkeypatch):
    asked = []

    def reply(url, params):
        lats = params["latitude"].split(",")
        asked.append(len(lats))
        assert params["elevation"].split(",") == ["nan"] * len(lats)
        out = [{"daily": {"time": ["2020-01-01"], "x": [float(a)]}} for a in lats]
        return out if len(out) > 1 else out[0]

    monkeypatch.setattr(weather, "get_json", reply)
    cells = pd.DataFrame({"cell": [f"c{i}" for i in range(26)],
                          "cell_lat": [float(i) for i in range(26)], "cell_lon": -8.0})
    d = weather.get_daily_many("https://a.b/c", {"elevation": "nan"}, cells)
    assert asked == [25, 1]
    assert d.cell.tolist() == cells.cell.tolist() and d.x.tolist() == cells.cell_lat.tolist()
