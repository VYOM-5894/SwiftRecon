import subprocess
import sys
from collections import Counter
from pathlib import Path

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
tests = (
    subprocess.check_output([sys.executable, "-m", "pytest", "-q"], text=True)
    .strip()
    .splitlines()[-1]
)
lines = [
    "# November 2026 · synthetic evidence",
    f"Through {R['as_of']}. Fresh seed only. No realized savings measured.",
    str(counts),
    f"{len(rows)} exceptions · {usd(total)} gross risk · SLA {n[SLA]}/{den} eligible ({n[SLA] / den:.2%})",
    str(dict(n)),
    tests,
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
    "## Scope\n\nLocal ingestion, reconciliation, filtered investigation, drafts, replay, simulation and audited decisions. See [policies](BUSINESS_RULES.md) for synthetic assumptions. Shared SQLite and manual uploads require persistent storage, authenticated operators, validated contracts and ERP/carrier connectors before production."
)
Path("docs/VERIFIED_EVIDENCE.md").write_text("\n\n".join(lines), encoding="utf8")
print(*lines[:6], sep="\n")
