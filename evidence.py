import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from swiftrecon.database import R, connect
from swiftrecon.engine import BILL, SLA, groups, ledger, reconcile, usd
from swiftrecon.ingest import ingest, seed
from swiftrecon.report import details, eligible, totals, verified

d = connect(":memory:")
counts = ingest(d, seed())
reconcile(d)
rows = ledger(d)
data = groups(d)
den = eligible(data, {})
n = Counter(x["type"] for x in rows)
total = sum(x["cents"] for x in rows)
with TemporaryDirectory() as tmp:
    results = Path(tmp) / "results.xml"
    subprocess.run(
        [sys.executable, "-m", "pytest", "-q", f"--junitxml={results}"], check=True
    )
    cases = ET.parse(results).findall(".//testcase")
    if not cases or any(c.find("skipped") is not None for c in cases):
        raise RuntimeError("Expected a complete test run before publishing evidence")
    tests = f"{len(cases)} tests passed. Regenerate with `python evidence.py`."

checks = [
    ("Session isolation and reset", "test_separate_sessions_and_reset"),
    ("Email draft export and verification", "test_templates"),
    (
        "Repeat imports and reordered records",
        "test_load",
        "test_reordered_repeat_and_orphan_match",
    ),
    ("Carrier, tier and exception totals", "test_priority_and_breakdowns"),
    (
        "Independent source amounts, currencies and cancelled orders",
        "test_source_to_ledger",
        "test_numeric_euro",
    ),
    (
        "Event chronology, cutoff and tolerance boundaries",
        "test_cutoff_and_wrong_carrier",
        "test_boundaries",
    ),
    (
        "Double counting and unpriced exceptions",
        "test_rolled_up_amounts_do_not_double_count",
    ),
    ("Top three diagnoses", "test_diagnosis_uses_event_time_and_contract"),
    ("Altered email fields rejected", "test_reject_altered_draft"),
    (
        "Simulation, replay, identity and audit history",
        "test_dirty",
        "test_replay",
        "test_replay_identity",
        "test_actions",
    ),
    ("Filtered dashboard and replay comparison", "test_filters_and_actions"),
]
verification = [
    "## Automated verification",
    "",
    "| Check | Passing cases | Test evidence |",
    "|---|---:|---|",
]
for label, *names in checks:
    matched = [c for c in cases if c.get("name").split("[")[0] in names]
    if {c.get("name").split("[")[0] for c in matched} != set(names):
        raise RuntimeError(f"Missing tests for {label}")
    links = sorted(
        {
            f"[`{c.get('name').split('[')[0]}`](../tests/{c.get('classname').split('.')[-1]}.py)"
            for c in matched
        }
    )
    verification.append(f"| {label} | {len(matched)} | {', '.join(links)} |")
repeat = ingest(d, seed(), reconcile_batch=reconcile)
assert not any(repeat.values()) and ledger(d) == rows
assert (n[SLA], den) == (31, 95)
lines = [
    "# November 2026 · synthetic evidence",
    f"Through {R['as_of']}. Fresh seed only. No realized savings measured.",
    str(counts),
    f"{len(rows)} exceptions · {usd(total)} gross risk · SLA {n[SLA]}/{den} eligible ({n[SLA] / den:.2%})",
    str(dict(n)),
    tests,
    "\n".join(verification),
    f"Identical re-import accepted {repeat['accepted']} additional records. The ledger stayed unchanged. "
    f"{den} orders count toward the SLA rate. Cancelled orders are excluded. "
    "Gross exposure includes resolved cases. An unpriced case contributes no dollars. "
    "Estimated service credits and tracing costs represent separate expenses.",
]
for field in ["category", "confidence", "carrier", "tier", "type", "reason"]:
    a = totals(rows, field)
    assert sum(a.values()) == total
    lines.append(
        "## " + ("Top three remediation groups" if field == "reason" else field.title())
    )
    for k, v in list(a.items())[: 3 if field == "reason" else None]:
        lines.append(
            f"- {k} · {usd(v)} · " + ", ".join(x["id"] for x in rows if x[field] == k)
        )
lines.append("## Highest individual exposures")
for x in rows[:3]:
    pair = details(x, data[x["order_id"]])
    assert verified(d, x["id"], pair)
    lines.extend([pair[0], x["refs"]])
for t in [BILL, SLA]:
    x = next(x for x in rows if x["type"] == t)
    lines.append("## Draft · " + t + "\n\n" + details(x, data[x["order_id"]])[1])
lines.append(
    "## Scope\n\nLocal ingestion, reconciliation, filtered investigation, email export, replay, simulation, demo reset and audited decisions. See [policies](BUSINESS_RULES.md) for synthetic assumptions. Demo sessions use temporary SQLite files. Production requires persistent storage, authenticated operators, validated contracts and ERP/carrier connectors."
)
Path("docs/VERIFIED_EVIDENCE.md").write_text("\n\n".join(lines), encoding="utf8")
print(*lines[:6], sep="\n")
