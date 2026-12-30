import json
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal

from .database import KEY, R
from .ingest import dump, rounded

SLA, BILL, STALL, CHECK = (
    "SLA breach",
    "Billing overcharge",
    "Stalled shipment",
    "Orphan or conflict",
)
NEXT = {
    SLA: "Review the service credit and contact the customer.",
    BILL: "Request a carrier credit with the invoice evidence.",
    STALL: "Request a fresh scan and trace from dispatch.",
    CHECK: "Match source IDs and verify with operations before posting.",
}


def usd(n):
    return f"${Decimal(int(n)) / 100:,.2f}"


def groups(d):
    g = defaultdict(lambda: {t: [] for t in KEY})
    for t in KEY:
        for row in d.execute(f"select * from {t}"):
            g[row["order_id"]][t].append(json.loads(row["payload"]))
    for x in g.values():
        x["tracking_events"].sort(key=lambda e: (e["event_timestamp"], e["event_id"]))
        x["invoices"].sort(key=lambda b: (b["invoice_date"], b["invoice_id"]))
    return g


def trusted_events(g):
    if not g["orders"]:
        return g["tracking_events"]
    o = g["orders"][0]
    return [
        e
        for e in g["tracking_events"]
        if e["carrier_code"] == o["carrier_code"]
        and e["event_timestamp"] >= o["order_created_at"]
        and e["received_timestamp"] <= R["as_of"]
    ]


def reconcile(d):
    with d:
        d.execute("update exceptions set active=0")
        data = groups(d)
        conflicts = defaultdict(list)
        for r in d.execute(
            "select distinct source,id,payload from raw_records where result='conflicts'"
        ):
            x = json.loads(r["payload"])
            o = x["order_id"].strip()
            data[o]
            conflicts[o].append((r["source"], r["id"], x))
        for o, g in data.items():
            order = next(iter(g["orders"]), {})
            events = g["tracking_events"]
            bills = g["invoices"]
            tier = order.get("customer_tier", "Unknown")
            carrier = order.get("carrier_code")
            status = order.get("shipment_status")
            cancelled = status == "Cancelled"
            refs = dump({t: [x[k] for x in g[t]] for t, k in KEY.items()})

            def issue(
                code,
                kind,
                reason,
                n=0,
                rule="No defensible amount",
                category="Unquantified",
                bill=None,
                c=None,
                *,
                o=o,
                carrier=carrier,
                tier=tier,
                refs=refs,
            ):
                key = f"{o}:{code}"
                name = c or (bill and bill["carrier_code"]) or carrier
                d.execute(
                    """insert into exceptions(id,order_id,carrier,tier,type,reason,active) values(?,?,?,?,?,?,1)
    on conflict(id) do update set active=1,reason=excluded.reason,carrier=excluded.carrier,tier=excluded.tier""",
                    (key, o, name, tier, kind, reason),
                )
                d.execute(
                    "insert or replace into financial_exposure values(?,?,?,?,?,?,?,?,?,?)",
                    (
                        key,
                        key,
                        o,
                        bill and bill["invoice_id"],
                        name,
                        category,
                        n,
                        rule,
                        refs,
                        {
                            "Billing": "Confirmed",
                            "SLA": "Estimated",
                            "Operations": "Estimated",
                            "Payable": "Unverified",
                            "Unquantified": "Unquantified",
                        }[category],
                    ),
                )

            for t, k, x in conflicts[o]:
                issue(
                    f"collision-{t}-{k}",
                    CHECK,
                    f"{t} • {k} has conflicting versions",
                    c=x["carrier_code"].strip(),
                )
            for e in events:
                if not order or e["carrier_code"] != carrier:
                    issue(
                        "scan-" + e["event_id"],
                        CHECK,
                        e["event_id"]
                        + (
                            " has no ERP order"
                            if not order
                            else " carrier differs from ERP"
                        ),
                        c=e["carrier_code"],
                    )
            if order:
                for e in events:
                    if (
                        e["carrier_code"] == carrier
                        and e["event_timestamp"] < order["order_created_at"]
                    ):
                        issue(
                            "scan-" + e["event_id"],
                            CHECK,
                            e["event_id"] + " predates ERP creation",
                        )
            events = trusted_events(g)
            delivered = next(
                (
                    x["event_timestamp"]
                    for x in events
                    if x["event_type"] == "Delivered"
                ),
                None,
            )
            last = events[-1] if events else None
            if order:
                if (
                    (
                        delivered
                        and (
                            cancelled
                            or status != "Delivered"
                            or any(
                                e["event_timestamp"] >= delivered
                                and e["event_type"] != "Delivered"
                                for e in events
                            )
                        )
                    )
                    or (not delivered and status == "Delivered")
                    or (
                        cancelled
                        and last
                        and last["event_timestamp"] > order["cancelled_at"]
                    )
                ):
                    issue(
                        "status",
                        CHECK,
                        f"ERP {status}, delivery {delivered or 'unavailable'}, last scan {last and last['event_type']}",
                    )
                if not cancelled:
                    if (delivered or status != "Delivered") and (
                        delivered or R["as_of"]
                    ) > order["promised_delivery_at"]:
                        pct = Decimal(R["sla"][tier])
                        issue(
                            "sla",
                            SLA,
                            "Delivered late"
                            if delivered
                            else "Promise passed without delivery scan",
                            rounded(order["order_value"] * pct),
                            f"{usd(order['order_value'])} × {pct:.0%}",
                            "SLA",
                        )
                    if (
                        last
                        and not delivered
                        and status != "Delivered"
                        and datetime.fromisoformat(R["as_of"])
                        - datetime.fromisoformat(last["event_timestamp"])
                        > timedelta(hours=R["hours"])
                    ):
                        issue(
                            "stall",
                            STALL,
                            f"No scan for over {R['hours']} hours",
                            R["stall"][tier] * 100,
                            f"{tier} trace allowance",
                            "Operations",
                        )
            paid = None
            for b in bills:
                i = b["invoice_id"]
                amount = b["amount"]
                if not order or carrier != b["carrier_code"]:
                    issue(
                        "match-" + i,
                        CHECK,
                        "Missing ERP order"
                        if not order
                        else "Invoice carrier differs from ERP",
                        amount if b["charge_type"] == "Freight" else 0,
                        "Unmatched freight only",
                        "Payable" if b["charge_type"] == "Freight" else "Unquantified",
                        b,
                    )
                    continue
                if b["charge_type"] != "Freight":
                    continue
                rate = order["contracted_shipping_rate"]
                tol = max(R["floor"] * 100, rounded(rate * Decimal(R["percent"])))
                if cancelled or paid:
                    issue(
                        "bill-" + i,
                        BILL,
                        "Cancelled order billed"
                        if cancelled
                        else "Duplicate freight charge",
                        amount,
                        (
                            "Full invoice, zero freight due"
                            if cancelled
                            else f"Full invoice after {paid}, zero additional freight due"
                        ),
                        "Billing",
                        b,
                    )
                elif amount - rate > tol:
                    issue(
                        "bill-" + i,
                        BILL,
                        "Freight exceeds contract",
                        amount - rate,
                        f"{usd(amount)} − {usd(rate)} exceeds {usd(tol)} tolerance",
                        "Billing",
                        b,
                    )
                paid = i


def ledger(d):
    return [
        dict(x)
        for x in d.execute(
            """select e.*,f.invoice_id,f.cents,f.confidence,f.category,f.rule,f.refs from exceptions e join financial_exposure f on e.id=f.exception_id where active order by cents desc,id"""
        )
    ]
