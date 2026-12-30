import json
import os
from decimal import Decimal
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import streamlit as st

from swiftrecon.dashboard import fact, overview, stamp
from swiftrecon.database import KEY, R, connect
from swiftrecon.engine import BILL, NEXT, groups, ledger, reconcile, usd
from swiftrecon.ingest import (
    batch_id,
    decode_json,
    ingest,
    money,
    normalize,
    parse,
    seed,
)
from swiftrecon.ops import act, dirty, options, replay
from swiftrecon.report import details, export_email, impact, verified

st.set_page_config(page_title="SwiftRecon", layout="wide")
st.html((Path(__file__).parent / "swiftrecon/dashboard.css").read_text(encoding="utf8"))


def load_batch(d, feeds):
    return ingest(d, feeds, reconcile_batch=reconcile)


copy_email = st.components.v2.component(
    "copy_email",
    html='<button type="button">Copy Email</button>',
    css="""button {font:inherit; color:inherit; background:transparent; border:1px solid #94a3b8; border-radius:8px; padding:0.45rem 1rem; cursor:pointer}
    button:hover {border-color:currentColor}""",
    js="""export default function({parentElement, data}) {
        const button = parentElement.querySelector('button');
        button.textContent = 'Copy Email';
        button.onclick = async () => {
            try {
                await navigator.clipboard.writeText(data);
                button.textContent = 'Copied';
            } catch {
                button.textContent = 'Select the draft above to copy';
            }
        };
        return () => { button.onclick = null; };
    }""",
)


def reset_demo():
    st.session_state.clear()
    st.session_state.workspace_page = "Overview"
    st.session_state.notice = "Demo reset to the original synthetic records."


demo = not os.getenv("SWIFT_DB")
if demo:
    if "workspace_dir" not in st.session_state:
        st.session_state.workspace_dir = TemporaryDirectory(prefix="swiftrecon-")
    d = connect(Path(st.session_state.workspace_dir.name) / "demo.db")
else:
    d = connect()
if not d.execute("select 1 from ingestion_batches").fetchone():
    load_batch(d, seed())
data = groups(d)
allrows = ledger(d)
q = pd.read_sql("select * from quarantine where status='Open'", d)
pages = [
    "Overview",
    "Exception Explorer",
    "Quarantine Center",
    "Data Ingestion",
    "Audit Trail",
    "Business Rules",
]
with st.sidebar:
    st.header(":material/local_shipping: SwiftRecon")
    st.caption("SWIFTSHIP   /   OPERATIONS")
    page = st.radio(
        "Workspace", pages, label_visibility="collapsed", key="workspace_page"
    )
    st.divider()
    st.badge("Synthetic demo", color="orange")
    if demo:
        st.caption(
            "Your session only. Reloading starts fresh. Use fictional data only."
        )
        with st.expander("Reset Demo"):
            st.caption("Discard this session’s imports, corrections and audit history.")
            st.button("Restore sample data", on_click=reset_demo)
    else:
        st.caption(
            "Configured database · Changes persist and may be visible to other users."
        )
st.title("Risk overview" if page == pages[0] else page)
st.html(
    f'<div class="period">SwiftShip Logistics &nbsp; / &nbsp; {stamp(R["as_of"])} &nbsp; / &nbsp; USD</div>'
)
if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))
if "receipt" in st.session_state:
    before, after, changes, counts, errors = st.session_state.pop("receipt")
    with st.container(border=True):
        st.subheader("Workspace impact")
        a, b, c = st.columns(3)
        a.metric("Before", usd(before))
        b.metric("After", usd(after))
        c.metric("Exposure change", usd(after - before))
        st.caption(
            "Gross exposure across all cases, including resolved cases. A decrease does not establish recovery."
        )
        if counts:
            st.table(pd.DataFrame([counts]).rename(columns=str.title))
        for qid, reason in errors:
            st.warning(f"Quarantine Center · Q{qid} · {reason}")
        if changes:
            st.dataframe(
                pd.DataFrame(changes),
                hide_index=True,
                column_config={"Exception": st.column_config.TextColumn(width=210)},
            )
        else:
            st.info("No exceptions changed.")


def refresh(msg):
    st.session_state.notice = msg
    st.rerun()


def show_result(message, counts=None, errors=()):
    st.session_state.receipt = (*impact(allrows, ledger(d)), counts, errors)
    refresh(message)


