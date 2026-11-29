import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from datetime import date
from core.wip import *

def test_match_safe_harbor():
    assert employer_match(100000, 0.05) == 4000.0
    assert employer_match(100000, 0.02) == 2000.0
    assert employer_match(100000, 0.0) == 0.0
def test_comp_cap():
    assert employer_match(1_000_000, 0.06) == round(360000 * 0.04, 2)
def test_deferral_cap():
    assert employee_deferral(500000, 0.5, 30) == 24500
    assert employee_deferral(500000, 0.5, 55) == 32500
def test_vesting():
    assert vested_pct(1) == 0 and vested_pct(2) == 0.2 and vested_pct(6) == 1.0 and vested_pct(3, "cliff3") == 1
def test_ledger_and_recon():
    L = Ledger(); d1, d2 = date(2026, 1, 2), date(2026, 1, 3)
    for d, p in ((d1, 10.0), (d2, 11.0)): L.set_nav("EQ", d, p)
    assert L.post("amy", "EQ", 1000, d1) == 100
    assert L.balance("amy", d2) == 1100.0
    assert L.reconcile({"EQ": 100}) == {}
    assert L.reconcile({"EQ": 99}) == {"EQ": 1.0}
def test_adp():
    assert adp_test([0.05], [0.03])["passes"] is True
    assert adp_test([0.07], [0.03])["passes"] is False
def test_project_and_agent():
    p = project(50000, 10000, 20, 400000, n=500)
    assert 0 <= p["prob_reach_goal"] <= 1 and p["p10"] <= p["median"] <= p["p90"]
    assert agent("please withdraw all")["action"] == "escalate_to_human"
    assert agent("compute match", salary=80000, deferral_pct=0.04)["result"] == 2800.0
