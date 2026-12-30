import csv
import json
import random

from swiftrecon.database import DATA, R

rng = random.Random(894)
orders = []
events = []
bills = []
for n in range(1, 101):
    o = f"S{n:03}"
    c = list(R["rates"])[n % 4]
    rate = R["rates"][c]
    status = "Cancelled" if n > 95 else "InTransit" if n > 80 else "Delivered"
    orders.append(
        {
            "order_id": o,
            "customer_id": f"C{n}",
            "customer_name": f"Partner {n}",
            "customer_tier": "Enterprise" if n % 3 == 0 else "Standard",
            "order_created_at": "2026/11/01",
            "promised_delivery_at": "2026-11-20T12:00:00Z",
            "order_value": f"${rng.randrange(1000, 9900):,}.00",
            "currency": "USD",
            "carrier_code": c,
            "shipment_status": status,
            "contracted_shipping_rate": str(rate),
            "cancelled_at": "2026-11-03" if n > 95 else "",
        }
    )
    if n <= 95:
        for j, s in enumerate(
            ["PickedUp", "InTransit", "OutForDelivery" if n <= 80 else "Delayed"]
            + (["Delivered"] if n <= 80 else [])
        ):
            day = [4, 6, 10 if n <= 88 else 30, 23 if n % 5 == 0 else 18][j]
            events.append(
                {
                    "event_id": f"E{n}-{j}",
                    "order_id": o,
                    "carrier_code": c,
                    "event_type": s,
                    "event_timestamp": f"2026-11-{day:02}T10:00:00+02:00",
                    "received_timestamp": f"2026-11-{12 if j == 1 else day:02}T11:00:00Z",
                    "location": "Hub West",
                    "raw_payload": {"scan": j},
                }
            )
    bills.append(
        {
            "invoice_id": f"I{n:03}",
            "order_id": o,
            "carrier_code": c,
            "invoice_date": "2026-11-29",
            "amount": "€100,00"
            if n % 10 == 0
            else str(rate + (n * 2 if n % 7 == 0 else 0)),
            "currency": "EUR" if n % 10 == 0 else "USD",
            "charge_type": "Freight",
            "shipment_reference": o,
        }
    )
for n in range(20):
    bills.append(
        dict(
            bills[n],
            invoice_id=f"B{n}",
            invoice_date="2026-11-30",
            charge_type="Freight" if n < 12 else "Refund",
        )
    )
orders.extend([orders[0], dict(orders[1], order_id="BAD", carrier_code="")])
events.extend(
    [
        events[0],
        dict(events[1], location="East"),
        dict(events[1], event_id="X", order_id="Unknown"),
        dict(events[1], event_id="BADTIME", event_timestamp="oops"),
        dict(events[1], event_id="M", carrier_code="Delta"),
    ]
)
for i in (0, 4, 8):
    events.append(
        dict(
            events[i],
            event_id=f"L{i}",
            event_timestamp="2026-11-24",
            received_timestamp="2026-11-25",
        )
    )
bills.extend(
    [
        bills[0],
        dict(bills[1], invoice_id="Y", order_id="Unknown2"),
        dict(bills[2], invoice_id="BADAMT", amount="-abc"),
    ]
)
raw = DATA / "raw"
for name, rows in [("erp_orders", orders), ("billing_ledger", bills)]:
    with (raw / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
(raw / "tracking_events.json").write_text(json.dumps(events, indent=2))
(DATA / "faults.json").write_text(
    json.dumps(
        {
            "duplicates": ["S001", "E1-0", "I001"],
            "conflict": ["E1-1", "L0", "L4", "L8", "M"],
            "invalid": ["BAD", "BADTIME", "BADAMT"],
            "orphans": ["X", "Y"],
            "late": ["S005"],
            "stalled": ["S081"],
            "overdue": ["S090"],
            "cancelled": ["S096"],
            "excess": ["I007"],
            "duplicate_charge": ["B0"],
            "reordered": ["E1-1"],
            "mixed": ["I010", "S001"],
        },
        indent=2,
    )
)
