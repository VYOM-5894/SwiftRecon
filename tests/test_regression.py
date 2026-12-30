import json

from swiftrecon.database import connect
from swiftrecon.engine import ledger, reconcile
from swiftrecon.ingest import ingest, parse, seed
from swiftrecon.report import totals


def test_priority_and_breakdowns():
    d = connect(":memory:")
    ingest(d, seed())
    reconcile(d)
    rows = ledger(d)
    assert list(totals(rows, "reason").values())[:3] == [288468, 242563, 135400]
    assert totals(rows, "carrier") == {
        "Delta": 268717,
        "Beacon": 262099,
        "Cobalt": 200864,
        "Atlas": 182751,
    }
    assert totals(rows, "category") == {
        "SLA": 531031,
        "Billing": 336400,
        "Operations": 35000,
        "Payable": 12000,
        "Unquantified": 0,
    }
    for k in ("carrier", "tier", "type", "confidence"):
        assert sum(totals(rows, k).values()) == 914431


def test_revision_and_schema():
    d = connect(":memory:")
    o = seed()["orders"][0]
    ingest(d, {"orders": [o]})
    assert (
        ingest(d, {"orders": [dict(o, revision=2, order_value="400")]})["accepted"] == 1
    )
    assert (
        json.loads(d.execute("select payload from orders").fetchone()[0])["order_value"]
        == 40000
    )
    assert ingest(d, {"orders": [dict(o, unknown="X")]})["quarantined"] == 1
    assert ingest(d, {"invoices": parse(b"{bad", True)})["quarantined"] == 1


def test_overlap():
    d = connect(":memory:")
    s = seed()
    o = dict(s["orders"][0], shipment_status="Cancelled", cancelled_at="2026-11-02")
    b = dict(s["invoices"][0], amount="250")
    ingest(d, {"orders": [o], "invoices": [b, b, dict(b, invoice_id="NEW")]})
    reconcile(d)
    assert [x["cents"] for x in ledger(d)] == [25000, 25000]
