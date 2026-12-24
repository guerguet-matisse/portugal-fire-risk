import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fwi import indices, next_dc, next_dmc, next_ffmc


def test_reference_day():
    """First day of the Van Wagner & Pickett (1985) reference table."""
    t, h, w, p = (np.array([x]) for x in (17.0, 42.0, 25.0, 0.0))
    f = next_ffmc(t, h, w, p, np.array([85.0]))
    d = next_dmc(t, h, p, np.array([6.0]), 4)
    c = next_dc(t, p, np.array([15.0]), 4)
    got = [x.item() for x in (f, d, c, *indices(f, d, c, w))]
    assert np.allclose(got, [87.7, 8.5, 19.0, 10.9, 8.5, 10.1], atol=0.06)
