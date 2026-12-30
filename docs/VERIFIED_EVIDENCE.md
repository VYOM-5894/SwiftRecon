# November 2026 · synthetic evidence

Through 2026-11-30T23:59:59+00:00. Fresh seed only. No realized savings measured.

{'received': 598, 'accepted': 591, 'duplicates': 3, 'conflicts': 1, 'quarantined': 3}

79 exceptions · $9,144.31 gross risk · SLA 31/95 eligible (32.63%)

{'SLA breach': 31, 'Billing overcharge': 33, 'Orphan or conflict': 7, 'Stalled shipment': 8}

34 tests passed. Regenerate with `python evidence.py`.

## Automated verification

| Check | Passing cases | Test evidence |
|---|---:|---|
| Session isolation and reset | 1 | [`test_separate_sessions_and_reset`](../tests/test_ui.py) |
| Email draft export and verification | 1 | [`test_templates`](../tests/test_ui.py) |
| Repeat imports and reordered records | 2 | [`test_load`](../tests/test_core.py), [`test_reordered_repeat_and_orphan_match`](../tests/test_review.py) |
| Carrier, tier and exception totals | 1 | [`test_priority_and_breakdowns`](../tests/test_regression.py) |
| Independent source amounts, currencies and cancelled orders | 2 | [`test_numeric_euro`](../tests/test_review.py), [`test_source_to_ledger`](../tests/test_source_audit.py) |
| Event chronology, cutoff and tolerance boundaries | 2 | [`test_boundaries`](../tests/test_engine.py), [`test_cutoff_and_wrong_carrier`](../tests/test_review.py) |
| Double counting and unpriced exceptions | 1 | [`test_rolled_up_amounts_do_not_double_count`](../tests/test_traceability.py) |
| Top three diagnoses | 1 | [`test_diagnosis_uses_event_time_and_contract`](../tests/test_traceability.py) |
| Altered email fields rejected | 11 | [`test_reject_altered_draft`](../tests/test_traceability.py) |
| Simulation, replay, identity and audit history | 4 | [`test_actions`](../tests/test_ops.py), [`test_dirty`](../tests/test_ops.py), [`test_replay_identity`](../tests/test_review.py), [`test_replay`](../tests/test_ops.py) |
| Filtered dashboard and replay comparison | 1 | [`test_filters_and_actions`](../tests/test_review.py) |

Identical re-import accepted 0 additional records. The ledger stayed unchanged. 95 orders count toward the SLA rate. Cancelled orders are excluded. Gross exposure includes resolved cases. An unpriced case contributes no dollars. Estimated service credits and tracing costs represent separate expenses.

## Category

- SLA · $5,310.31 · S087:sla, S093:sla, S081:sla, S075:sla, S045:sla, S015:sla, S030:sla, S090:sla, S082:sla, S055:sla, S085:sla, S092:sla, S084:sla, S060:sla, S089:sla, S025:sla, S070:sla, S083:sla, S086:sla, S065:sla, S080:sla, S020:sla, S091:sla, S005:sla, S050:sla, S094:sla, S095:sla, S035:sla, S010:sla, S088:sla, S040:sla

- Billing · $3,364.00 · S098:bill-I098, S091:bill-I091, S084:bill-I084, S007:bill-B6, S077:bill-I077, S003:bill-B2, S011:bill-B10, S099:bill-I099, S063:bill-I063, S002:bill-B1, S006:bill-B5, S056:bill-I056, S010:bill-B9, S100:bill-I100, S001:bill-B0, S005:bill-B4, S009:bill-B8, S097:bill-I097, S049:bill-I049, S042:bill-I042, S004:bill-B3, S008:bill-B7, S012:bill-B11, S096:bill-I096, S035:bill-I035, S028:bill-I028, S021:bill-I021, S020:bill-I020, S040:bill-I040, S060:bill-I060, S080:bill-I080, S014:bill-I014, S007:bill-I007

- Operations · $350.00 · S081:stall, S084:stall, S087:stall, S082:stall, S083:stall, S085:stall, S086:stall, S088:stall

- Payable · $120.00 · Unknown2:match-Y

- Unquantified · $0.00 · S001:collision-tracking_events-E1-1, S001:scan-M, S001:status, S002:status, S003:status, Unknown:scan-X

## Confidence

- Estimated · $5,660.31 · S087:sla, S093:sla, S081:sla, S075:sla, S045:sla, S015:sla, S030:sla, S090:sla, S082:sla, S055:sla, S085:sla, S092:sla, S084:sla, S060:sla, S089:sla, S025:sla, S070:sla, S083:sla, S086:sla, S065:sla, S080:sla, S020:sla, S091:sla, S005:sla, S081:stall, S084:stall, S087:stall, S050:sla, S094:sla, S095:sla, S035:sla, S010:sla, S082:stall, S083:stall, S085:stall, S086:stall, S088:stall, S088:sla, S040:sla

