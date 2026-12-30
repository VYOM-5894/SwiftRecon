import re

from .database import KEY
from .engine import BILL, reconcile
from .ingest import accept, decode_json, normalize, seed


def audit(d, key, old, new, note, cents=0):
    d.execute(
        "insert into audit_log(subject,previous,current,actor,notes,recovered_cents) values(?,?,?,'Demo operator',?,?)",
        (key, old, new, note, cents),
    )


def replay(d, key, text):
    with d:
        d.execute("begin immediate")
        q = d.execute(
            "select * from quarantine where quarantine_id=? and status='Open'", (key,)
        ).fetchone()
        if not q:
            return "Already resolved"
        try:
            row = decode_json(text)
            t = q["source_system"]
            original = q["source_record_id"].strip()
            corrected = normalize(t, row)
            if (
                original
                and original != corrected[KEY[t]]
                and re.fullmatch("[A-Za-z0-9_-]{1,64}", original)
            ):
                raise ValueError("Correction must retain original source ID")
            result = accept(d, t, row)
            if result == "conflicts":
                raise ValueError("Conflicting identifier")
        except (ValueError, RecursionError) as e:
            d.execute(
                "update quarantine set replay_attempts=replay_attempts+1,corrected_payload=?,exact_error_reason=? where quarantine_id=?",
                (text, str(e), key),
            )
            audit(d, f"Q{key}", "Open", "Open", str(e))
            return str(e)
        d.execute(
            "update quarantine set replay_attempts=replay_attempts+1,corrected_payload=?,status='Resolved',resolved_at=current_timestamp where quarantine_id=?",
            (text, key),
        )
        audit(d, f"Q{key}", "Open", "Resolved", result)
        reconcile(d)
        return "Resolved"


def options(x):
    if x["status"] == "Resolved":
        return {}
    a = {"Mark Resolved": "Resolved"}
    if x["status"] == "Open":
        a["Escalate"] = "Escalated"
    if x["type"] == BILL and x["status"] != "Approved":
        a["Approve Dispute"] = "Approved"
    return a


def act(d, x, label, note, cents=0):
    with d:
        if (
            label not in options(x)
            or cents < 0
            or (
                cents
                and (
                    not note.strip()
                    or x["type"] != BILL
                    or label != "Mark Resolved"
                    or cents > x["cents"]
                )
            )
        ):
            raise ValueError(
                "Invalid transition or unsupported recovery. Supply evidence and stay within the dispute."
            )
        new = options(x)[label]
        if not d.execute(
            "update exceptions set status=? where id=? and status=? and active=1 and reason=? and exists(select 1 from financial_exposure where exception_id=exceptions.id and cents=? and rule=?)",
            (new, x["id"], x["status"], x["reason"], x["cents"], x["rule"]),
        ).rowcount:
            raise ValueError("Stale action. Refresh first.")
        audit(d, x["id"], x["status"], new, note, cents)


def dirty():
    s = seed()
    o = s["orders"][3].copy()
    o["promised_date"] = o.pop("promised_delivery_at")
    o["order_id"] = "SIM"
    o["shipment_status"] = "InTransit"
    e = s["tracking_events"][0]
    return {
        "orders": [o],
        "tracking_events": [
            e,
            dict(e, event_id="SIM1", event_timestamp="bad"),
            dict(e, event_id="SIM2", order_id="LOST"),
            dict(
                e,
                event_id="SIM3",
                event_timestamp="2026-11-02",
                received_timestamp="2026-11-28",
            ),
        ],
        "invoices": [
            dict(s["invoices"][3], invoice_id="SIM4", amount="300", order_id="SIM")
        ],
    }
