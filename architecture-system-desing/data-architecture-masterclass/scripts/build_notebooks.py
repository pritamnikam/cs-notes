"""Generates the notebooks. Run: python scripts/build_notebooks.py"""
import nbformat as nbf
from pathlib import Path

def nb(cells):
    n = nbf.v4.new_notebook()
    n.cells = [nbf.v4.new_markdown_cell(c) if k == "md" else nbf.v4.new_code_cell(c) for k, c in cells]
    n.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    return n

NB1 = [
("md", "# 01 Lambda vs Kappa\nSame question, two designs: **total spend per user** from an event log.\nLambda = batch layer + speed layer + merge. Kappa = one stream job over a replayable log."),
("code", """import random
from collections import defaultdict
random.seed(7)
# The immutable log: (offset, user, amount, kind)
log = [(i, random.choice('ABC'), random.randint(1, 50), random.choice(['buy','buy','buy','refund'])) for i in range(1000)]
def signed(kind, amount): return amount if kind == 'buy' else -amount
truth = defaultdict(int)
for _, u, a, k in log: truth[u] += signed(k, a)
dict(truth)"""),
("md", "## Lambda\nBatch layer recomputes everything up to a cut-off (say last night). Speed layer only handles events after the cut-off. Serving layer adds them."),
("code", """CUTOFF = 800
def batch_layer(events):                      # slow, complete, recomputed from scratch
    view = defaultdict(int)
    for off, u, a, k in events:
        if off < CUTOFF: view[u] += signed(k, a)
    return view
def speed_layer(events):                      # fast, incremental, recent only
    view = defaultdict(int)
    for off, u, a, k in events:
        if off >= CUTOFF: view[u] += signed(k, a)
    return view
def serve(batch, speed):
    return {u: batch[u] + speed[u] for u in set(batch) | set(speed)}
lambda_result = serve(batch_layer(log), speed_layer(log))
assert lambda_result == dict(truth)
lambda_result"""),
("md", "## Kappa\nOne job. State is a fold over the log. A *new version* of the logic is just a replay from offset 0 into a new table."),
("code", """def stream_job(events, fold):
    state = defaultdict(int)
    for off, u, a, k in events: state[u] = fold(state[u], k, a)
    return dict(state)
v1 = stream_job(log, lambda s, k, a: s + signed(k, a))
assert v1 == dict(truth)
# Business changes: refunds now cost a 10% fee. Deploy v2, replay the whole log, switch over.
v2 = stream_job(log, lambda s, k, a: s + (a if k == 'buy' else -round(a * 1.1)))
print('v1', v1); print('v2', v2)"""),
("md", "## Takeaway\nLambda needed two code paths that had to agree (`batch_layer` and `speed_layer`). Kappa had one, and changing logic cost a replay. The price: you must keep the log long enough to replay."),
]

NB2 = [
("md", "# 02 Orchestration vs Choreography"),
("md", "## Orchestration: a conductor runs a DAG\nThe orchestrator knows the whole plan, order and retries."),
("code", """from graphlib import TopologicalSorter
import itertools
attempts = itertools.count()
def extract():   print('extract'); return [1, 2, 3]
def transform(): 
    if next(attempts) == 0: raise RuntimeError('flaky API')   # fails once
    print('transform')
def load():      print('load')
tasks = {'extract': extract, 'transform': transform, 'load': load}
dag = {'extract': set(), 'transform': {'extract'}, 'load': {'transform'}}
def run(dag, tasks, retries=2):
    for name in TopologicalSorter(dag).static_order():
        for attempt in range(retries + 1):
            try: tasks[name](); break
            except Exception as e: print(f'  {name} failed ({e}), retry {attempt+1}')
        else: raise SystemExit(f'{name} exhausted retries')
run(dag, tasks)"""),
("md", "## Choreography: services react to events\nNobody holds the whole plan. The flow emerges from subscriptions."),
("code", """from collections import defaultdict
class Bus:
    def __init__(self): self.subs = defaultdict(list); self.trace = []
    def on(self, topic, fn): self.subs[topic].append(fn)
    def emit(self, topic, data):
        self.trace.append(topic)
        for fn in self.subs[topic]: fn(data)
bus = Bus()
bus.on('order_placed',   lambda o: bus.emit('payment_done', o))      # billing
bus.on('order_placed',   lambda o: print('inventory reserved', o))   # inventory
bus.on('payment_done',   lambda o: bus.emit('shipped', o))           # shipping
bus.on('shipped',        lambda o: print('customer notified', o))
bus.emit('order_placed', {'id': 42})
bus.trace"""),
("md", "## Compare\nOrchestration: read the DAG to know the flow, easy retries, central dependency.\nChoreography: add a subscriber without touching others, but the flow only exists in the `trace`. In production you need distributed tracing to see it."),
]

