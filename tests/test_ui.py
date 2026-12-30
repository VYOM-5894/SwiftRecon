from email import policy
from email.parser import BytesParser

from streamlit.testing.v1 import AppTest

from swiftrecon.database import connect
from swiftrecon.engine import BILL, SLA, groups, ledger, reconcile
from swiftrecon.ingest import ingest, seed
from swiftrecon.report import details, export_email, verified


def test_app(monkeypatch, tmp_path):
    monkeypatch.setenv("SWIFT_DB", str(tmp_path / "ui.db"))
    a = AppTest.from_file("../app.py", default_timeout=20).run()
    assert not a.exception and len(a.metric) >= 4
    a.selectbox[2].select("Billing overcharge").run()
    assert not a.exception and a.metric[1].value == "N/A"
    for p in a.radio[0].options:
        a.radio[0].set_value(p).run()
        assert not a.exception


def test_templates():
    d = connect(":memory:")
    ingest(d, seed())
    reconcile(d)
    for t in [BILL, SLA]:
        x = next(x for x in ledger(d) if x["type"] == t)
        a, b = details(x, groups(d)[x["order_id"]])
        assert x["order_id"] in b and verified(d, x["id"], (a, b))
        assert not verified(d, x["id"], (a, b + " $99"))
        msg = BytesParser(policy=policy.default).parsebytes(export_email(b))
        assert msg["X-Unsent"] == "1" and msg["To"] is None
        assert (
            "Subject: "
            + str(msg["Subject"])
            + "\n\n"
            + msg.get_content().replace("\r\n", "\n").rstrip("\n")
            == b
        )
        if t == SLA:
            assert "Hello Partner 87," in b and "$" not in b and "arrived late" not in b


def test_separate_sessions_and_reset(monkeypatch):
    monkeypatch.delenv("SWIFT_DB", raising=False)
    a, b = [AppTest.from_file("../app.py", default_timeout=25).run() for _ in range(2)]
    assert a.session_state.workspace_dir.name != b.session_state.workspace_dir.name

    def click(app, label):
        next(btn for btn in app.button if btn.label == label).click().run()
        assert not app.exception

    a.radio[0].set_value("Data Ingestion").run()
    click(a, "Simulate dirty feed")
    assert a.metric[1].value == "$9,503.53"
    assert b.run().metric[0].value == "$9,144.31"
    click(b, "Escalate")
    click(a, "Restore sample data")
    assert a.metric[0].value == "$9,144.31" and a.metric[3].value == "3"
    b.radio[0].set_value("Audit Trail").run()
    assert b.dataframe[0].value["current"].tolist() == ["Escalated"]
    a.radio[0].set_value("Audit Trail").run()
    assert a.dataframe[0].value.empty
