import json, time, uuid
from datetime import datetime, timezone
from kafka import KafkaProducer

producer = KafkaProducer(
    bootstrap_servers="redpanda:9092",
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    key_serializer=lambda k: k.encode("utf-8"),
    acks="all",
)
for i in range(10):
    event = {
        "event_id": str(uuid.uuid4()),
        "event_type": "PaymentCaptured",
        "payment_id": f"pay-{i:04d}",
        "amount_minor": 1000 + i * 125,
        "currency": "INR",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
    }
    producer.send("payments", key=event["payment_id"], value=event)
producer.flush()
print("Published 10 events")