- Confirmed · $3,364.00 · S098:bill-I098, S091:bill-I091, S084:bill-I084, S007:bill-B6, S077:bill-I077, S003:bill-B2, S011:bill-B10, S099:bill-I099, S063:bill-I063, S002:bill-B1, S006:bill-B5, S056:bill-I056, S010:bill-B9, S100:bill-I100, S001:bill-B0, S005:bill-B4, S009:bill-B8, S097:bill-I097, S049:bill-I049, S042:bill-I042, S004:bill-B3, S008:bill-B7, S012:bill-B11, S096:bill-I096, S035:bill-I035, S028:bill-I028, S021:bill-I021, S020:bill-I020, S040:bill-I040, S060:bill-I060, S080:bill-I080, S014:bill-I014, S007:bill-I007

- Unverified · $120.00 · Unknown2:match-Y

- Unquantified · $0.00 · S001:collision-tracking_events-E1-1, S001:scan-M, S001:status, S002:status, S003:status, Unknown:scan-X

## Carrier

- Delta · $2,687.17 · S087:sla, S075:sla, S015:sla, S055:sla, S091:bill-I091, S007:bill-B6, S003:bill-B2, S011:bill-B10, S099:bill-I099, S083:sla, S063:bill-I063, S091:sla, S087:stall, S035:bill-I035, S095:sla, S035:sla, S083:stall, S007:bill-I007, S001:scan-M, S003:status

- Beacon · $2,620.99 · S093:sla, S081:sla, S045:sla, S085:sla, S089:sla, S025:sla, S077:bill-I077, S065:sla, S001:bill-B0, S005:bill-B4, S009:bill-B8, S097:bill-I097, S049:bill-I049, S005:sla, S081:stall, S021:bill-I021, S085:stall, S001:collision-tracking_events-E1-1, S001:status, Unknown:scan-X

- Cobalt · $2,008.64 · S098:bill-I098, S030:sla, S090:sla, S082:sla, S070:sla, S086:sla, S002:bill-B1, S006:bill-B5, Unknown2:match-Y, S010:bill-B9, S042:bill-I042, S050:sla, S094:sla, S010:sla, S014:bill-I014, S082:stall, S086:stall, S002:status

- Atlas · $1,827.51 · S092:sla, S084:sla, S060:sla, S084:bill-I084, S080:sla, S020:sla, S056:bill-I056, S100:bill-I100, S004:bill-B3, S008:bill-B7, S012:bill-B11, S096:bill-I096, S084:stall, S028:bill-I028, S020:bill-I020, S040:bill-I040, S060:bill-I060, S080:bill-I080, S088:stall, S088:sla, S040:sla

## Tier

- Standard · $4,744.66 · S098:bill-I098, S082:sla, S055:sla, S085:sla, S092:sla, S091:bill-I091, S089:sla, S007:bill-B6, S025:sla, S077:bill-I077, S011:bill-B10, S070:sla, S083:sla, S086:sla, S065:sla, S080:sla, S020:sla, S002:bill-B1, S091:sla, S056:bill-I056, S010:bill-B9, S100:bill-I100, S001:bill-B0, S005:bill-B4, S097:bill-I097, S049:bill-I049, S005:sla, S004:bill-B3, S008:bill-B7, S050:sla, S035:bill-I035, S094:sla, S028:bill-I028, S095:sla, S035:sla, S010:sla, S020:bill-I020, S040:bill-I040, S080:bill-I080, S014:bill-I014, S082:stall, S083:stall, S085:stall, S086:stall, S088:stall, S088:sla, S040:sla, S007:bill-I007, S001:collision-tracking_events-E1-1, S001:scan-M, S001:status, S002:status

- Enterprise · $4,279.65 · S087:sla, S093:sla, S081:sla, S075:sla, S045:sla, S015:sla, S030:sla, S090:sla, S084:sla, S060:sla, S084:bill-I084, S003:bill-B2, S099:bill-I099, S063:bill-I063, S006:bill-B5, S009:bill-B8, S042:bill-I042, S012:bill-B11, S096:bill-I096, S081:stall, S084:stall, S087:stall, S021:bill-I021, S060:bill-I060, S003:status

- Unknown · $120.00 · Unknown2:match-Y, Unknown:scan-X

## Type

- SLA breach · $5,310.31 · S087:sla, S093:sla, S081:sla, S075:sla, S045:sla, S015:sla, S030:sla, S090:sla, S082:sla, S055:sla, S085:sla, S092:sla, S084:sla, S060:sla, S089:sla, S025:sla, S070:sla, S083:sla, S086:sla, S065:sla, S080:sla, S020:sla, S091:sla, S005:sla, S050:sla, S094:sla, S095:sla, S035:sla, S010:sla, S088:sla, S040:sla

