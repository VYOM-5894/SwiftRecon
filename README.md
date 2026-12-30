# SwiftRecon — Logistics Reconciliation & Revenue Recovery

[🚀 **Live Dashboard**](https://swiftrecon.streamlit.app/) · [🎥 **Watch Demo**](https://raw.githubusercontent.com/VYOM-5894/SwiftRecon/main/docs/SwiftRecon-Voiced.mp4) (2:49, captioned MP4 with narration, may download) · [📄 **Customer Handover**](CUSTOMER_HANDOVER.md)

[![CI](https://github.com/VYOM-5894/SwiftRecon/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/VYOM-5894/SwiftRecon/actions/workflows/tests.yml) [![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![Streamlit 1.69.0](https://img.shields.io/badge/Streamlit-1.69.0-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)

SwiftShip operations can compare promised service, carrier scans and invoices, investigate discrepancies and record decisions. The $18,000 monthly loss in the brief is scenario context. [Verified results](docs/VERIFIED_EVIDENCE.md) measure one synthetic month.

## Evaluate SwiftRecon in three minutes

Open the [live demo](https://swiftrecon.streamlit.app/) in a fresh tab. Each session has its own synthetic data.

| Time | What to try | What to check |
|---|---|---|
| 0:00–0:30 | Open **Overview**. | $9,144.31 at risk, 33 billing exceptions and 3 quarantined records. Exposure includes estimates. |
| 0:30–1:00 | Inspect **S087** under Investigation. | Compare the last Delta scan with the delivery promise. The $476.95 estimate stays out of the customer email. |
| 1:00–1:30 | In **Exception Explorer**, filter to **Billing overcharge**. Review S098, copy the dispute or download the draft, then escalate with a note. | The cancelled order has a $316 invoice. No email is sent. |
| 1:30–2:00 | In **Data Ingestion**, select **Simulate dirty feed** twice. | The first run adds $359.22 in exposure. The repeat adds nothing. |
| 2:00–2:30 | In **Quarantine Center**, find the ID for **BADTIME**. Replace `oops` with `2026-11-05` in the sample timestamp. Validate and replay. | Compare the original and corrected records in **Resolved history**. |
| 2:30–3:00 | Check **Audit Trail**, then open **Reset Demo** in the sidebar and choose **Restore sample data**. | Find the escalation and replay before resetting. Confirm the original totals return. |

![Local Streamlit overview](docs/overview.jpg)

## Run locally

After setup, run `python evidence.py` to run the full test suite and regenerate the [verification report](docs/VERIFIED_EVIDENCE.md) from a fresh in-memory dataset. This leaves your dashboard data untouched.

From the repository root with Python 3.13, create and activate an environment.

Windows PowerShell

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux or macOS

```sh
python3.13 -m venv .venv
source .venv/bin/activate
```

Then on either platform

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

By default, each browser session gets a temporary SQLite database. Reloading starts a new session. For a persistent local workspace, set `SWIFT_DB` to a database file before starting Streamlit. This shares the file across sessions and disables demo reset. Leave it unset on the public demo. Never upload real customer information.

## Investigate

Filter Exception Explorer to Billing overcharge and select S007:bill-I007. Compare the ERP rate to invoice I007 and inspect B6 separately. Copy the dispute draft. Escalate with a note and review Audit Trail. Reset filters and open S087:sla for the shipment update. Test Simulate dirty feed twice in Data Ingestion. The second click adds nothing.

## Design

```mermaid
flowchart LR
  A[ERP CSV + tracking JSON + ledger CSV] --> B[Pydantic validation]
  B --> C[SQLite raw and canonical records]
  B --> D[Quarantine]
  D -->|Replay| B
  C --> E[Python Decimal reconciliation]
  E --> F[Exposure ledger]
  F --> G[Streamlit + Pandas + Plotly]
  G --> H[Audit log]
```

Seed 894 generates 100 orders, 373 incoming scans and 123 ledger rows across four carriers in November 2026. See [data dictionary](docs/DATA_DICTIONARY.md), [architecture](docs/ARCHITECTURE.md), [rules](docs/BUSINESS_RULES.md) and [source-level checks](tests/test_source_audit.py). Gross USD risk combines distinct billing discrepancies, assumed credits, trace costs and unmatched freight. Decimal rounds half up to cents. Closing a case does not deduct its exposure.

## Verify

```sh
python generate_seed.py
python -m pytest -q
ruff check .
python evidence.py
```

The generator rewrites bundled fixtures. Evidence runs tests and reconciles an isolated database. The included GitHub Actions workflow is configured to run lint and tests on pushes and pull requests.

## Streamlit Community Cloud

Use the repository branch containing app.py, set the entry point to app.py and choose Python 3.13. The bundled synthetic feeds initialize automatically. No API key or database credentials are needed. Confirm public visibility and check the app in a signed-out browser.

## Operating limits

- Use fictional records only. Operator labels do not verify identity. Demo history lasts only for the session and can be lost on reset, reload or hosting restart.
- Copy Email requires browser clipboard access. Downloaded drafts omit the recipient address. Review the message and add the recipient in your email client.
- The November 2026 snapshot assumes one shipment per order. Rates, penalties and trace costs are demonstration assumptions. Gross exposure includes resolved cases. Credits require separate evidence.
- Production use requires access controls, durable storage, verified contracts and authenticated ERP, billing and carrier integrations.
