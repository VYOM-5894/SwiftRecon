import csv
import hashlib
import io
import json
import re
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from .database import DATA, KEY, R


class Source(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_min_length=1
    )
    order_id: str
    carrier_code: str


class Order(Source):
    customer_id: str
    customer_name: str
    customer_tier: Literal["Standard", "Enterprise"]
    order_created_at: str
    promised_delivery_at: str
    order_value: str
    currency: str
    shipment_status: Literal["Cancelled", "Delivered", "InTransit", "Pending"]
    contracted_shipping_rate: str
    cancelled_at: str | None = None
    revision: int = 1


class Event(Source):
    event_id: str
    event_type: Literal[
        "PickedUp", "InTransit", "Delayed", "OutForDelivery", "Delivered"
    ]
    event_timestamp: str
    received_timestamp: str
    location: str
    raw_payload: dict | str


class Bill(Source):
    invoice_id: str
    invoice_date: str
    amount: str
    currency: str
    charge_type: Literal["Freight", "Refund"]
    shipment_reference: str


MODELS = dict(zip(KEY, [Order, Event, Bill], strict=False))


def utc(v):
    try:
        dt = datetime.fromisoformat(
            v.replace("/", "-") if re.fullmatch(r"\d{4}/\d\d/\d\d", v) else v
        )
        return (dt if dt.tzinfo else dt.replace(tzinfo=UTC)).astimezone(UTC).isoformat()
    except (ValueError, OverflowError):
        raise ValueError(f"Invalid ISO timestamp {v!r}") from None


def rounded(x):
    return int(Decimal(x).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def money(v, c):
    if c not in R["fx"]:
        raise ValueError(f"Unsupported currency {c}")
    if c == "EUR":
        v = v.removeprefix("€").translate(str.maketrans(",.", ".,"))
    elif c == "USD":
        v = v.removeprefix("$")
    if len(v) > 18 or not re.fullmatch(
        r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,4})?", v
    ):
        raise ValueError(f"Invalid {c} amount {v!r}")
    result = rounded(Decimal(v.replace(",", "")) * Decimal(R["fx"][c]) * 100)
    if result > 2**63 - 1:
        raise ValueError("Amount exceeds SQLite integer range")
    return result


def normalize(t, row):
    if not isinstance(row, dict) or "__parse_error" in row:
        raise ValueError(
            row.get("__parse_error") if isinstance(row, dict) else "Expected object"
        )
    x = row.copy()
    if t == "orders":
        if "promised_date" in x and "promised_delivery_at" not in x:
            x["promised_delivery_at"] = x.pop("promised_date")
        if x.get("cancelled_at") == "":
            x["cancelled_at"] = None
    for k in ["amount", "order_value", "contracted_shipping_rate"]:
        if isinstance(x.get(k), (int, Decimal)):
            x[k] = str(x[k])
    x = MODELS[t].model_validate(x).model_dump()
    if x["carrier_code"] not in R["rates"]:
        raise ValueError("Unknown carrier_code")
    for k, v in x.items():
        if k in ("order_id", KEY[t]) and not re.fullmatch("[A-Za-z0-9_-]{1,64}", v):
            raise ValueError(f"Invalid {k}")
        try:
            if k.endswith(("_at", "_timestamp", "_date")) and v:
                x[k] = utc(v)
                if k != "promised_delivery_at" and x[k] > R["as_of"]:
                    raise ValueError("After reporting cutoff")
            if k in ["amount", "order_value", "contracted_shipping_rate"]:
                x[k] = money(v, x["currency"])
        except ValueError as e:
            raise ValueError(f"{k}: {e}") from e
    if t == "orders" and (
        bool(x["cancelled_at"]) != (x["shipment_status"] == "Cancelled")
        or (x["cancelled_at"] and x["cancelled_at"] < x["order_created_at"])
        or x["revision"] < 1
        or x["promised_delivery_at"] < x["order_created_at"]
    ):
        raise ValueError("Check cancellation, revision and promise chronology")
    if t == "tracking_events" and x["received_timestamp"] < x["event_timestamp"]:
        raise ValueError("received_timestamp precedes event_timestamp")
    return x


