"""Independent November fixture check. No production converters or aggregation helpers."""

import csv
import json
from datetime import datetime, timedelta
from decimal import Decimal

from swiftrecon.database import DATA, connect
from swiftrecon.engine import groups, ledger, reconcile
from swiftrecon.ingest import ingest, seed
from swiftrecon.report import details


def test_source_to_ledger():
    raw = DATA / "raw"
    with (raw / "erp_orders.csv").open(encoding="utf8") as f:
        orders = {r["order_id"]: r for r in csv.DictReader(f) if r["carrier_code"]}
    with (raw / "billing_ledger.csv").open(encoding="utf8") as f:
        bills = {
            r["invoice_id"]: r
            for r in csv.DictReader(f)
            if r["amount"] != "-abc" and r["charge_type"] == "Freight"
        }
    scans = json.loads((raw / "tracking_events.json").read_text())
    d = connect(":memory:")
    ingest(d, seed())
    reconcile(d)
    actual = ledger(d)
    expected = {}
    cutoff = datetime.fromisoformat("2026-11-30T23:59:59Z")
    for o, r in orders.items():
        if r["shipment_status"] == "Cancelled":
            continue
        events = [
            (datetime.fromisoformat(s["event_timestamp"]), s["event_type"])
            for s in scans
            if s["order_id"] == o
            and s["carrier_code"] == r["carrier_code"]
            and s["event_timestamp"] != "oops"
        ]
        delivery = min(
            (when for when, kind in events if kind == "Delivered"), default=None
        )
        enterprise = r["customer_tier"] == "Enterprise"
        if (delivery or cutoff) > datetime.fromisoformat(r["promised_delivery_at"]):
            expected[o + ":sla"] = int(
                Decimal(r["order_value"][1:].replace(",", ""))
                * (5 if enterprise else 2)
            )
        if not delivery and cutoff - max(events)[0] > timedelta(days=2):
            expected[o + ":stall"] = 7500 if enterprise else 2500
    for i, b in bills.items():
        o = b["order_id"]
        amount = int(
            Decimal(b["amount"].strip("€").replace(",", "."))
            * (110 if b["currency"] == "EUR" else 100)
        )
        if o not in orders:
            expected[o + ":match-" + i] = amount
            continue
        rate = int(orders[o]["contracted_shipping_rate"]) * 100
        if i.startswith("B") or orders[o]["shipment_status"] == "Cancelled":
            expected[o + ":bill-" + i] = amount
        elif amount - rate > max(100, rate // 100):
            expected[o + ":bill-" + i] = amount - rate
    assert {x["id"]: x["cents"] for x in actual if x["cents"]} == expected
    data = groups(d)
    for x in actual[:3]:
        o = x["order_id"]
        text, mail = details(x, data[o])
        b = bills["I" + o[1:]]
        assert b["invoice_id"] in text
        assert f"Invoice {b['invoice_id']} for ${b['amount']}.00" in text
        assert f"Contract ${orders[o]['contracted_shipping_rate']}.00" in text
        assert o in mail and "20 November 2026 at 12:00 UTC" in mail
        assert orders[o]["customer_name"] in mail and orders[o]["carrier_code"] in mail
    assert "10 November 2026 at 08:00 UTC" in details(actual[0], data["S087"])[1]
    carrier = next(x for x in actual if x["type"] == "Billing overcharge")
    draft = details(carrier, data[carrier["order_id"]])[1]
    for token in ("S098", "I098", "Cobalt", "$316.00", "$120.00", "dispute $316.00"):
        assert token in draft