NB3 = [
("md", "# 03 Idempotency and Replay\nBrokers usually guarantee **at-least-once** delivery, so duplicates happen. Correctness comes from idempotent processing."),
("code", """import random
random.seed(1)
events = [{'id': i, 'amount': 10} for i in range(100)]
def deliver(events):                    # at-least-once: some are delivered twice
    for e in events:
        yield e
        if random.random() < 0.2: yield e
delivered = list(deliver(events))
print(len(events), 'events ->', len(delivered), 'deliveries')"""),
("code", """naive = sum(e['amount'] for e in delivered)
table = {}
for e in delivered: table[e['id']] = e['amount']     # upsert by unique key
idempotent = sum(table.values())
print('naive', naive, '| idempotent', idempotent, '| truth', 1000)
assert idempotent == 1000 and naive > 1000"""),
("md", "## Replay\nBecause the upsert is idempotent, we can replay the whole log into a fresh table (backfill) and get the same answer."),
("code", """def rebuild(log):
    t = {}
    for e in log: t[e['id']] = e['amount']
    return t
assert rebuild(delivered) == rebuild(delivered + delivered) == table
print('replay and double replay give identical state')"""),
]

NB4 = [
("md", "# 04 Medallion layers\nBronze = raw as received. Silver = cleaned and deduplicated, bad rows quarantined. Gold = business aggregates."),
("code", """bronze = [
 {'id': 1, 'user': 'a', 'amount': '10.5', 'country': 'in'},
 {'id': 2, 'user': 'b', 'amount': '20',   'country': 'US'},
 {'id': 2, 'user': 'b', 'amount': '20',   'country': 'US'},   # duplicate delivery
 {'id': 3, 'user': 'c', 'amount': 'oops', 'country': 'IN'},   # bad amount
 {'id': 4, 'user': None, 'amount': '5',   'country': 'IN'},   # missing user
 {'id': 5, 'user': 'a', 'amount': '4.5',  'country': 'IN'},
]
silver, quarantine, seen = [], [], set()
for r in bronze:
    try:
        assert r['user'], 'missing user'
        row = {'id': r['id'], 'user': r['user'], 'amount': float(r['amount']), 'country': r['country'].upper()}
    except (AssertionError, ValueError) as e:
        quarantine.append((r, str(e))); continue
    if row['id'] in seen: continue          # dedupe by key
    seen.add(row['id']); silver.append(row)
print(len(bronze), 'bronze ->', len(silver), 'silver,', len(quarantine), 'quarantined')"""),
("code", """from collections import defaultdict
gold = defaultdict(float)
for r in silver: gold[r['country']] += r['amount']
# Quality gate: the gold total must equal the silver total
assert abs(sum(gold.values()) - sum(r['amount'] for r in silver)) < 1e-9
dict(gold)"""),
]

NB5 = [
("md", "# 05 Saga with compensation\nNo distributed transaction: each service commits locally, and on failure we run *compensating actions* in reverse."),
("code", """def run_saga(steps, fail_at=None):
    done = []
    for i, (name, do, undo) in enumerate(steps):
        try:
            if name == fail_at: raise RuntimeError(f'{name} failed')
            do(); done.append((name, undo)); print('ok  ', name)
        except RuntimeError as e:
            print('FAIL', e)
            for n, u in reversed(done): u(); print('undo', n)
            return False
    return True
state = {'stock': 5, 'charged': 0, 'shipped': 0}
steps = [
 ('reserve_stock', lambda: state.update(stock=state['stock']-1), lambda: state.update(stock=state['stock']+1)),
 ('charge_card',   lambda: state.update(charged=1),              lambda: state.update(charged=0)),
 ('ship',          lambda: state.update(shipped=1),              lambda: state.update(shipped=0)),
]
print(run_saga(steps), state)
state.update(stock=5, charged=0, shipped=0)
print(run_saga(steps, fail_at='ship'), state)
assert state == {'stock': 5, 'charged': 0, 'shipped': 0}   # fully rolled back"""),
]

