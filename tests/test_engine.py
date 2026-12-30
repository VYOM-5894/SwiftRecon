from swiftrecon.database import connect
from swiftrecon.engine import BILL, CHECK, SLA, STALL, ledger, reconcile
from swiftrecon.ingest import ingest, seed


def test_seed():
    d = connect(":memory:")
    ingest(d, seed())
    reconcile(d)
    rows = ledger(d)
    reconcile(d)
    assert rows == ledger(d)
    assert {x["type"] for x in rows} == {BILL, SLA, CHECK, STALL}
    a = {x["id"]: x["cents"] for x in rows}
    assert a["S007:bill-I007"] == 1400 and a["S001:bill-B0"] == 10000
    assert a["S096:bill-I096"] == 8000 and "S096:sla" not in a
    assert a["S081:stall"] == 7500 and "S081:sla" in a
    assert "S005:stall" not in a and "S005:sla" in a and "S015:sla" in a
    assert a["Unknown:scan-X"] == 0 and a["Unknown2:match-Y"] == 12000
    assert "S001:status" in a and "S004:status" not in a
    assert "S001:collision-tracking_events-E1-1" in a
    assert (
        sum(a.values())
        == d.execute("select sum(cents) from financial_exposure").fetchone()[0]
    )


def test_boundaries():
    s = seed()
    for seconds, charge, want in [
        ("59", "101", {"S001:sla": 2000}),
        ("58", "101.01", {"S001:sla": 2000, "S001:stall": 2500, "S001:bill-I001": 101}),
    ]:
        d = connect(":memory:")
        ingest(
            d,
            {
                "orders": [
                    dict(
                        s["orders"][0], order_value="1000", shipment_status="InTransit"
                    )
                ],
                "tracking_events": [
                    dict(
                        s["tracking_events"][1],
                        event_timestamp="2026-11-28T23:59:" + seconds,
                        received_timestamp="2026-11-29",
                    )
                ],
                "invoices": [dict(s["invoices"][0], amount=charge)],
            },
        )
        reconcile(d)
        assert {x["id"]: x["cents"] for x in ledger(d)} == want
