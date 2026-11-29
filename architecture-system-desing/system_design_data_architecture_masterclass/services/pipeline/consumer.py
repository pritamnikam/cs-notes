import json
from kafka import KafkaConsumer

consumer = KafkaConsumer(
    "payments",
    bootstrap_servers="redpanda:9092",
    group_id="learning-fraud-checker",
    auto_offset_reset="earliest",
    enable_auto_commit=False,
    value_deserializer=lambda b: json.loads(b.decode("utf-8")),
)
for message in consumer:
    event = message.value
    print("Received:", event)
    # In a real consumer, commit only after durable processing succeeds.
    consumer.commit()
