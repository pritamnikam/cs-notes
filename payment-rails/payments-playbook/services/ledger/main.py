"""Teaching ledger: idempotent payments + double-entry. In-memory, not for production."""
from collections import defaultdict
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Payment Ledger Lab")
entries, balances, seen = [], defaultdict(int), {}

class Payment(BaseModel):
    from_account: str
    to_account: str
    amount_cents: int

@app.post("/payments")
def pay(p: Payment, idempotency_key: str = Header(...)):
    if idempotency_key in seen:          # retry: return the first result
        return {**seen[idempotency_key], "replayed": True}
    if p.amount_cents <= 0:
        raise HTTPException(400, "amount must be positive")
    entries.append(("debit", p.from_account, p.amount_cents))
    entries.append(("credit", p.to_account, p.amount_cents))
    balances[p.from_account] -= p.amount_cents
    balances[p.to_account] += p.amount_cents
    seen[idempotency_key] = {"status": "captured", "amount_cents": p.amount_cents}
    return {**seen[idempotency_key], "replayed": False}

@app.get("/balances")
def get_balances():
    assert sum(balances.values()) == 0   # ledger always nets to zero
    return dict(balances)
