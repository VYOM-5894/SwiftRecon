import pytest

from swiftrecon.database import connect
from swiftrecon.engine import groups, ledger, reconcile
from swiftrecon.ingest import ingest, seed
from swiftrecon.report import details, impact, verified


@pytest.fixture(scope="module")
def db():
    d = connect(":memory:")
    ingest(d, seed(), reconcile_batch=reconcile)
    yield d
    d.close()


@pytest.mark.parametrize(
    "key,field",
    [
        ("S098:bill-I098", "S098"),
        ("S098:bill-I098", "I098"),
        ("S098:bill-I098", "Cobalt"),
        ("S098:bill-I098", "for $316.00"),
        ("S098:bill-I098", "dispute $316.00"),
        ("S098:bill-I098", "$120.00"),
        ("S087:sla", "10 November 2026 at 08:00 UTC"),
        ("S087:sla", "20 November 2026 at 12:00 UTC"),
        ("S087:sla", "Partner 87"),
        ("S087:sla", "Delta"),
        ("S075:sla", "23 November 2026 at 08:00 UTC"),
    ],
)
def test_reject_altered_draft(db, key, field):
    case = next(x for x in ledger(db) if x["id"] == key)
    diagnosis, mail = details(case, groups(db)[case["order_id"]])
    assert field in mail
    assert verified(db, key, (diagnosis, mail))
    assert not verified(db, key, (diagnosis, mail.replace(field, "incorrect", 1)))


def test_diagnosis_uses_event_time_and_contract(db):
    data = groups(db)
    first, second, third = ledger(db)[:3]
    for case, order, rule in [
        (first, "S087", "$9,539.00 × 5%"),
        (second, "S093", "$8,352.00 × 5%"),
        (third, "S081", "$7,188.00 × 5%"),
    ]:
        assert case["order_id"] == order
        text, mail = details(case, data[order])
        assert rule in text and "proof of delivery" in text
        assert (
            "after the deadline" if order == "S093" else "before the deadline"
        ) in text
        assert "20 November 2026 at 12:00 UTC" in mail


def test_impact_tracks_ids_even_when_total_unchanged(db):
    a, b = ledger(db)[:2]
    before, after, changes = impact(
        [a, b], [dict(a, reason="revised"), dict(b, id="replacement")]
    )
    assert before == after == 89455
    assert {c["Change"] for c in changes} == {"Added", "Removed", "Updated"}
    assert not impact([a, b], [b, a])[2]
    assert not impact([a], [dict(a, refs="new order evidence")])[2]


def test_rolled_up_amounts_do_not_double_count(db):
    rows = ledger(db)
    assert len({r["id"] for r in rows}) == len(rows) == 79
    assert sum(r["cents"] for r in rows if r["order_id"] == "S087") == 47695 + 7500
    assert [r["cents"] for r in rows if r["invoice_id"] == "I098"] == [31600]
    assert (
        len([r for r in rows if r["category"] == "Unquantified" and not r["cents"]])
        == 6
    )
