# SwiftShip Logistics | Operations handover

November 2026 · Synthetic data · All amounts in USD

## Where I’d start tomorrow

I’d put two items on the morning agenda. Ask Operations to find out what happened to the 15 overdue orders with no delivery confirmation. Ask Finance to check the 33 freight charges we’ve flagged before the next payment run.

There’s a good reason to start both conversations now. A customer may still be waiting for a shipment, or the carrier may simply have missed a scan. A duplicate invoice, meanwhile, is easier to challenge while the shipment records are still at hand.

## What the numbers mean

Matching 100 orders against carrier scans and billing records turned up 79 exceptions. Some orders have more than one issue. The **$9,144.31 at risk** breaks down as follows.

| Finding | Exposure | How to use it |
|---|---:|---|
| 33 freight discrepancies | $3,364.00 | Check the charges against contracts and payment records. |
| 31 missed delivery promises | $5,310.31 | Estimated credits at 5% of Enterprise order value and 2% of Standard order value. |
| 8 shipments without a scan for over 48 hours | $350.00 | Estimated staff cost to trace them, separate from customer credits. |
| 7 unmatched or conflicting records | $120.00 | One unmatched invoice accounts for the full amount. The other issues have no reliable dollar value. |

The clearest opportunity for November is the **$3,364.00 in disputed charges**. We haven’t verified any savings yet. For a monthly figure the VP can rely on, I’d run the same checks on three complete months of actual invoices. Add up credits posted and invalid payments stopped, count each charge once, then divide by three. Keep estimated penalties out of that figure.

## Day one

Open the [dashboard](https://swiftrecon.streamlit.app/) and use Exception Explorer to review these three priorities. The amounts below are already included in the table.

1. **Trace 15 overdue orders — $2,884.68.** Start with Delta order S087. The last scan showed a delay on 10 November at 08:00 UTC. Delivery was due on 20 November at 12:00 UTC. Ask Delta for proof of delivery or a fresh location. Customer Support should share what’s known and agree on the next update.
2. **Review 16 late deliveries — $2,425.63.** Have the account team compare delivery times against each customer’s agreement before offering a credit.
3. **Challenge repeat freight charges — $1,354.00.** Finance should pair each second invoice with the first and check whether a separate shipment actually took place.

By close of business, the operations lead should review escalations and assign an owner to every open dispute. The dashboard supports manual imports, side-by-side evidence, draft emails and recorded decisions. Staff still need to send the emails and check credits against the ledger.

## Weeks two to four

- **Week 2.** Ask IT for read-only order and cancellation exports. Have Finance confirm rate cards, currency conversions and penalty terms.
- **Week 3.** Connect carrier updates and billing records in a restricted test environment. Test missed scans, repeat invoices and late corrections. Keep customer data out of the public demo.
- **Week 4.** Run alongside the existing spreadsheet process. Investigate every difference with Finance before switching over. Require individual sign-ins and durable storage before live use.

## When something goes wrong

**Carrier feed goes quiet.** If expected updates stop for two hours, dispatch should check the carrier portal and call the carrier. Prioritize Enterprise orders due today. Log the last good scan, request a manual export and avoid telling customers a shipment is late based on silence alone. When service resumes, reload the missing period and compare event counts and delivery times with the carrier’s export.

**Rejected records pile up.** If more than ten are waiting or one is over 24 hours old, Data Operations should group failures by source in Quarantine Center. Check the original against the source system, validate and replay one correction, then verify its effect on the order and totals. Escalate repeated field errors to IT before processing the rest.

## What to check after 30 days

These are proposed targets. Establish a live baseline in week one. The demo breach rate was 31 of 95 eligible orders (32.63%).

| Owner | Review | Proposed measure |
|---|---|---|
| Finance | Weekly | Review every flagged charge and report verified credits and prevented payments separately. |
| Dispatch | Daily | Halve the number of shipments stalled over 48 hours from the week-one baseline. |
| Data Operations | Daily | Leave no rejected record unassigned for more than 24 hours. |
| Operations lead | Weekly | Bring missed promises below 25% of eligible orders by day 30. |
