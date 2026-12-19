"""Small integration checks using native output plus explicitly synthetic failure inputs."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from Connect import Observer, Series, load_baseline, new_ledger, read_native


def expect_failure(action):
    try:
        action()
    except (ValueError, KeyError):
        return
    raise AssertionError("Expected failure")


def test(agent, annual, fiscal):
    sys.path.insert(0, str(agent / "Code"))
    from spe_agents.adapters import SQAdapter
    from spe_agents.ledger import SECTORS

    frames = read_native(annual, fiscal, Series("SQ"))
    original = new_ledger(frames, agent / "Data/Opening_Balance_Sheet.csv", SQAdapter())
    observer = Observer(original)
    first = observer.trial(2026)
    assert observer.trial(2026) == first
    assert original.out == [] and original.led.flows == []
    observer.discard()
    expect_failure(observer.commit)
    observer.trial(2026)
    observer.commit()
    expect_failure(observer.commit)
    expect_failure(lambda: observer.trial(2026))
    assert len(observer.state.out) == 1
    stock = observer.state.K
    assets, liabilities = dict(observer.state.led.A["HH"]), dict(observer.state.led.L["HH"])
    before = len(observer.state.led.flows)
    second = observer.trial(2027)
    assert second["K_open"] == stock
    assert abs(sum(second["NL_"+s] for s in SECTORS)) < 1e-8
    assert observer.state.led.A["HH"] == assets and observer.state.led.L["HH"] == liabilities
    assert len(observer.state.led.flows) == before

    class FailingAdapter(SQAdapter):
        def rules(self, year, state):
            raise ValueError("Artificial failure after begin_year")

    observer.state.adapter = FailingAdapter()
    expect_failure(lambda: observer.trial(2027))
    expect_failure(observer.commit)
    assert len(observer.state.out) == 1 and len(observer.state.led.flows) == before
    assert observer.next_year == 2027
    observer.state.adapter = SQAdapter()
    observer.trial(2027)
    observer.commit()
    snap = observer.state.led.snapshots
    closes = {(s,i):(ca,cl) for y,s,i,oa,ol,ca,cl,flow,rv in snap if y == 2026}
    opens = {(s,i):(oa,ol) for y,s,i,oa,ol,ca,cl,flow,rv in snap if y == 2027}
    assert closes == opens
    print("PASS repeated trials, discard, duplicate/out-of-order commit, partial failure and retry, financial and capital roll-forward")

    with TemporaryDirectory() as tmp:
        p = Path(tmp)/"test.json"
        r = dict(sector="HH", item="deposit", period="2025", timing="CLOSE", side="A",
                 unit="JPY_TRN_NOMINAL", source_ref="ARTIFICIAL TEST ONLY", definition="test balance",
                 value=None, status="MISSING", missing_reason="unavailable")
        doc = dict(schema="spe-agent-baseline-v1", model_year=2026,
                   observed_accounts=[r], opening_2026=[dict(r, period="2026",timing="OPEN")],
                   flows_2026=[dict(r, item="contribution",period="2026",timing="FLOW")])
        p.write_text(json.dumps(doc))
        assert load_baseline(p)["opening_2026"][0]["value"] is None
        doc["flows_2026"][0]["unit"] = "JPY"
        p.write_text(json.dumps(doc))
        expect_failure(lambda: load_baseline(p))
        del doc["flows_2026"]
        p.write_text(json.dumps(doc))
        expect_failure(lambda: load_baseline(p))
    print("PASS baseline null preservation, invalid unit rejection and missing section rejection (artificial test)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for flag in ("agent", "annual", "fiscal"):
        p.add_argument(flag, type=Path)
    a = p.parse_args()
    test(a.agent, a.annual, a.fiscal)
