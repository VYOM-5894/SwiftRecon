import json
import os
import sqlite3
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
R = json.loads((DATA / "contracts/business_rules.json").read_text())
KEY = {"orders": "order_id", "tracking_events": "event_id", "invoices": "invoice_id"}


def connect(path=None):
    d = sqlite3.connect(path or os.getenv("SWIFT_DB", "swift.db"), timeout=15)
    d.row_factory = sqlite3.Row
    d.executescript("""
 pragma foreign_keys=on;
 create table if not exists ingestion_batches(id text primary key,created_at default current_timestamp,summary text);
 create table if not exists raw_records(batch text references ingestion_batches,seq integer,source text,id text,payload text,result text,primary key(batch,seq));
 create table if not exists quarantine(quarantine_id integer primary key,source_system text,source_record_id text,raw_payload text,error_code text,exact_error_reason text,ingestion_batch_id text references ingestion_batches,created_at default current_timestamp,status default 'Open',corrected_payload text,replay_attempts default 0,resolved_at text);
 create table if not exists carrier_contracts(carrier text primary key,usd integer);
 create table if not exists exchange_rates(currency text primary key,usd text);
 create table if not exists exceptions(id text primary key,order_id text,carrier text,tier text,type text,status text default 'Open',reason text,active integer);
 create index if not exists filters on exceptions(type,status,carrier);
 create table if not exists financial_exposure(exposure_id text primary key,exception_id text references exceptions,order_id text,invoice_id text,carrier text,category text,cents integer,rule text,refs text,confidence text);
 create table if not exists audit_log(action_id integer primary key,subject text,previous text,current text,actor text,notes text,created_at default current_timestamp,recovered_cents integer default 0);
 """)
    for t, k in KEY.items():
        d.executescript(f"""create table if not exists {t}({k} text primary key,{"" if t == "orders" else "order_id text,"}carrier_code text,event_timestamp text,payload text,raw text);
  create index if not exists {t}_lookup on {t}(order_id,event_timestamp);
  create index if not exists {t}_carrier on {t}(carrier_code);""")
    with d:
        for t, k in [("carrier_contracts", "rates"), ("exchange_rates", "fx")]:
            d.executemany(f"insert or replace into {t} values(?,?)", R[k].items())
    return d
