# Records

Use data/raw headers and swiftrecon/ingest.py models as the upload schema. Maximum 2 MB per file. Unknown fields fail validation.

| Source | Identity | Meaning |
|---|---|---|
| orders | order_id | Customer, tier, promise, cancellation, currency, value and shipping contract. Optional revision defaults to 1. promised_date aliases promised_delivery_at. |
| tracking_events | event_id | Order, carrier, scan type, event and receipt timestamps, location and payload. |
| invoices | invoice_id | Order, carrier, shipment reference, date, currency and amount. Freight or Refund. |
| ingestion_batches / raw_records | digest / sequence | Counts and original parsed fields, including rejected versions. Invalid file syntax retains hex bytes. |
| quarantine | quarantine_id | Source, raw input, latest error and correction, attempts and resolution time. |
| exceptions / financial_exposure | exception ID | Current status, evidence references, category, confidence, rule and USD cents. |
| audit_log | action_id | Subject, transition, demo actor, UTC time, notes and credit cents. |

Canonical payloads use USD cents even where currency identifies the original units. Consult raw for original amounts. carrier_contracts and exchange_rates mirror the JSON policy. data/faults.json lists representative injected cases and is never used by reconciliation.