- Billing overcharge · $3,364.00 · S098:bill-I098, S091:bill-I091, S084:bill-I084, S007:bill-B6, S077:bill-I077, S003:bill-B2, S011:bill-B10, S099:bill-I099, S063:bill-I063, S002:bill-B1, S006:bill-B5, S056:bill-I056, S010:bill-B9, S100:bill-I100, S001:bill-B0, S005:bill-B4, S009:bill-B8, S097:bill-I097, S049:bill-I049, S042:bill-I042, S004:bill-B3, S008:bill-B7, S012:bill-B11, S096:bill-I096, S035:bill-I035, S028:bill-I028, S021:bill-I021, S020:bill-I020, S040:bill-I040, S060:bill-I060, S080:bill-I080, S014:bill-I014, S007:bill-I007

- Stalled shipment · $350.00 · S081:stall, S084:stall, S087:stall, S082:stall, S083:stall, S085:stall, S086:stall, S088:stall

- Orphan or conflict · $120.00 · Unknown2:match-Y, S001:collision-tracking_events-E1-1, S001:scan-M, S001:status, S002:status, S003:status, Unknown:scan-X

## Top three remediation groups

- Promise passed without delivery scan · $2,884.68 · S087:sla, S093:sla, S081:sla, S090:sla, S082:sla, S085:sla, S092:sla, S084:sla, S089:sla, S083:sla, S086:sla, S091:sla, S094:sla, S095:sla, S088:sla

- Delivered late · $2,425.63 · S075:sla, S045:sla, S015:sla, S030:sla, S055:sla, S060:sla, S025:sla, S070:sla, S065:sla, S080:sla, S020:sla, S005:sla, S050:sla, S035:sla, S010:sla, S040:sla

- Duplicate freight charge · $1,354.00 · S007:bill-B6, S003:bill-B2, S011:bill-B10, S002:bill-B1, S006:bill-B5, S010:bill-B9, S001:bill-B0, S005:bill-B4, S009:bill-B8, S004:bill-B3, S008:bill-B7, S012:bill-B11

## Highest individual exposures

S087 · Delta · Enterprise — Promise passed without delivery scan.
Promised 2026-11-20T12:00:00+00:00. Delivered unavailable. Last scan Delayed at 2026-11-10T08:00:00+00:00.
Invoice I087 for $150.00. Contract $150.00. Estimated exposure $476.95 ($9,539.00 × 5%).
The last scan was at or before the deadline. No trusted delivery scan confirms arrival by the reporting cutoff. The shipment may still be in transit or a scan may be missing. Dispatch: ask Delta for proof of delivery or a current location. Customer Support: share the verified update.

{"invoices": ["I087"], "orders": ["S087"], "tracking_events": ["E87-0", "E87-1", "E87-2"]}

S093 · Beacon · Enterprise — Promise passed without delivery scan.
Promised 2026-11-20T12:00:00+00:00. Delivered unavailable. Last scan Delayed at 2026-11-30T08:00:00+00:00.
Invoice I093 for $100.00. Contract $100.00. Estimated exposure $417.60 ($8,352.00 × 5%).
The latest scan came after the deadline. No trusted delivery scan confirms arrival by the reporting cutoff. The shipment may still be in transit or a scan may be missing. Dispatch: ask Beacon for proof of delivery or a current location. Customer Support: share the verified update.

{"invoices": ["I093"], "orders": ["S093"], "tracking_events": ["E93-0", "E93-1", "E93-2"]}

S081 · Beacon · Enterprise — Promise passed without delivery scan.
Promised 2026-11-20T12:00:00+00:00. Delivered unavailable. Last scan Delayed at 2026-11-10T08:00:00+00:00.
Invoice I081 for $100.00. Contract $100.00. Estimated exposure $359.40 ($7,188.00 × 5%).
The last scan was at or before the deadline. No trusted delivery scan confirms arrival by the reporting cutoff. The shipment may still be in transit or a scan may be missing. Dispatch: ask Beacon for proof of delivery or a current location. Customer Support: share the verified update.

{"invoices": ["I081"], "orders": ["S081"], "tracking_events": ["E81-0", "E81-1", "E81-2"]}

## Draft · Billing overcharge

Subject: Freight dispute for S098 / I098

Hello Cobalt billing team,

For order S098, we received invoice I098 for $316.00 against a shipping rate of $120.00 (USD equivalents). Our records show: Cancelled order billed. Full invoice, zero freight due. We dispute $316.00.

Please issue a credit or send the shipment documents and an explanation of the charge so we can review it with you.

Kind regards,
SwiftShip Billing

## Draft · SLA breach

Subject: Shipment update for S087

Hello Partner 87,

Your order S087 was scheduled for delivery on 20 November 2026 at 12:00 UTC.

Delta reported a delay on 10 November 2026 at 08:00 UTC. We don’t yet have delivery confirmation.

We’re sorry for the uncertainty. We’ll ask Delta for proof of delivery or the shipment’s current location and share the next verified update with you.

Kind regards,
SwiftShip Operations

## Scope

Local ingestion, reconciliation, filtered investigation, email export, replay, simulation, demo reset and audited decisions. See [policies](BUSINESS_RULES.md) for synthetic assumptions. Demo sessions use temporary SQLite files. Production requires persistent storage, authenticated operators, validated contracts and ERP/carrier connectors.