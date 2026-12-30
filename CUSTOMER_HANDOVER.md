# SwiftShip Logistics | Operations handover

*For the VP of Operations · November 2026 · Synthetic data · All amounts in USD*

## Where I’d start tomorrow

Before the next payment run, I’d ask Finance to check **33 freight charges worth $3,364.00 in potential savings**. At the same time, I’d have Dispatch call the carriers about **15 overdue orders with no delivery confirmation**. A customer could still be waiting, or the driver may have missed a scan. We need to know which before we call the customer.

## Where the money is at risk

We checked 100 orders against carrier scans and invoices and found **79 exceptions across $9,144.31 in exposure**. Some orders raised more than one concern.

| Finding | Amount at risk | What it means |
|---|---:|---|
| 31 missed delivery promises | $5,310.31 | Estimated customer credits at 5% of Enterprise order value and 2% of Standard order value. Check the agreements before issuing credits. |
| 33 freight discrepancies | $3,364.00 | 16 charges above contract rates, 12 possible duplicates and 5 charges on cancelled orders. |
| 8 shipments without a scan for over 48 hours | $350.00 | Estimated staff time to trace shipments, separate from customer credits. |
| 7 unmatched or conflicting records | $120.00 | One unmatched invoice accounts for the full amount. We can’t reliably price the other six issues. |

**November’s savings opportunity is up to $3,364.00.** That assumes every flagged freight charge is invalid and can be stopped or recovered. No savings have been verified.

For a monthly estimate, I’d review three full months of actual invoices. Add the credits posted and invalid payments prevented across those months, count each charge once and divide by three. Leave estimated customer credits and staff costs out.

## Day one

Open [SwiftRecon](https://swiftrecon.streamlit.app/) and go to **Exception Explorer**. These amounts are already included above.

1. **Trace 15 overdue orders ($2,884.68).** Start with Delta order S087. The last scan showed a delay on 10 November at 08:00 UTC. Delivery was due on 20 November at 12:00 UTC. Ask Delta for proof of delivery or a current location. Have Customer Support agree on the next update with the customer.
2. **Check 16 late deliveries ($2,425.63).** Ask the account team to compare actual delivery times with each customer’s agreement before offering a credit.
3. **Review 12 possible duplicate charges ($1,354.00).** Finance should match each repeat invoice to the original and check whether a second shipment took place.

By close of business, the operations lead should assign every open dispute to someone. The dashboard supports manual imports, evidence review, email drafts and recorded decisions. Staff still send the emails and verify credits against the ledger.

## Weeks two to four

- **Week 2.** Ask IT for read-only access to ERP order and cancellation exports. Have Finance confirm carrier rates, exchange rates and penalty terms.
- **Week 3.** Ask IT to connect carrier and billing feeds in a private test environment. Test missing scans, duplicate invoices and late corrections. Keep customer data out of the public demo.
- **Week 4.** Run SwiftRecon alongside the spreadsheets. Resolve differences with Finance before switching over. Ask IT to confirm individual sign-ins and reliable storage before live use.

## When something goes wrong

**A carrier feed goes quiet.** If expected updates stop for two hours, Dispatch should check the carrier portal, call the carrier and request a manual export. Record the last good scan and prioritize Enterprise orders due today. Don’t report a shipment as late based on silence alone. When updates resume, import the missing period and compare event counts and delivery times with the carrier’s export.

**Rejected records pile up.** If more than ten records are waiting or any record is over 24 hours old, Data Operations should group failures by source in Quarantine Center. Compare one record with the source, correct it, validate it and replay it. Check the order and financial totals before continuing. Escalate repeated errors in the same field to IT.

## What to check after 30 days

Set a baseline with live data in week one. In the demo, 31 of 95 eligible orders missed their delivery promise (32.63%).

| Owner | Review | Proposed target |
|---|---|---|
| Finance | Weekly | Review every flagged charge. Report credits posted, payments prevented and the recovery rate separately. |
| Dispatch | Daily | Halve the number of shipments without a scan for over 48 hours compared with week one. |
| Data Operations | Daily | Leave no rejected record unassigned for more than 24 hours. |
| Operations lead | Weekly | Reduce missed delivery promises to below 25% of eligible orders by day 30. |

**30-day recovery rate.** Divide the dollar value of credits posted by day 30 for this review’s confirmed paid overcharges by the total dollar value of those same overcharges. Multiply by 100. Exclude payments stopped before money changed hands. Report N/A if there were no confirmed paid overcharges.
