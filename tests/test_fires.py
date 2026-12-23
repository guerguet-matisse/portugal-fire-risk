import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import clean, parse

REC = """<CODIGO id="{id}"><DISTRITO>Aveiro</DISTRITO><TIPO>Florestal</TIPO><ANO>2021</ANO>
<AREATOTAL>1.5</AREATOTAL><NCCO>{id}</NCCO><CONCELHO>Águeda </CONCELHO><INE>10402</INE>
<DIA>5</DIA><MES>1</MES><LAT>{lat}</LAT><LON>-8.1</LON><TIPOCAUSA>Negligente</TIPOCAUSA></CODIGO>"""


def xml(*recs):
    body = "".join(REC.format(id=i, lat=lat) for i, lat in recs)
    return f'<?xml version="1.0" encoding="utf-8"?><R>{body}</R>'.encode()


def test_clean():
    df = clean(parse(xml((1, 40.9), (1, 40.9), (2, 0))))
    assert len(df) == 2  # duplicate removed
    assert df.muni_code.tolist() == [104, 104]
    assert df.municipality[0] == "Águeda"
    assert str(df.date[0].date()) == "2021-01-05"
    assert df.lat.isna().tolist() == [False, True]  # impossible coordinate


def test_no_data():
    assert parse(b"Sistema sem dados!...").empty