def investigate(x):
    g = data[x["order_id"]]
    st.subheader("Investigation", anchor="investigation")
    pair = details(x, g)
    st.html(f"""<div class="case"><b>{escape(x["order_id"])} · {escape(x["type"])} · {usd(x["cents"])}</b>
    <small>{escape(x["carrier"])} &nbsp; / &nbsp; {escape(x["tier"])} &nbsp; / &nbsp; {x["status"]} &nbsp; / &nbsp; {x["confidence"]}</small>
    {escape(x["reason"])} · {escape(x["rule"])}<br><strong>{escape(NEXT[x["type"]])}</strong></div>""")
    with st.container(border=True):
        st.markdown("**Evidence and calculation**")
        st.text(pair[0])
        if x["confidence"] == "Unquantified":
            st.caption(
                "No defensible dollar estimate. This case adds nothing to gross exposure."
            )
        elif x["category"] == "Billing":
            st.caption(
                "Calculated from invoice and contract rules. Verify against payments before claiming savings."
            )
        elif x["confidence"] == "Estimated":
            st.caption(
                "Policy estimate only. Service credits and staff tracing costs are separate."
            )
        with st.expander("Source identifiers"):
            st.json(x["refs"])
    proof = st.container(key="proof")
    for col, t, title in zip(
        proof.columns(3),
        KEY,
        ["ERP order", "Tracking timeline", "Billing & contract"],
        strict=False,
    ):
        with col.container(border=True, height="stretch"):
            st.markdown("**" + title + "**")
            if not g[t]:
                st.warning("No matching record")
            for r in g[t]:
                fact(t, r, x)
            with st.expander("Original records"):
                for r in d.execute(
                    f"select raw from {t} where order_id=? order by event_timestamp",
                    (x["order_id"],),
                ):
                    st.json(json.loads(r[0]), expanded=False)
                for r in d.execute(
                    "select payload from raw_records where result='conflicts' and source=?",
                    (t,),
                ):
                    if json.loads(r[0])["order_id"].strip() == x["order_id"]:
                        st.json(json.loads(r[0]))
    if pair[1] and verified(d, x["id"], pair):
        st.subheader("Communication")
        st.badge("Verified draft · copy to send", color="green")
        st.code(pair[1], language=None, wrap_lines=True)
        with st.container(horizontal=True):
            copy_email(data=pair[1], width=160)
            st.download_button(
                "Download .eml",
                export_email(pair[1]),
                file_name=f"{x['order_id']}-draft.eml",
                mime="message/rfc822",
                on_click="ignore",
            )
        st.caption(
            "Review the draft and add the recipient in your email client. SwiftRecon does not send email."
        )
    if options(x):
        st.subheader("Case actions")
        note = st.text_input(
            "Demo operator notes / credit evidence", key="note" + x["id"]
        )
        amount = (
            st.text_input(
                "Recorded recovery (USD, resolution only)", "0", key="amt" + x["id"]
            )
            if x["type"] == BILL
            else "0"
        )
        for col, label in zip(st.columns(3), options(x), strict=False):
            if col.button(label):
                try:
                    act(d, x, label, note, money(amount, "USD"))
                    refresh(label + " recorded")
                except ValueError as err:
                    st.error(str(err))


if page in pages[:2]:
    fields = ["carrier", "tier", "type", "status"]

    def reset():
        for k in fields:
            st.session_state[k] = "All"

    cols = st.container(key="filters").columns(
        [2, 2, 2.5, 2, 1], vertical_alignment="bottom"
    )
    filters = {}
    for col, k, title in zip(
        cols,
        fields,
        ["Carrier", "Customer tier", "Exception type", "Status"],
        strict=False,
    ):
        opts = sorted({r[k] for r in allrows})
        v = col.selectbox(title, ["All"] + opts, key=k)
        if v != "All":
            filters[k] = v
    cols[-1].button("Reset", on_click=reset)
    rows = [x for x in allrows if all(x[k] == v for k, v in filters.items())]
    if page == pages[0]:
        overview(rows, data, filters, len(q))
        rows = rows[:3]
    if rows:
        df = pd.DataFrame(rows)[
            [
                "id",
                "order_id",
                "carrier",
                "tier",
                "type",
                "cents",
                "confidence",
                "status",
            ]
        ]
        df["cents"] = df.cents.map(lambda cents: Decimal(int(cents)) / 100)
        df.columns = [
            "Exception",
            "Order",
            "Carrier",
            "Tier",
            "Type",
            "Exposure",
            "Confidence",
            "Status",
        ]
        pick = st.dataframe(
            df[
                [
                    "Order",
                    "Exposure",
                    "Type",
                    "Carrier",
                    "Status",
                    "Tier",
                    "Confidence",
                    "Exception",
                ]
            ],
            column_config={
                "Exposure": st.column_config.NumberColumn(format="dollar", width=110)
            },
            row_height=44,
            height=min(485, 40 + 44 * len(df)),
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key=str(filters) + page,
        )
        st.caption(
            "Select a row to inspect its evidence. Scroll sideways for more columns on small screens."
        )
        investigate(rows[next(iter(pick.selection.rows), 0) % len(rows)])
    else:
        st.info("No matching exceptions.")