NB6 = [
("md", "# 06 Kafka (Redpanda): Kappa replay\nNeeds `make up`. If the broker is unreachable the cells skip, so `make test` still passes."),
("code", """import os, json
BOOT = os.environ.get('KAFKA_BOOTSTRAP', 'localhost:9092')
try:
    from kafka import KafkaProducer, KafkaConsumer
    KafkaProducer(bootstrap_servers=BOOT, request_timeout_ms=3000, api_version_auto_timeout_ms=3000).close()
    READY = True
except Exception as e:
    READY = False; print('Skipping (broker not reachable):', type(e).__name__)"""),
("code", """TOPIC = 'orders'
if READY:
    prod = KafkaProducer(bootstrap_servers=BOOT, value_serializer=lambda v: json.dumps(v).encode(), key_serializer=str.encode)
    for i in range(30):
        prod.send(TOPIC, key='ABC'[i % 3], value={'user': 'ABC'[i % 3], 'amount': i + 1})
    prod.flush(); print('produced 30 events')"""),
("code", """def consume(group, fold):
    c = KafkaConsumer(TOPIC, bootstrap_servers=BOOT, group_id=group, auto_offset_reset='earliest',
                      consumer_timeout_ms=5000, value_deserializer=lambda b: json.loads(b))
    state = {}
    for m in c: state[m.value['user']] = fold(state.get(m.value['user'], 0), m.value['amount'])
    c.close(); return state
if READY:
    import uuid
    v1 = consume('v1-' + uuid.uuid4().hex[:6], lambda s, a: s + a)
    v2 = consume('v2-' + uuid.uuid4().hex[:6], lambda s, a: s + 2 * a)   # new logic = new group = replay from offset 0
    print('v1', v1); print('v2', v2)"""),
]

NB7 = [
("md", "# 07 Transactional outbox (Postgres)\nSave the order and its event in **one transaction**. A relay publishes unsent rows later. Needs `make up`; skips otherwise."),
("code", """import os
DSN = os.environ.get('PG_DSN', 'postgresql://lab:lab@localhost:5432/lab')
try:
    import psycopg
    conn = psycopg.connect(DSN, connect_timeout=3, autocommit=False); READY = True
    with conn.cursor() as c:
        c.execute('DROP TABLE IF EXISTS outbox, orders')
        c.execute('CREATE TABLE orders(id int primary key, item text)')
        c.execute('CREATE TABLE outbox(id serial primary key, topic text, payload text, published bool default false)')
    conn.commit()
except Exception as e:
    READY = False; print('Skipping (Postgres not reachable):', type(e).__name__)"""),
("code", """if READY:
    def place_order(oid, item, fail=False):
        try:
            with conn.cursor() as c:
                c.execute('INSERT INTO orders VALUES (%s,%s)', (oid, item))
                if fail: raise RuntimeError('crash before event written')
                c.execute('INSERT INTO outbox(topic,payload) VALUES (%s,%s)', ('order_placed', f'{{"id":{oid}}}'))
            conn.commit()
        except RuntimeError:
            conn.rollback()
    place_order(1, 'book'); place_order(2, 'pen', fail=True)
    with conn.cursor() as c:
        c.execute('SELECT count(*) FROM orders'); o = c.fetchone()[0]
        c.execute('SELECT count(*) FROM outbox'); e = c.fetchone()[0]
    print('orders', o, 'events', e); assert o == e == 1   # never one without the other"""),
("code", """if READY:
    published = []
    with conn.cursor() as c:
        c.execute('SELECT id, topic, payload FROM outbox WHERE NOT published ORDER BY id FOR UPDATE SKIP LOCKED')
        for oid, topic, payload in c.fetchall():
            published.append((topic, payload))      # in real life: producer.send(topic, payload)
            c.execute('UPDATE outbox SET published = true WHERE id = %s', (oid,))
    conn.commit(); print('relayed', published)"""),
]

out = Path(__file__).resolve().parent.parent / "notebooks"
for name, cells in [("01_lambda_vs_kappa", NB1), ("02_orchestration_vs_choreography", NB2), ("03_idempotency_and_replay", NB3), ("04_medallion_layers", NB4), ("05_saga_compensation", NB5), ("06_kafka_kappa_replay", NB6), ("07_outbox_postgres", NB7)]:
    nbf.write(nb(cells), out / f"{name}.ipynb")
print("ok")
