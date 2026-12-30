"""Presentation only. Ledger values are supplied by the reconciliation engine."""

from datetime import datetime
from html import escape

import plotly.graph_objects as go
import streamlit as st

from .engine import BILL, NEXT, SLA, usd
from .report import details, eligible, totals


def stamp(value):
    return datetime.fromisoformat(value).strftime("%d %b %Y · %H:%M UTC")


def chart(col, field, title, color, light, rows):
    with col.container(border=True):
        st.html(f'<div class="plothead">{title}</div>')
        values = totals(rows, field)
        labels = list(values)
        fig = go.Figure(
            go.Bar(
                y=labels,
                x=list(values.values()),
                orientation="h",
                marker_color=[color] + [light] * (len(labels) - 1),
                customdata=[usd(v) for v in values.values()],
                hovertemplate="%{y} · %{customdata}<extra></extra>",
            )
        )
        for k, v in values.items():
            fig.add_annotation(
                x=1,
                xref="paper",
                xshift=86,
                xanchor="right",
                y=k,
                text=f"<b>{usd(v)}</b>",
                showarrow=False,
                font={"size": 13, "color": "#1a3654"},
            )
        fig.update_layout(
            height=164,
            margin={"t": 1, "b": 1, "l": 2, "r": 90},
            xaxis={"visible": False, "range": [0, max(values.values()) or 1]},
            yaxis={
                "autorange": "reversed",
                "tickfont": {"size": 13, "color": "#304b68"},
                "ticklabelstandoff": 8,
                "automargin": True,
            },
            bargap=0.62,
            barcornerradius=4,
            plot_bgcolor="white",
            paper_bgcolor="white",
        )
        st.plotly_chart(fig, theme=None, config={"displayModeBar": False})


def action(x):
    return {
        "Promise passed without delivery scan": "Request a carrier trace for overdue shipments",
        "Delivered late": "Review late deliveries for service credits",
        "Duplicate freight charge": "Dispute repeat freight charges",
        "Cancelled order billed": "Dispute freight on cancelled orders",
        "Freight exceeds contract": "Request credits for excess freight",
    }.get(x["reason"], NEXT[x["type"]].rstrip("."))


def overview(rows, data, filters, count):
    den = eligible(data, filters)
    num = sum(x["type"] == SLA for x in rows)
    applicable = den and filters.get("type", SLA) == SLA
    classes = totals(rows, "confidence")
    note = f"{num} of {den} eligible orders" if applicable else "Outside selection"
    st.html(f"""<style>
 .st-key-kpis [data-testid=stColumn]:first-child [data-testid=stMetric]:after{{content:"{len(rows)} exceptions"}}
 .st-key-kpis [data-testid=stColumn]:nth-child(2) [data-testid=stMetric]:after{{content:"{note}"}}
 .st-key-kpis [data-testid=stColumn]:nth-child(3) [data-testid=stMetric]:after{{content:"{usd(classes.get("Confirmed", 0))} flagged"}}
 </style>""")
    with st.container(key="kpis"):
        a, b, c, e = st.columns([1.2, 1, 1, 1])
        a.metric("Total at risk", usd(sum(x["cents"] for x in rows)), border=True)
        b.metric(
            "SLA breach rate", f"{num / den:.1%}" if applicable else "N/A", border=True
        )
        c.metric(
            "Billing overcharges", sum(x["type"] == BILL for x in rows), border=True
        )
        e.metric("Quarantined", count, border=True)
    badges = "".join(
        f'<span><i style="background:{color}"></i>{label} <b>{usd(classes.get(k, 0))}</b></span>'
        for k, label, color in [
            ("Confirmed", "Flagged billing", "#bf3945"),
            ("Estimated", "Estimated costs", "#cb810f"),
            ("Unverified", "Unverified payable", "#6582ab"),
        ]
    )
    st.html(
        f'<div class="split">{badges}<span>{sum(x["confidence"] == "Unquantified" for x in rows)} unpriced</span><span>Gross exposure includes resolved cases</span></div>'
    )
    if not rows:
        return
    pending = [x for x in rows if x["status"] != "Resolved"]
    if pending:
        reason, value = next(iter(totals(pending, "reason").items()))
        cases = [x for x in pending if x["reason"] == reason]
        first = cases[0]
        with st.container(key="nextstep"):
            info, link = st.columns([4, 1], vertical_alignment="center")
            info.html(
                f"<p><b>Next action · {escape(action(first))}</b><br>{len(cases)} unresolved · {usd(value)} at risk · {escape(first['type'])} · Start with {escape(first['carrier'])} order {escape(first['order_id'])}</p>"
            )
            with link.popover("Evidence", width="stretch"):
                st.text(details(first, data[first["order_id"]])[0])
                st.caption("Source identifiers")
                st.json(first["refs"])
    with st.container(key="plots"):
        left, right = st.columns(2)
        chart(left, "carrier", "Exposure by carrier", "#1b599e", "#92b6dc", rows)
        chart(right, "type", "Exposure by issue", "#10776f", "#83bdb6", rows)
    st.subheader("Top remediation priorities")
    parts = []
    for i, (reason, v) in enumerate(list(totals(rows, "reason").items())[:3], 1):
        first = next(x for x in rows if x["reason"] == reason)
        parts.append(
            f'<div class="rank"><span>0{i}</span><div>{escape(action(first))}<small>{escape(reason)}</small></div><b>{usd(v)}</b></div>'
        )
    st.html("<div>" + "".join(parts) + "</div>")
    with st.expander("Exposure by tier and financial category"):
        for col, k in zip(st.columns(2), ["tier", "category"], strict=True):
            for label, v in totals(rows, k).items():
                col.html(
                    f'<div class="rank"><span></span>{escape(label)}<b>{usd(v)}</b></div>'
                )
    st.subheader("Highest individual exposures")


def fact(t, r, x):
    if t == "orders":
        head = f"{r['shipment_status']} · {r['carrier_code']}"
        line = f"Promised {stamp(r['promised_delivery_at'])}"
        sub = f"Order {usd(r['order_value'])} · Freight {usd(r['contracted_shipping_rate'])}"
    elif t == "tracking_events":
        head = r["event_type"]
        line = stamp(r["event_timestamp"])
        sub = f"{r['carrier_code']} · {r['event_id']} · {r['location']}"
    else:
        head = f"{r['invoice_id']} · {usd(r['amount'])}"
        line = f"{r['charge_type']} · {r['carrier_code']}"
        sub = stamp(r["invoice_date"])
        if x["invoice_id"] == r["invoice_id"]:
            head = "Selected · " + head
    st.html(
        f'<div class="fact"><strong>{escape(head)}</strong>{escape(line)}<small>{escape(sub)}</small></div>'
    )
