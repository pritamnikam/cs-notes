import json, pathlib
def nb(title, cells):
    out = []
    for kind, src in cells:
        c = {"cell_type": kind, "metadata": {}, "source": src.strip("\n").splitlines(True)}
        if kind == "code": c.update(outputs=[], execution_count=None)
        out.append(c)
    return {"cells": out, "nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}}
H = "import sys; sys.path.insert(0, '..')\nfrom core.wip import *\n"
N = {
"01_contributions_match_vesting": [
 ("markdown", "# 01 Contributions, match and vesting\n**Analogy:** the match is a coupon your employer offers: you only get it if you shop (defer). Vesting is how long you must stay before the coupon is yours."),
 ("code", H + "for pct in (0.0, 0.03, 0.05, 0.10):\n    print(f'defer {pct:.0%} -> match ${employer_match(100000, pct):,.0f}')"),
 ("markdown", "**Exercise:** change `tiers` to a 50% match on the first 6% and compare."),
 ("code", "print(employer_match(100000, 0.06, tiers=((0.5, 0.06),)))\nfor y in range(0, 8): print(y, vested_pct(y))")],
"02_unit_accounting_recordkeeping": [
 ("markdown", "# 02 Unit-value accounting\n**Analogy:** a pooled fund is a shared pizza. Units are slices; NAV is the price per slice. Recordkeepers track slices per person; the custodian holds the whole pizza (omnibus)."),
 ("code", H + "from datetime import date\nL = Ledger(); d1, d2 = date(2026,1,2), date(2026,1,5)\nL.set_nav('EQ', d1, 10.0); L.set_nav('EQ', d2, 10.5)\nL.post('amy','EQ',500,d1); L.post('raj','EQ',300,d1)\nprint(L.balance('amy', d2), L.balance('raj', d2))"),
 ("markdown", "## Reconciliation: find a break"),
 ("code", "print(L.reconcile({'EQ': 79}))   # custodian says 79 units, we say 80 -> break of 1")],
"03_goal_based_projection": [
 ("markdown", "# 03 Goal-based projection\nInstead of showing a balance, show **the chance of reaching the goal**. Monte Carlo draws many possible market paths."),
 ("code", H + "for contrib in (6000, 10000, 15000):\n    print(contrib, project(40000, contrib, 25, 750000))"),
 ("code", "print('with glide path   ', project(40000, 10000, 25, 750000))\nprint('without glide path', project(40000, 10000, 25, 750000, glide=False))")],
"04_nondiscrimination_testing": [
 ("markdown", "# 04 ADP test (simplified)\nPlans must not favor highly compensated employees (HCEs). If they do, the plan refunds excess or adds corrective contributions."),
 ("code", H + "print(adp_test([0.06, 0.08], [0.03, 0.04]))\nprint(adp_test([0.09, 0.10], [0.03, 0.04]))"),
 ("markdown", "Safe harbor plans skip this test by giving a required match or nonelective contribution.")],
"05_agentic_ai_plan_assistant": [
 ("markdown", "# 05 Agentic assistant with guardrails\nPattern: classify -> policy check -> read-only tool -> audit. Money movement always goes to a human. Replace the rule router with an LLM later; keep the guardrails."),
 ("code", H + "print(agent('what is my employer match?', salary=90000, deferral_pct=0.05))\nprint(agent('please withdraw my balance'))\nprint(agent('how does a rollover work?'))")],
}
for name, cells in N.items():
    pathlib.Path(f"notebooks/{name}.ipynb").write_text(json.dumps(nb(name, cells), indent=1))
