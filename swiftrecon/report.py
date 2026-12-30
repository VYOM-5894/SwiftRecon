from .database import R
from .engine import BILL, NEXT, SLA, STALL, groups, ledger, trusted_events, usd


def details(x, g):
    o = x["order_id"]
    erp = next(iter(g["orders"]), {})
    events = trusted_events(g)
    last = events[-1] if events else {}
    actual = next(
        (e["event_timestamp"] for e in events if e["event_type"] == "Delivered"),
        "unavailable",
    )
    bill = next(
        (b for b in g["invoices"] if b["invoice_id"] == x["invoice_id"]),
        next((b for b in g["invoices"] if b["charge_type"] == "Freight"), {}),
    )
    rate = usd(erp["contracted_shipping_rate"]) if erp else "unavailable"
    inv = f"{bill['invoice_id']} for {usd(bill['amount'])}" if bill else "unavailable"
    promise = erp.get("promised_delivery_at", "unavailable")
    scan = last.get("event_timestamp", "unavailable")
    status = last.get("event_type", "No scan")
    text = f"""{o} · {x["carrier"]} · {x["tier"]} — {x["reason"]}.
Promised {promise}. Delivered {actual}. Last scan {status} at {scan}.
Invoice {inv}. Contract {rate}. {x["confidence"]} exposure {usd(x["cents"])} ({x["rule"]}).
Underlying cause unverified. {NEXT[x["type"]]}"""
    mail = ""
    if x["type"] == BILL:
        mail = f"""Subject: Freight dispute for {o} / {bill["invoice_id"]}

Hello {x["carrier"]} billing team,

For order {o}, we received invoice {inv} against a shipping rate of {rate} (USD equivalents). Our records show: {x["reason"]}. {x["rule"]}. We dispute {usd(x["cents"])}.

Please issue a credit or share supporting shipment evidence for review.

SwiftShip Billing"""
    elif x["type"] in (STALL, SLA):
        mail = f"""Subject: Shipment update for {o}

Hello,

We’re sorry for the delay with order {o}. The promised time was {promise}. Our last carrier update was {status} at {scan}. Delivery scan: {actual}.

{"We will review your service terms and follow up about any applicable credit." if actual != "unavailable" else "We will request a trace from the carrier and contact you when we have a verified update."}

SwiftShip Operations"""
    return text, mail


def verified(d, key, pair):
    row = next((x for x in ledger(d) if x["id"] == key), None)
    return bool(row and details(row, groups(d)[row["order_id"]]) == pair)


def totals(rows, field):
    out = {}
    for x in rows:
        out[x[field]] = out.get(x[field], 0) + x["cents"]
    return dict(sorted(out.items(), key=lambda p: -p[1]))


def eligible(data, filters):
    return sum(
        o["shipment_status"] != "Cancelled"
        and (
            any(e["event_type"] == "Delivered" for e in trusted_events(g))
            or (
                o["shipment_status"] != "Delivered"
                and o["promised_delivery_at"] < R["as_of"]
            )
        )
        and filters.get("carrier", o["carrier_code"]) == o["carrier_code"]
        and filters.get("tier", o["customer_tier"]) == o["customer_tier"]
        for g in data.values()
        for o in g["orders"]
    )
