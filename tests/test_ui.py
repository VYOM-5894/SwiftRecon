from streamlit.testing.v1 import AppTest

from swiftrecon.database import connect
from swiftrecon.engine import BILL, SLA, groups, ledger, reconcile
from swiftrecon.ingest import ingest, seed
from swiftrecon.report import details, verified


def test_app(monkeypatch, tmp_path):
    monkeypatch.setenv("SWIFT_DB", str(tmp_path / "ui.db"))
    a = AppTest.from_file("../app.py", default_timeout=20).run()
    assert not a.exception and len(a.metric) >= 4
    a.selectbox[2].select("Billing overcharge").run()
    assert not a.exception and a.metric[1].value == "N/A"
    for p in a.radio[0].options:
        a.radio[0].set_value(p).run()
        assert not a.exception


def test_templates():
    d = connect(":memory:")
    ingest(d, seed())
    reconcile(d)
    for t in [BILL, SLA]:
        x = next(x for x in ledger(d) if x["type"] == t)
        a, b = details(x, groups(d)[x["order_id"]])
        assert x["order_id"] in b and verified(d, x["id"], (a, b))
        assert not verified(d, x["id"], (a, b + " $99"))
