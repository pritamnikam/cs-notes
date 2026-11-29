from datetime import date
from fastapi import FastAPI
from pydantic import BaseModel
from core import wip

app = FastAPI(title="Workplace Investment Playbook API", version="1.0")
LEDGER = wip.Ledger()

class MatchIn(BaseModel):
    salary: float; deferral_pct: float
class AdpIn(BaseModel):
    hce_rates: list[float]; nhce_rates: list[float]
class ProjIn(BaseModel):
    balance: float; annual_contrib: float; years: int; goal: float
class PostIn(BaseModel):
    participant: str; fund: str; amount: float; nav: float; day: date
class AgentIn(BaseModel):
    request: str; args: dict = {}

@app.get("/health")
def health(): return {"status": "ok"}
@app.get("/limits")
def limits(): return wip.LIMITS
@app.post("/match")
def match(i: MatchIn): return {"employer_match": wip.employer_match(i.salary, i.deferral_pct)}
@app.post("/adp")
def adp(i: AdpIn): return wip.adp_test(i.hce_rates, i.nhce_rates)
@app.post("/goal/projection")
def proj(i: ProjIn): return wip.project(i.balance, i.annual_contrib, i.years, i.goal)
@app.post("/ledger/post")
def post(i: PostIn):
    LEDGER.set_nav(i.fund, i.day, i.nav)
    u = LEDGER.post(i.participant, i.fund, i.amount, i.day)
    return {"units": u, "balance": LEDGER.balance(i.participant, i.day)}
@app.post("/agent")
def agent(i: AgentIn): return wip.agent(i.request, **i.args)