def dump(x):
    return json.dumps(x, sort_keys=True, default=str)


def json_record(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError(f"Repeated JSON field {key}")
        record[key] = value
    return record


def decode_json(text):
    result = json.loads(text, parse_float=Decimal, object_pairs_hook=json_record)
    for row in result if isinstance(result, list) else [result]:
        if isinstance(row, dict):
            for k in ("amount", "contracted_shipping_rate", "order_value"):
                if isinstance(row.get(k), Decimal):
                    v = row[k]
                    if abs(v.as_tuple().exponent) > 100:
                        raise ValueError("Unsupported decimal exponent")
                    literal = format(v, "f")
                    row[k] = (
                        literal.replace(".", ",")
                        if row.get("currency", "") == "EUR"
                        else literal
                    )
    return result


def parse(data, is_json):
    rows = []
    try:
        s = data.decode("utf-8-sig")
        if is_json:
            result = decode_json(s)
            return result if isinstance(result, list) else [result]
        reader = csv.reader(io.StringIO(s), strict=True)
        header = next(reader, [])
        if not header or len(set(header)) != len(header):
            raise ValueError("Missing or repeated CSV header")
        for r in reader:
            rows.append(
                dict(zip(header, r, strict=False))
                if len(r) == len(header)
                else {
                    "__parse_error": f"Expected {len(header)} columns, got {len(r)}",
                    "raw": r,
                }
            )
        return rows
    except (ValueError, csv.Error, RecursionError) as e:
        return [{"__parse_error": str(e), "raw": data.hex()}]


def seed():
    return {
        t: parse((DATA / "raw" / f).read_bytes(), f.endswith("json"))
        for t, f in zip(
            KEY,
            ["erp_orders.csv", "tracking_events.json", "billing_ledger.csv"],
            strict=False,
        )
    }


def accept(d, t, row):
    x = normalize(t, row)
    k = KEY[t]
    ident = x[k]
    old = d.execute(f"select payload from {t} where {k}=?", (ident,)).fetchone()
    if old:
        if old[0] == dump(x):
            return "duplicates"
        if t != "orders" or x["revision"] <= json.loads(old[0])["revision"]:
            return "conflicts"
        d.execute("delete from orders where order_id=?", (ident,))
    d.execute(
        f"insert into {t} values ({'?, ' if t != 'orders' else ''}?,?,?,?,?)",
        ([ident] if t != "orders" else [])
        + [
            x["order_id"],
            x["carrier_code"],
            x.get("event_timestamp"),
            dump(x),
            dump(row),
        ],
    )
    return "accepted"


def batch_id(feeds):
    return hashlib.sha256(dump(feeds).encode()).hexdigest()


def ingest(d, feeds, *, reconcile_batch=None):
    batch = batch_id(feeds)
    counts = {
        "received": 0,
        "accepted": 0,
        "duplicates": 0,
        "conflicts": 0,
        "quarantined": 0,
    }
    with d:
        if not d.execute(
            "insert or ignore into ingestion_batches(id) values(?)", (batch,)
        ).rowcount:
            return counts
        for t, rows in feeds.items():
            for row in rows:
                counts["received"] += 1
                ident = (
                    row[KEY[t]]
                    if isinstance(row, dict) and isinstance(row.get(KEY[t]), str)
                    else ""
                )
                try:
                    result = accept(d, t, row)
                except (ValidationError, ValueError) as e:
                    result = "quarantined"
                    d.execute(
                        "insert into quarantine(source_system,source_record_id,raw_payload,error_code,exact_error_reason,ingestion_batch_id) values(?,?,?,?,?,?)",
                        (t, ident, dump(row), type(e).__name__, str(e), batch),
                    )
                counts[result] += 1
                d.execute(
                    "insert into raw_records values(?,?,?,?,?,?)",
                    (batch, counts["received"], t, ident, dump(row), result),
                )
        d.execute(
            "update ingestion_batches set summary=? where id=?", (dump(counts), batch)
        )
        if reconcile_batch:
            reconcile_batch(d)
    return counts
