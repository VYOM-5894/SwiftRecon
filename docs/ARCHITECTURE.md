# Data path

database.connect initializes SQLite tables and indexes. ingest.parse accepts UTF-8 CSV or JSON objects/arrays. A SHA-256 digest of the parsed batch guards transactional ingestion. Each input has a raw_records outcome. Normalized identity equality prevents duplicate charges across differently ordered batches. Higher ERP revisions replace current data. Other changed IDs remain conflicts. Source tables intentionally allow orphans.

engine.groups orders scans by occurrence then ID. reconcile deactivates old findings and upserts stable order/reason/source keys, preserving status. The exposure table holds one current amount per key. Join active exceptions for totals. Inactive rows remain available in SQLite. This is not a versioned accounting journal.

report.details renders observed facts and actions. verified compares the full draft and diagnosis against a fresh deterministic rendering. ops handles transactional correction and compare-and-set decisions. Open cases can escalate or resolve. Billing may move from open or escalated to approved, then resolved. Dashboard ingestion and successful correction reconcile before committing. Stale actions are checked against current status, reason, rule and amount. Use Re-run reconciliation after policy changes.

For production add authenticated jobs, durable immutable archives, signed carrier feeds, monitoring, retry queues, migration tooling, effective-dated contracts and an ERP credit posting control.
