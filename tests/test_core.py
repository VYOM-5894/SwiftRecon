import json

import pytest

from swiftrecon.database import DATA, connect
from swiftrecon.ingest import ingest, money, seed, utc


@pytest.fixture
def db(tmp_path):
    d = connect(tmp_path / "test.db")
    yield d
    d.close()


def test_load(db):
    s = seed()
    a = ingest(db, s)
    assert a == {
        "received": 598,
        "accepted": 591,
        "duplicates": 3,
        "conflicts": 1,
        "quarantined": 3,
    }
    assert not ingest(db, s)["received"]
    faults = json.loads((DATA / "faults.json").read_text())
    for key, result in [("invalid", "quarantined"), ("duplicates", "duplicates")]:
        assert set(faults[key]) == {
            r[0]
            for r in db.execute("select id from raw_records where result=?", (result,))
        }
    assert db.execute("select count(*) from orders").fetchone()[0] == 100


def test_formats():
    assert utc("2026/11/01") == utc("2026-11-01T02:00:00+02:00")
    assert money("€1.234,50", "EUR") == 135795
    assert money("$1,000.005", "USD") == 100001
    with pytest.raises(ValueError):
        utc("01/02/2026")
    with pytest.raises(ValueError):
        money("1", "GBP")
