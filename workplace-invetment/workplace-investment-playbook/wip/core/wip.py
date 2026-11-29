"""Core teaching logic for the Workplace Investment Playbook.
Single source of truth used by the API service, notebooks and tests.
Limits are teaching defaults (2026 values as understood at writing time).
ALWAYS verify against current IRS/DOL guidance before real-world use."""
from __future__ import annotations
import math, random, statistics
from dataclasses import dataclass, field
from datetime import date

LIMITS = {
    "402g_deferral": 24500, "catch_up_50plus": 8000, "415c_annual_additions": 72000,
    "401a17_comp": 360000, "hce_comp_threshold": 160000,
}

# ---------- 1. Contributions, match, vesting ----------
def employer_match(salary: float, deferral_pct: float, tiers=((1.0, 0.03), (0.5, 0.02))) -> float:
    """tiers = ((match_rate, band_width_as_pct_of_pay), ...). Default = basic safe harbor."""
    comp = min(salary, LIMITS["401a17_comp"])
    remaining, total = deferral_pct, 0.0
    for rate, band in tiers:
        used = min(remaining, band)
        total += used * rate * comp
        remaining -= used
        if remaining <= 0:
            break
    return round(total, 2)

def employee_deferral(salary: float, pct: float, age: int = 30) -> float:
    cap = LIMITS["402g_deferral"] + (LIMITS["catch_up_50plus"] if age >= 50 else 0)
    return round(min(salary * pct, cap), 2)

def vested_pct(years: float, schedule: str = "graded6") -> float:
    if schedule == "cliff3":
        return 1.0 if years >= 3 else 0.0
    if schedule == "graded6":  # 20%/yr from year 2
        return 0.0 if years < 2 else min(1.0, 0.2 * (math.floor(years) - 1))
    if schedule == "immediate":
        return 1.0
    raise ValueError("unknown schedule")

# ---------- 2. Unit-value recordkeeping ----------
@dataclass
class Ledger:
    """Tiny daily-valuation ledger: money -> units at that day's NAV."""
    nav: dict = field(default_factory=dict)       # (fund, date) -> price
    units: dict = field(default_factory=dict)     # (participant, fund) -> units
    log: list = field(default_factory=list)

    def set_nav(self, fund: str, d: date, price: float):
        self.nav[(fund, d)] = price

    def post(self, participant: str, fund: str, amount: float, d: date, kind="contribution"):
        price = self.nav[(fund, d)]
        u = round(amount / price, 6)
        self.units[(participant, fund)] = round(self.units.get((participant, fund), 0) + u, 6)
        self.log.append((d, participant, fund, kind, amount, price, u))
        return u

    def balance(self, participant: str, d: date) -> float:
        return round(sum(u * self.nav[(f, d)] for (p, f), u in self.units.items() if p == participant), 2)

    def reconcile(self, custodian_units: dict) -> dict:
        """Compare recordkeeper units vs custodian omnibus units -> breaks."""
        mine = {}
        for (p, f), u in self.units.items():
            mine[f] = round(mine.get(f, 0) + u, 6)
        return {f: round(mine.get(f, 0) - custodian_units.get(f, 0), 6)
                for f in set(mine) | set(custodian_units) if abs(mine.get(f, 0) - custodian_units.get(f, 0)) > 1e-4}

# ---------- 3. Nondiscrimination testing (simplified ADP) ----------
def adp_test(hce_rates: list[float], nhce_rates: list[float]) -> dict:
    h, n = statistics.mean(hce_rates), statistics.mean(nhce_rates)
    limit = n * 2 if n <= 0.02 else (n + 0.02 if n <= 0.08 else n * 1.25)
    limit = round(limit, 6)
    return {"hce_avg": round(h, 6), "nhce_avg": round(n, 6), "limit": limit,
            "passes": h <= limit + 1e-9, "excess_pct": round(max(0, h - limit), 6)}

# ---------- 4. Goal-based projection ----------
def glide_equity(years_left: int) -> float:
    return max(0.30, min(0.90, 0.30 + 0.60 * years_left / 40))

def project(balance, annual_contrib, years, goal, n=3000, seed=7,
            eq=(0.07, 0.17), bond=(0.03, 0.06), glide=True) -> dict:
    rng = random.Random(seed); hits, finals = 0, []
    for _ in range(n):
        b = balance
        for y in range(years):
            w = glide_equity(years - y) if glide else 0.7
            r = w * rng.gauss(*eq) + (1 - w) * rng.gauss(*bond)
            b = (b + annual_contrib) * (1 + r)
        finals.append(b); hits += b >= goal
    finals.sort()
    return {"prob_reach_goal": round(hits / n, 3), "p10": round(finals[n // 10]),
            "median": round(finals[n // 2]), "p90": round(finals[9 * n // 10])}

# ---------- 5. Agentic assistant (rule-based router; swap in an LLM later) ----------
TOOLS = {"match": employer_match, "vesting": vested_pct, "adp": adp_test}
BLOCKED = ("transfer", "withdraw", "change beneficiary")   # human-approval actions

def agent(request: str, **kw) -> dict:
    """Guardrail pattern: classify -> check policy -> call read-only tool -> audit."""
    r = request.lower()
    if any(b in r for b in BLOCKED):
        return {"action": "escalate_to_human", "reason": "money movement / irreversible", "audit": request}
    for name in TOOLS:
        if name in r:
            return {"action": f"call:{name}", "result": TOOLS[name](**kw), "audit": request}
    return {"action": "answer_from_knowledge_base", "audit": request}