elif page == pages[2]:
    st.dataframe(q, hide_index=True)
    if not q.empty:
        k = st.selectbox("Quarantine ID", q.quarantine_id.tolist())
        rec = q[q.quarantine_id == k].iloc[0]
        st.error(rec.exact_error_reason)
        original, correction = st.columns(2)
        original.markdown("**Original record**")
        original.code(rec.raw_payload, language="json", wrap_lines=True)
        text = correction.text_area(
            "Corrected JSON",
            rec.corrected_payload or rec.raw_payload,
            height=240,
            key=f"q{k}",
        )
        if st.button("Validate"):
            try:
                st.json(normalize(rec.source_system, decode_json(text)))
            except (ValueError, RecursionError) as err:
                st.error(str(err))
        if st.button("Replay correction"):
            result = replay(d, k, text)
            if result == "Resolved":
                show_result(f"Q{k} resolved · see Resolved history and Audit Trail")
            else:
                st.error(result)
    with st.expander("Resolved history"):
        history = pd.read_sql(
            "select * from quarantine where status='Resolved' order by resolved_at desc",
            d,
        )
        st.dataframe(history, hide_index=True)
        if not history.empty:
            resolved = st.selectbox(
                "Compare resolved record", history.quarantine_id.tolist()
            )
            item = history[history.quarantine_id == resolved].iloc[0]
            for col, title, payload in zip(
                st.columns(2),
                ["Original", "Replayed"],
                [item.raw_payload, item.corrected_payload],
                strict=True,
            ):
                col.markdown(f"**{title}**")
                col.code(payload, language="json", wrap_lines=True)
            st.table(
                pd.read_sql(
                    "select created_at, actor, previous, current, notes from audit_log where subject=? order by action_id",
                    d,
                    params=(f"Q{resolved}",),
                )
            )
elif page == pages[3]:
    if st.button("Load demo dataset"):
        refresh(str(load_batch(d, seed())))
    if st.button("Re-run reconciliation"):
        reconcile(d)
        refresh("Reconciled")
    t = st.selectbox("Source", list(KEY))
    file = st.file_uploader("UTF-8 · maximum 2 MB", type=["json", "csv"])
    if file and st.button("Import"):
        refresh(
            str(
                load_batch(
                    d, {t: parse(file.getvalue(), file.name.lower().endswith(".json"))}
                )
            )
        )
    st.caption(
        "Simulate a renamed ERP column (promised_date), duplicate and out-of-order scans, an invalid timestamp, an orphan and a freight discrepancy. Repeating the same batch is safe."
    )
    if st.button("Simulate dirty feed"):
        feeds = dirty()
        counts = load_batch(d, feeds)
        errors = d.execute(
            "select quarantine_id, exact_error_reason from quarantine where ingestion_batch_id=? and status='Open'",
            (batch_id(feeds),),
        ).fetchall()
        show_result(
            "Simulation complete"
            if counts["received"]
            else "Simulation already loaded · duplicate batch skipped",
            counts,
            [tuple(e) for e in errors],
        )
    for b in d.execute("select * from ingestion_batches order by rowid desc"):
        st.caption(b["created_at"] + " · " + b["id"][:12])
        st.table(pd.DataFrame([json.loads(b["summary"])]))
elif page == pages[4]:
    st.metric(
        "Recorded credits · operator supplied",
        usd(
            d.execute(
                "select coalesce(sum(recovered_cents),0) from audit_log"
            ).fetchone()[0]
        ),
    )
    st.dataframe(
        pd.read_sql("select * from audit_log order by action_id desc", d),
        hide_index=True,
    )
else:
    st.write(
        "Synthetic policies. Freight uses the ERP contract. Cancellation takes precedence over duplicate charges and excess. SLA credits and trace costs are separate estimates. Resolution does not establish recovery."
    )
    st.json(R)
d.close()
