import json

import pytest

from swiftrecon.database import connect
from swiftrecon.engine import BILL, ledger, reconcile
from swiftrecon.ingest import ingest, seed
from swiftrecon.ops import act, dirty, replay


def setup():
    d = connect(":memory:")
    ingest(d, seed())
    reconcile(d)
    return d


def test_dirty():
    d = setup()
    assert ingest(d, dirty()) == {
        "received": 6,
        "accepted": 4,
        "duplicates": 1,
        "quarantined": 1,
        "conflicts": 0,
    }
    assert not ingest(d, dirty())["received"]
    reconcile(d)
    assert any(x["id"] == "SIM:bill-SIM4" and x["cents"] == 22000 for x in ledger(d))


def test_replay():
    d = setup()
    q = d.execute(
        "select * from quarantine where source_record_id='BADTIME'"
    ).fetchone()
    k = q["quarantine_id"]
    raw = q["raw_payload"]
    assert "timestamp" in replay(d, k, raw)
    assert (
        replay(d, k, json.dumps(dict(json.loads(raw), event_timestamp="2026-11-05")))
        == "Resolved"
    )
    assert replay(d, k, raw) == "Already resolved"
    assert tuple(
        d.execute(
            "select raw_payload,replay_attempts from quarantine where quarantine_id=?",
            (k,),
        ).fetchone()
    ) == (raw, 2)


def test_actions():
    d = setup()

    def first():
        return next(x for x in ledger(d) if x["type"] == BILL)

    x = first()
    act(d, x, "Escalate", "check")
    with pytest.raises(ValueError):
        act(d, x, "Escalate", "")
    act(d, first(), "Approve Dispute", "verified")
    with pytest.raises(ValueError):
        act(d, first(), "Mark Resolved", "", 100)
    act(d, first(), "Mark Resolved", "credit #42", 100)
    reconcile(d)
    assert first()["status"] == "Resolved"
    assert tuple(
        d.execute("select count(*),sum(recovered_cents) from audit_log").fetchone()
    ) == (3, 100)
