# Architect checklist

## Requirements
- [ ] Business capability, users, use cases, scope and exclusions
- [ ] Functional requirements and quality attributes
- [ ] Peak/average throughput, event size, growth and retention
- [ ] Latency, freshness, availability, durability and recovery targets

## Data and integration
- [ ] Source of truth and data ownership identified
- [ ] Batch/stream/hybrid choice justified
- [ ] API, queue, event log, CDC choice justified
- [ ] Event schema, versioning, key, partitioning and ordering defined
- [ ] Replay, deduplication and idempotency designed

## Reliability and operations
- [ ] Retry budget, backoff, DLQ and poison-message process
- [ ] Backpressure and capacity plan
- [ ] Metrics, logs, traces, freshness and consumer lag alerts
- [ ] Reconciliation and data-quality controls
- [ ] Backup/restore, RPO/RTO and disaster recovery test

## Security and governance
- [ ] Identity, least privilege and service-to-service authentication
- [ ] Encryption in transit/at rest and key management
- [ ] Classification, minimisation, retention and deletion
- [ ] Audit trail, lineage and access review

## Architecture decisions
- [ ] Alternatives and trade-offs documented in ADRs
- [ ] Cost model and operational ownership
- [ ] Failure modes and blast radius reviewed
- [ ] Load, chaos and recovery tests planned
