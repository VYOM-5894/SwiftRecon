import json

import pytest
from streamlit.testing.v1 import AppTest

from swiftrecon.database import connect
from swiftrecon.engine import groups, ledger, reconcile
from swiftrecon.ingest import ingest, money, normalize, parse, seed
from swiftrecon.ops import act, replay
from swiftrecon.report import details, eligible


def test_numeric_euro():
    b = dict(seed()["invoices"][0], currency="EUR", amount=1.234)
    row = parse(json.dumps(b).encode(), True)[0]
    assert normalize("invoices", row)["amount"] == 136
    assert normalize("invoices", dict(row, amount="1.234"))["amount"] == 135740
    with pytest.raises(ValueError):
        money("999999999999999999", "USD")


def test_cutoff_and_wrong_carrier():
    d = connect(":memory:")
    s = seed()
    o = dict(s["orders"][0], shipment_status="InTransit")
    e = s["tracking_events"]
    counts = ingest(
        d,
        {
            "orders": [o, dict(o, order_id="NEXT", promised_delivery_at="2026-12-20")],
            "tracking_events": [
                e[0],
                dict(e[3], carrier_code="Atlas"),
                dict(e[3], event_id="future", received_timestamp="2026-12-03"),
            ],
        },
    )
    reconcile(d)
    rows = {x["id"]: x for x in ledger(d)}
    assert "S001:sla" in rows and "S001:stall" in rows
    assert counts["quarantined"] == 1
    assert eligible(groups(d), {}) == 1
    assert "PickedUp" in details(rows["S001:sla"], groups(d)["S001"])[1]


def test_replay_identity():
    d = connect(":memory:")
    ingest(d, seed())
    key = d.execute(
        "select quarantine_id from quarantine where source_record_id='BADAMT'"
    ).fetchone()[0]
    assert replay(d, key, json.dumps(seed()["invoices"][0])) != "Resolved"


def test_reordered_repeat_and_orphan_match():
    d = connect(":memory:")
    s = seed()
    ingest(d, {"invoices": s["invoices"][:2]})
    reconcile(d)
    assert sum(x["cents"] for x in ledger(d)) == 22000
    ingest(
        d,
        {
            "orders": s["orders"][:2],
            "invoices": s["invoices"][:2][::-1],
            "tracking_events": s["tracking_events"][:8][::-1],
        },
    )
    reconcile(d)
    assert not any(x["cents"] for x in ledger(d))
    assert d.execute("select count(*) from invoices").fetchone()[0] == 2


def test_filters_and_actions(monkeypatch, tmp_path):
    path = tmp_path / "review.db"
    monkeypatch.setenv("SWIFT_DB", str(path))
    a = AppTest.from_file("../app.py", default_timeout=25).run()

    def button(label):
        next(b for b in a.button if b.label == label).click().run()
        assert not a.exception

    a.selectbox[0].select("Beacon").run()
    assert a.metric[0].value == "$2,620.99"
    a.selectbox[1].select("Enterprise").run()
    a.selectbox[2].select("SLA breach").run()
    assert a.metric[1].value == "37.5%"
    button("Reset")
    assert a.metric[0].value == "$9,144.31"
    a.selectbox[2].select("Billing overcharge").run()
    button("Escalate")
    a.selectbox[3].select("Escalated").run()
    assert a.metric[2].value == "1"
    button("Approve Dispute")
    button("Reset")
    a.selectbox[3].select("Approved").run()
    button("Mark Resolved")
    a.radio[0].set_value("Data Ingestion").run()
    button("Simulate dirty feed")
    assert a.metric[0].value == "$9,144.31"
    assert a.metric[1].value == "$9,503.53"
    assert a.metric[2].value == "$359.22"
    assert len(a.dataframe[0].value) == 3
    assert any("timestamp" in w.value for w in a.warning)
    button("Simulate dirty feed")
    assert a.metric[2].value == "$0.00"
    assert "duplicate batch skipped" in a.success[0].value
    a.radio[0].set_value("Quarantine Center").run()
    d = connect(path)
    assert d.execute("select count(*) from audit_log").fetchone()[0] == 3
    assert d.execute("select count(*) from ingestion_batches").fetchone()[0] == 2
    k = d.execute(
        "select quarantine_id from quarantine where source_record_id='BADTIME'"
    ).fetchone()[0]
    a.selectbox[0].select(k).run()
    a.text_area[0].input(a.text_area[0].value.replace("oops", "2026-11-05")).run()
    button("Validate")
    button("Replay correction")
    assert a.metric[1].label == "After"
    assert "Resolved history" in a.expander[-1].label
    assert any("oops" in code.value for code in a.code)
    assert any("2026-11-05" in code.value for code in a.code)
    assert (
        d.execute(
            "select status from quarantine where quarantine_id=?", (k,)
        ).fetchone()[0]
        == "Resolved"
    )


def test_rollback_and_stale_credit():
    d = connect(":memory:")

    def fail(_):
        raise RuntimeError("Interrupted")

    with pytest.raises(RuntimeError):
        ingest(d, seed(), reconcile_batch=fail)
    assert d.execute("select count(*) from ingestion_batches").fetchone()[0] == 0
    ingest(d, seed(), reconcile_batch=reconcile)
    case = next(x for x in ledger(d) if x["id"] == "S007:bill-I007")
    order = dict(seed()["orders"][6], revision=2, contracted_shipping_rate="160")
    ingest(d, {"orders": [order]}, reconcile_batch=reconcile)
    with pytest.raises(ValueError):
        act(d, case, "Mark Resolved", "stale amount", 1400)
    assert not d.execute("select * from audit_log").fetchone()
