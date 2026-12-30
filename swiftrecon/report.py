from .database import R
from .engine import BILL, SLA, STALL, groups, ledger, trusted_events, usd


def explanation(x, delivered, last, promise):
    if x["type"] == SLA:
        if delivered:
            return (
                "The delivery scan is later than the promise. The scans do not establish why. "
                "Account team: confirm the delivery time and credit terms before issuing a credit."
            )
        timing = ""
        if last:
            timing = (
                "The latest scan came after the deadline. "
                if last["event_timestamp"] > promise
                else "The last scan was at or before the deadline. "
            )
        return (
            timing
            + "No trusted delivery scan confirms arrival by the reporting cutoff. "
            "The shipment may still be in transit or a scan may be missing. "
            f"Dispatch: ask {x['carrier']} for proof of delivery or a current location. "
            "Customer Support: share the verified update."
        )
    if x["type"] == BILL:
        return {
            "Duplicate freight charge": "Finance: match both invoices to shipment documents. Ask for a credit unless the carrier can show a separate shipment.",
            "Cancelled order billed": "Finance: check the cancellation time and any permitted fees before disputing the full charge.",
            "Freight exceeds contract": "Finance: check the rate card and supporting documents, then dispute the excess above the contract rate.",
        }[x["reason"]]
    if x["type"] == STALL:
        return "Dispatch: request a fresh scan. A gap in tracking does not prove the shipment stopped moving."
    if x["category"] == "Payable":
        return "Finance: hold this invoice for matching. The full freight amount is at risk until the order and carrier are verified."
    return "Operations: compare the source records before posting. An unknown amount is excluded from the total."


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
{explanation(x, actual != "unavailable", last, promise)}"""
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

We’re checking the delivery of order {o}. The promised time was {promise}. Our last carrier update was {status} at {scan}. Delivery scan: {actual}.

{"We will review your service terms and follow up about any applicable credit." if actual != "unavailable" else "We will request a trace from the carrier and contact you when we have a verified update."}

SwiftShip Operations"""
    return text, mail


def impact(before, after):
    old, new = ({x["id"]: x for x in rows} for rows in (before, after))
    changes = []
    for key in sorted(old.keys() | new.keys()):
        # A new scan updates order-wide references on unrelated sibling cases.
        if (
            key in old
            and key in new
            and all(
                old[key][field] == value
                for field, value in new[key].items()
                if field != "refs"
            )
        ):
            continue
        changes.append(
            {
                "Exception": key,
                "Change": "Added"
                if key not in old
                else "Removed"
                if key not in new
                else "Updated",
                "Reason": (new.get(key) or old[key])["reason"],
                "Before": usd(old[key]["cents"]) if key in old else "—",
                "After": usd(new[key]["cents"]) if key in new else "—",
            }
        )
    return sum(x["cents"] for x in before), sum(x["cents"] for x in after), changes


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
