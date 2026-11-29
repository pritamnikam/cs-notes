# Payments Master Playbook — Architect Edition

**Audience:** learners progressing from beginner to solution / enterprise payment architect.
**Reference date:** 28 November 2026. Regulatory status must be rechecked before production decisions.
**Learning approach:** business + technology, India-first with US, EU and global comparisons.

> Educational material only. It is not legal, compliance, investment or implementation advice. Confirm current laws, regulator directions, scheme rulebooks and contracts with qualified specialists.

## How to use this playbook

- Follow modules in order; complete the notebook lab for each module.
- For every payment flow, identify payer, payee, PSPs, rail operator, clearing arrangement, settlement asset and legal finality point.
- Distinguish customer confirmation from clearing, settlement and reconciliation.
- Maintain a glossary and an architecture decision log as you learn.

## 12-module roadmap

| # | Module | Architect outcome |
|---:|---|---|
| 1 | Money, Banking and Payment Foundations | Explain what money is, how bank deposits work, and how payment systems move value. |
| 2 | Payment Lifecycle and Transaction State | Model initiation, authentication, authorisation, routing, clearing, settlement, returns, refunds, disputes and reconciliation. |
| 3 | Payment Rails, Schemes and Domestic Systems | Compare cards, ACH, wires, RTGS, instant payments, UPI, SEPA, PIX, FedNow, RTP and SWIFT. |
| 4 | Payment Business Models and Unit Economics | Understand issuer, acquirer, processor, gateway, PSP, PayFac, wallet, orchestration, remittance and network economics. |
| 5 | Payment Engineering: APIs, Ledgers and Reliability | Design robust payment services using APIs, idempotency, double-entry accounting, event-driven patterns and reconciliation. |
| 6 | Standards, Messaging and Interoperability | Understand ISO 8583, ISO 20022, EMV, PCI DSS, API security and financial data models. |
| 7 | Security, Fraud, AML and Compliance | Design layered controls for identity, authentication, sanctions, transaction monitoring, fraud and operational risk. |
| 8 | Cross-Border Payments, FX and Correspondent Banking | Understand correspondent banking, SWIFT messaging, nostro/vostro, FX, liquidity, remittances and payment transparency. |
| 9 | Blockchain, Stablecoins, Tokenized Deposits and CBDCs | Evaluate digital assets as payment and settlement infrastructure, including custody, issuance, redemption and legal claims. |
| 10 | Agentic AI and Autonomous Payments | Design safe payment execution by AI agents using identity, consent, delegated authority, policy enforcement and audit. |
| 11 | Enterprise Payment Architecture and Operating Model | Translate business requirements into target architecture, integrations, resilience, data governance and operating model. |
| 12 | Capstone: Design an End-to-End Payment Platform | Synthesize business, rails, engineering, risk, compliance and operations into an architecture that can be reviewed and defended. |

## The universal payment mental model

1. **Initiate:** a payer or authorised actor creates a payment instruction.
2. **Authenticate:** establish who is acting, where required.
3. **Authorise:** determine whether the actor may perform the action and whether funds/credit/rules permit it.
4. **Risk and compliance:** apply fraud, AML, sanctions and other controls as appropriate.
5. **Route:** select the scheme, bank, processor or network.
6. **Clear:** exchange, validate and calculate obligations according to the rail.
7. **Settle:** discharge obligations using the relevant settlement asset and arrangement.
8. **Reconcile:** compare internal records with external confirmations, statements and settlement reports.
9. **Resolve exceptions:** handle returns, reversals, refunds, disputes, chargebacks and investigations.

Not every rail uses these steps in exactly this order. Some steps are combined, asynchronous or performed by different participants.

```mermaid
flowchart TD
 A[Payment request] --> B[Identity and authority]
 B --> C[Risk and compliance]
 C --> D[Route to rail]
 D --> E[External processing]
 E --> F[Clearing]
 F --> G[Settlement]
 G --> H[Reconciliation]
 E --> I[Pending / timeout / exception]
 I --> J[Status inquiry and controlled recovery]
 J --> H
```

## Module teaching notes

### Module 01: Money, Banking and Payment Foundations

**Learning outcome:** Explain what money is, how bank deposits work, and how payment systems move value.

**Business perspective**
Payments solve a trust and coordination problem: a payer instructs a regulated or trusted system to transfer value to a payee. Businesses care about reach, acceptance, cost, speed, certainty, and customer experience.

**Technical perspective**
Separate the payment instrument, account, messaging network, clearing arrangement, settlement asset, and ledger. A payment message is an instruction or information; it is not necessarily the money itself.

**Analogy**
A payment rail is like a transport network. The instruction is the shipping label; the rail is the route; settlement is the actual financial discharge between participants.

**Architecture flow**

```mermaid
flowchart LR
 P[Payer] --> PSP[Payment service provider]
 PSP --> R[Payment rail]
 R --> B[Payee bank / wallet]
 B --> Y[Payee]
 R --> S[Interbank settlement asset]
```

**Case study**
A customer pays ₹500 to a local merchant using an account-to-account instant payment. The app confirmation, beneficiary credit, interbank settlement, and merchant reconciliation are related but distinct events.

**Regulatory and standards lens**
India: Payment and Settlement Systems Act, 2007; RBI authorisation and oversight. Compare with US Federal Reserve/FinCEN and EU payment-services framework. Determine regulated activity before choosing a licence or partner.

**Hands-on exercise**
Classify each item as instrument, message/network, account, settlement asset, or service: debit card, ISO 8583 message, UPI, bank deposit, central-bank reserve, payment gateway.

**Architect review question**
Draw the ecosystem boundary. Identify who owes whom, what asset settles the obligation, who operates the system, and where legal finality occurs.

**Notebook:** `notebooks/module_01.ipynb`

### Module 02: Payment Lifecycle and Transaction State

**Learning outcome:** Model initiation, authentication, authorisation, routing, clearing, settlement, returns, refunds, disputes and reconciliation.

**Business perspective**
The lifecycle determines customer experience, merchant cash flow, operational workload, and loss exposure. 'Instant confirmation' does not always mean final interbank settlement or immediate merchant availability.

**Technical perspective**
Use an explicit state machine. Treat timeouts as unknown outcomes, not automatic failures. Persist provider references, idempotency keys, timestamps, status reason codes, and immutable event history.

**Analogy**
A parcel can be booked, accepted, routed, delivered, and reconciled. A tracking update is not the same thing as the parcel physically arriving.

**Architecture flow**

```mermaid
sequenceDiagram
 participant C as Customer
 participant M as Merchant
 participant P as PSP
 participant R as Rail / Bank
 C->>M: Request payment
 M->>P: Create payment
 P->>R: Authorise / route
 R-->>P: Accepted, declined or pending
 P-->>M: Status
 R->>R: Clear and settle per scheme
 M->>P: Reconcile
```

**Case study**
A bank debits a customer, but the merchant times out before receiving confirmation. The correct response is status inquiry and idempotent retry, not blindly creating a new payment.

**Regulatory and standards lens**
Scheme rules define cut-offs, returns, reversals, disputes and finality. Consumer protections differ by jurisdiction and payment type; map each lifecycle event to the relevant rulebook.

**Hands-on exercise**
Create a state-transition table. Include CREATED, PENDING, AUTHORISED, SUCCEEDED, DECLINED, REVERSED, REFUNDED, DISPUTED, and EXPIRED. Define allowed transitions and terminal states.

**Architect review question**
Specify the source of truth for status, timeout recovery, event ordering, duplicate handling, reversals, and customer-visible status semantics.

**Notebook:** `notebooks/module_02.ipynb`

### Module 03: Payment Rails, Schemes and Domestic Systems

**Learning outcome:** Compare cards, ACH, wires, RTGS, instant payments, UPI, SEPA, PIX, FedNow, RTP and SWIFT.

**Business perspective**
Choose rails by use case: consumer checkout, payroll, bill payment, high-value treasury, cross-border remittance, or 24/7 account-to-account transfer. Reach and rules often matter more than raw speed.

**Technical perspective**
Compare addressing, message formats, clearing model, settlement asset, operating hours, irrevocability, liquidity, limits, returns, dispute model, and participant access.

**Analogy**
Road, railway, metro and air routes all move people, but have different capacity, access rules, schedules and economics. Payment rails have similar trade-offs.

**Architecture flow**

```mermaid
flowchart TB
 A[Payment need] --> B{Use case}
 B --> C[Retail checkout: cards]
 B --> D[Bulk low-value: ACH / batch]
 B --> E[Urgent high-value: RTGS / wire]
 B --> F[Instant account transfer: UPI / RTP / FedNow / PIX]
 B --> G[Cross-border messaging and correspondent banking: SWIFT]
```

**Case study**
Compare an Indian UPI merchant payment with a US ACH credit and a high-value RTGS transfer. All move value, but their operating model, settlement, returns and user experience differ.

**Regulatory and standards lens**
India: RBI and NPCI rules. US: Federal Reserve services, The Clearing House, NACHA and applicable laws. EU: SEPA scheme rulebooks and EU payment legislation. Always use current scheme documentation.

**Hands-on exercise**
Build a rail selection matrix for a ₹2 lakh urgent supplier payment, a ₹500 coffee purchase, monthly salaries, and a cross-border supplier invoice.

**Architect review question**
Never compare rails only by 'instant'. Compare customer confirmation, clearing, settlement finality, liquidity, reach, cost, reversibility and legal framework.

**Notebook:** `notebooks/module_03.ipynb`

### Module 04: Payment Business Models and Unit Economics

**Learning outcome:** Understand issuer, acquirer, processor, gateway, PSP, PayFac, wallet, orchestration, remittance and network economics.

**Business perspective**
Revenue may come from merchant discount, interchange, scheme fees, processing fees, subscription, FX spread, float where legally permitted, value-added services, or lending. Gross volume is not revenue.

**Technical perspective**
Map the commercial contract to transaction events and ledger accounts. Fee calculation must be deterministic, auditable, versioned, and reconcilable.

**Analogy**
A marketplace brings buyers and sellers together and charges for enabling the transaction. Payment companies similarly monetise acceptance, routing, risk, processing or access.

**Architecture flow**

```mermaid
flowchart LR
 C[Cardholder] --> I[Issuer]
 C --> M[Merchant]
 M --> A[Acquirer / PSP]
 A <--> N[Card network]
 N <--> I
 A -->|Net merchant proceeds| M
```

**Case study**
For a hypothetical ₹1,000 card sale with a 2% merchant fee, calculate merchant proceeds and illustrative fee distribution. Do not mistake the illustration for a regulated or universal rate.

**Regulatory and standards lens**
Interchange and merchant fees may be regulated or constrained by scheme rules and local law. Disclosures, safeguarding, escrow, settlement timing and licensing obligations depend on the business model and jurisdiction.

**Hands-on exercise**
Calculate contribution margin for 1 million transactions: average ticket ₹800, net revenue 0.35%, processing cost ₹1.20/txn, fraud loss 4 bps of volume, support cost ₹0.10/txn.

**Architect review question**
Understand who holds funds, who contracts with merchant, who bears fraud/chargeback risk, who sets pricing, and which entity is regulated.

**Notebook:** `notebooks/module_04.ipynb`

### Module 05: Payment Engineering: APIs, Ledgers and Reliability

**Learning outcome:** Design robust payment services using APIs, idempotency, double-entry accounting, event-driven patterns and reconciliation.

**Business perspective**
Reliability is a commercial feature. Duplicate charges, missing credits, delayed settlement and poor status visibility create support cost, merchant churn and regulatory exposure.

**Technical perspective**
Use idempotency keys, durable state, append-only ledger entries, outbox/inbox patterns, deduplication, bounded retries, circuit breakers, reconciliation and observability. Avoid assuming exactly-once delivery across distributed systems.

**Analogy**
A restaurant bill has an order, payment attempt, receipt and accounting record. A failed printer does not mean the customer should be charged again.

**Architecture flow**

```mermaid
flowchart LR
 API[Payment API] --> ORCH[Orchestrator]
 ORCH --> RISK[Risk checks]
 ORCH --> AD[Adapter] --> EXT[External rail]
 ORCH --> DB[(Payment DB)]
 DB --> OUT[Outbox] --> BUS[Event bus]
 BUS --> LEDGER[Double-entry ledger]
 BUS --> REC[Reconciliation]
```

**Case study**
External provider times out after accepting a payment. Persist PENDING, query provider status using the original reference, and only retry safely under the provider's idempotency contract.

**Regulatory and standards lens**
Security, outsourcing, resilience, data retention and incident reporting obligations vary by regulated entity. In India, study RBI cyber resilience and digital payment security directions applicable to the entity type.

**Hands-on exercise**
Implement a simple idempotent payment API simulation. Submit the same key twice and verify one financial operation is recorded.

**Architect review question**
Define consistency boundaries, ledger posting rules, idempotency scope/retention, provider timeout handling, replay strategy, reconciliation ownership and recovery objectives.

**Notebook:** `notebooks/module_05.ipynb`

### Module 06: Standards, Messaging and Interoperability

**Learning outcome:** Understand ISO 8583, ISO 20022, EMV, PCI DSS, API security and financial data models.

**Business perspective**
Standards reduce bilateral integration cost and improve interoperability, but implementations still differ through profiles, versions, optional fields, local rules and certification.

**Technical perspective**
ISO 8583 is widely used in card transaction messaging. ISO 20022 provides a rich financial messaging methodology and data model. EMV specifications cover card-present security and payment tokenisation. OAuth/OIDC/FAPI address API authorization and identity use cases.

**Analogy**
Standards are shared grammar. Two people can speak the same language but still misunderstand each other if they use different dialects, forms or business meanings.

**Architecture flow**

```mermaid
flowchart TB
 APP[Merchant / bank application] --> API[API profile: OAuth / FAPI]
 API --> MSG[Payment message: ISO 8583 or ISO 20022]
 MSG --> NET[Network / scheme rules]
 NET --> SEC[Security controls: PCI DSS / EMV]
```

**Case study**
A cross-border ISO 20022 migration can improve structured remittance data, but truncation, inconsistent field usage and poor data quality can still undermine straight-through processing.

**Regulatory and standards lens**
PCI DSS is an industry security standard for entities in scope, not a general payment licence. EMVCo specifications and ISO standards are not automatically legislation; contractual or regulatory adoption gives them practical force.

**Hands-on exercise**
Map payment data fields: amount, currency, debtor, creditor, remittance information, end-to-end ID, merchant ID, token and authentication result. Decide which system is authoritative for each.

**Architect review question**
Define canonical model plus rail-specific adapters. Preserve original messages, map without losing critical data, validate schemas, version contracts, and test conformance.

**Notebook:** `notebooks/module_06.ipynb`

### Module 07: Security, Fraud, AML and Compliance

**Learning outcome:** Design layered controls for identity, authentication, sanctions, transaction monitoring, fraud and operational risk.

**Business perspective**
Controls protect customers, the institution, the financial system and market access. Excessive friction harms conversion; weak controls increase fraud, sanctions and AML exposure.

**Technical perspective**
Separate authentication (who is acting), authorization (what they may do), fraud decisioning (likelihood of abuse), AML monitoring (suspicious activity) and sanctions screening (prohibited parties/activity). Use explainable decision records and controlled case management.

**Analogy**
Airport security has identity checks, prohibited-item screening, risk selection and incident response. These are different controls, not one generic 'security check'.

**Architecture flow**

```mermaid
flowchart LR
 T[Transaction] --> ID[Identity / authentication]
 ID --> AUTH[Authorization / limits]
 AUTH --> F[Fraud scoring]
 F --> AML[AML monitoring]
 AML --> SAN[Sanctions screening]
 SAN --> D{Decision}
 D -->|Allow| P[Process]
 D -->|Hold / reject| C[Case management]
```

**Case study**
A legitimate customer makes an unusual high-value transfer to a new beneficiary. Fraud controls may step up authentication; AML monitoring may create a separate alert; sanctions screening may block or hold according to law and policy.

**Regulatory and standards lens**
Study PMLA and RBI KYC directions in India, FATF Recommendations, sanctions regimes, PCI DSS, data protection law, and local consumer protection. Applicability depends on entity, activity, geography and product.

**Hands-on exercise**
Design a control matrix for onboarding, payment initiation, beneficiary addition, high-risk transfer, refund, and account closure. Assign preventive, detective and corrective controls.

**Architect review question**
Build policy governance, model validation, audit trails, case management, data minimisation, access controls, human escalation and regulatory reporting into the platform.

**Notebook:** `notebooks/module_07.ipynb`

### Module 08: Cross-Border Payments, FX and Correspondent Banking

**Learning outcome:** Understand correspondent banking, SWIFT messaging, nostro/vostro, FX, liquidity, remittances and payment transparency.

**Business perspective**
Cross-border payments involve more than sending a message: they require legal entities, currency conversion, liquidity, local payout reach, compliance and settlement arrangements.

**Technical perspective**
Model originator, beneficiary, sending/receiving PSPs, correspondents, agents, FX quote, payment instruction, local clearing, settlement account and status tracking. Distinguish message tracking from funds tracking.

**Analogy**
An international journey may use multiple airlines and airports. A ticket itinerary coordinates the journey, while each carrier and airport handles its own leg.

**Architecture flow**

```mermaid
flowchart LR
 O[Originator] --> S[Sending PSP / bank]
 S --> C[Correspondent bank]
 C --> FX[FX / liquidity]
 FX --> R[Receiving bank / local rail]
 R --> B[Beneficiary]
 SW[SWIFT messaging] -. instructions/status .-> S
 SW -. instructions/status .-> C
 SW -. instructions/status .-> R
```

**Case study**
A USD payment to INR may pass through correspondent accounts. Investigate fees, FX spread, intermediary deductions, cut-offs, compliance holds, and local payout confirmation.

**Regulatory and standards lens**
India: FEMA, RBI directions, authorised dealer framework and applicable remittance rules. International: FATF Recommendation 16, local AML/sanctions rules, and CPMI cross-border payment harmonisation work.

**Hands-on exercise**
For a USD 1,000 transfer, calculate recipient INR under two FX quotes and compare explicit fees, intermediary fees and spread. Show the customer the total cost and expected delivery range.

**Architect review question**
Design transparent pricing, quote expiry, FX risk controls, liquidity management, correspondent fallback, end-to-end tracking and multi-jurisdiction compliance.

**Notebook:** `notebooks/module_08.ipynb`

### Module 09: Blockchain, Stablecoins, Tokenized Deposits and CBDCs

**Learning outcome:** Evaluate digital assets as payment and settlement infrastructure, including custody, issuance, redemption and legal claims.

**Business perspective**
Stablecoins may offer programmable transfers and 24/7 blockchain availability, but introduce issuer, reserve, redemption, custody, liquidity, chain, cyber and regulatory risks. Tokenized deposits remain bank liabilities under the relevant legal framework.

**Technical perspective**
Understand wallets and keys, token contracts, consensus/finality, confirmations, gas, chain reorganisation, custody, mint/burn, reserve attestations, redemption and on/off ramps. Blockchain finality is not the same as legal settlement finality in every jurisdiction.

**Analogy**
A token is a digital representation or claim. The blockchain is a shared record of token transfers; it does not automatically guarantee the issuer's ability to redeem or the legal rights of the holder.

**Architecture flow**

```mermaid
flowchart LR
 U[User wallet] --> C[Custodian / signing] --> CH[Blockchain / token contract]
 CH --> W[Recipient wallet]
 I[Issuer] -->|Mint / redeem| CH
 I --> R[Reserve assets / banking partners]
 COM[Compliance controls] -.-> C
```

**Case study**
A merchant accepts a USD stablecoin. Analyse customer onboarding, wallet screening, chain selection, confirmation policy, custody, conversion to fiat, reserve and issuer risk, and refund mechanics.

**Regulatory and standards lens**
Assess local crypto-asset and payment laws, AML/CFT and Travel Rule obligations for relevant VASPs, sanctions, custody, consumer protection, tax and securities/commodities questions. India tax treatment and regulatory status must be separately assessed; do not assume a token is legal tender or a bank deposit.

**Hands-on exercise**
Create a stablecoin risk register covering issuer, reserve, redemption, smart contract, chain, key management, liquidity, sanctions, Travel Rule and banking access.

**Architect review question**
Separate token transfer from fiat conversion and redemption. Define chain allowlists, confirmation thresholds, custody model, key recovery, issuer due diligence and legal settlement analysis.

**Notebook:** `notebooks/module_09.ipynb`

### Module 10: Agentic AI and Autonomous Payments

**Learning outcome:** Design safe payment execution by AI agents using identity, consent, delegated authority, policy enforcement and audit.

**Business perspective**
Agentic commerce can reduce checkout friction and automate procurement or expense workflows. It also creates new risks: prompt injection, tool misuse, over-broad permissions, fraud and unclear liability.

**Technical perspective**
Treat the agent as an untrusted requester. Bind authorization to a principal, purpose, merchant/category, amount, currency, time window, transaction count and revocation state. Verify exact transaction details at execution; never rely on a prompt as the security boundary.

**Analogy**
Giving an assistant a corporate card with a spending limit and approved merchant categories is safer than handing over the CFO's unrestricted credentials.

**Architecture flow**

```mermaid
sequenceDiagram
 participant U as User
 participant A as AI Agent
 participant P as Policy Engine
 participant H as Human Approver
 participant X as Payment Executor
 U->>A: Request purchase
 A->>P: Request scoped authority
 P->>H: Approval if policy requires
 H-->>P: Approve / deny
 P-->>A: Short-lived capability
 A->>X: Exact transaction request
 X->>P: Revalidate policy
 X-->>A: Payment result
 X-->>U: Receipt and audit
```

**Case study**
A travel agent is allowed to book flights and hotels up to ₹50,000, but an injected webpage tells it to pay a new wallet address. Purpose-bound merchant and transaction controls should reject the unrelated transfer.

**Regulatory and standards lens**
Apply existing payment, privacy, consumer, AML, outsourcing and cyber requirements to the underlying regulated activity. AI-specific governance may also apply depending on jurisdiction. Delegation does not remove the institution's legal obligations.

**Hands-on exercise**
Design a delegated authority policy with max amount, per-transaction limit, daily limit, merchant category, payee allowlist, expiry, approval threshold, revocation and audit fields.

**Architect review question**
Use cryptographically verifiable, short-lived, least-privilege authorization. Enforce policies outside the LLM, bind approval to transaction details, and support revocation and dispute evidence.

**Notebook:** `notebooks/module_10.ipynb`

### Module 11: Enterprise Payment Architecture and Operating Model

**Learning outcome:** Translate business requirements into target architecture, integrations, resilience, data governance and operating model.

**Business perspective**
Enterprise architecture balances conversion, cost, risk, speed, reach, operational control, vendor dependency and regulatory obligations. Build-versus-buy is a strategic choice, not just a technology preference.

**Technical perspective**
Define domains: channel, API edge, identity, orchestration, provider adapters, ledger, settlement, reconciliation, disputes, risk, compliance, reporting and operations. Specify SLOs, RTO/RPO, throughput, latency, data residency and audit requirements.

**Analogy**
An airport has passenger services, security, air traffic control, gates, baggage, airlines and emergency operations. Payment architecture also needs specialised components with clear responsibilities.

**Architecture flow**

```mermaid
flowchart TB
 CH[Channels / partners] --> API[API gateway]
 API --> IAM[Identity and consent]
 API --> PO[Payment orchestration]
 PO --> RISK[Risk and compliance]
 PO --> AD[Rail adapters]
 AD --> NET[External rails]
 PO --> LED[Ledger]
 LED --> REC[Reconciliation]
 BUS[Event platform] <--> PO
 BUS <--> LED
 OPS[Operations / observability] -.-> API
```

**Case study**
A regional PSP wants card, UPI and cross-border acceptance. Decide which capabilities are shared, which are rail-specific, where the ledger sits, and how funds are safeguarded.

**Regulatory and standards lens**
Create a regulatory applicability matrix by legal entity, product, geography, role (issuer/acquirer/PA/PSP/VASP), funds flow and data flow. Include third-party and outsourcing oversight.

**Hands-on exercise**
Write an architecture decision record comparing a single orchestration service with domain-separated payment services. Include context, options, decision, consequences and risks.

**Architect review question**
Produce context/container diagrams, sequence flows, trust boundaries, deployment topology, data classification, threat model, NFRs, ADRs, operating model and control ownership.

**Notebook:** `notebooks/module_11.ipynb`

### Module 12: Capstone: Design an End-to-End Payment Platform

**Learning outcome:** Synthesize business, rails, engineering, risk, compliance and operations into an architecture that can be reviewed and defended.

**Business perspective**
Scenario: design a multi-rail payment platform for an Indian marketplace expanding to selected international markets. It must support UPI, cards, bank transfers and a separately governed stablecoin pilot.

**Technical perspective**
Deliver domain model, API contract, transaction state machine, ledger model, rail adapters, reconciliation design, risk controls, observability, disaster recovery and migration plan.

**Analogy**
This is like designing a national logistics company: define what is transported, who owns each leg, who bears risk, how exceptions are handled and how every movement is accounted for.

**Architecture flow**

```mermaid
flowchart TB
 M[Marketplace] --> G[Payment API / gateway]
 G --> O[Orchestrator]
 O --> R[Risk + compliance]
 O --> U[UPI adapter]
 O --> C[Card adapter]
 O --> B[Bank transfer adapter]
 O --> S[Stablecoin adapter - controlled pilot]
 O --> L[Ledger]
 L --> RC[Reconciliation]
 O --> OB[Observability / operations]
```

**Case study**
A payment is accepted by an external rail but the response is lost. Later, the settlement file shows a debit, while the internal ledger has no corresponding posting. Define detection, suspense handling, recovery, customer communication and audit evidence.

**Regulatory and standards lens**
Provide a jurisdiction-by-jurisdiction legal and regulatory assessment. For India, validate current RBI directions, PSS Act, FEMA, PMLA/KYC and NPCI scheme rules with qualified counsel and compliance owners.

**Hands-on exercise**
Submit a solution architecture pack: requirements, C4 context/container views, three sequence diagrams, state model, ledger entries, threat model, compliance matrix, ADRs, NFRs, runbooks and a 10-minute design defence.

**Architect review question**
Defend the design with explicit trade-offs. Demonstrate correctness under timeout, duplicate, reversal, settlement mismatch, provider outage, fraud alert and regulatory change scenarios.

**Notebook:** `notebooks/module_12.ipynb`

## Cross-module architecture principles

### 1. Separate messages from money
A payment message carries an instruction, status or data. It does not automatically represent the transfer of the underlying settlement asset.

### 2. Model uncertainty explicitly
A timeout means the caller does not know the outcome. It does not prove that the provider failed to process the transaction.

### 3. Treat the ledger as a financial control
Use balanced double-entry postings, immutable/auditable history, explicit account types, currency-safe arithmetic and controlled correction entries.

### 4. Reconcile independently
Do not assume API success events are a complete record of settlement. Reconcile internal transactions against scheme, bank, processor and settlement records.

### 5. Enforce policy outside the AI model
An LLM prompt is not an authorization boundary. Payment execution must independently validate identity, delegated scope, amount, payee, purpose, expiry and revocation.

### 6. Make compliance risk-based and jurisdiction-aware
Map obligations by legal entity, product, activity, funds flow, customer type, geography and role in the payment chain.

## Capstone assignment

Design a multi-rail payment platform for an India-based marketplace expanding internationally. Include UPI, cards, bank transfers and a separately governed stablecoin pilot.

### Required architecture pack
- Business context, stakeholders, use cases and success metrics.
- C4 context and container diagrams.
- Three sequence diagrams: successful payment, timeout/unknown outcome, and refund/reversal.
- Payment state machine and API contract.
- Double-entry ledger model and sample journal entries.
- Rail comparison and routing decision matrix.
- Fraud, AML, sanctions and delegated authority control matrix.
- Settlement and reconciliation design.
- Availability, latency, throughput, RTO/RPO and observability requirements.
- Regulatory applicability matrix and legal questions for counsel.
- Architecture Decision Records (ADRs), risks, migration plan and runbooks.

### Capstone evaluation rubric
| Area | Weight |
|---|---:|
| Business fit and economics | 10% |
| Rail selection and funds flow | 10% |
| Ledger and financial correctness | 15% |
| Resilience and exception handling | 15% |
| Security, fraud and compliance | 15% |
| Reconciliation and settlement | 10% |
| Scalability and operability | 10% |
| Architecture communication and trade-offs | 15% |

## Glossary starter

| Term | Plain-English meaning |
|---|---|
| Acquirer | Institution or provider enabling a merchant to accept payments |
| Issuer | Institution that issues a payment instrument or account |
| PSP | Payment service provider |
| Gateway | Service that securely captures and forwards payment data |
| Clearing | Process for exchanging, validating and calculating obligations |
| Settlement | Discharge of financial obligations between participants |
| Reconciliation | Matching records across systems and parties |
| Interchange | Fee commonly paid between acquirer and issuer in card systems |
| Idempotency | Repeating an operation without repeating its financial effect |
| Nostro | Our account held with another bank |
| Vostro | Your account held with us |
| Tokenization | Replacing sensitive data or representing an asset/claim with a token, depending on context |
| Stablecoin | Digital token designed to maintain a stable reference value |
| Delegated authority | Permission granted to another actor to perform defined actions |

## Primary-source reference library

- RBI: https://www.rbi.org.in/
- NPCI: https://www.npci.org.in/
- BIS / CPMI: https://www.bis.org/cpmi/
- FATF: https://www.fatf-gafi.org/
- ISO 20022: https://www.iso20022.org/
- PCI Security Standards Council: https://www.pcisecuritystandards.org/
- EMVCo: https://www.emvco.com/
- SWIFT: https://www.swift.com/
- Federal Reserve Financial Services: https://www.frbservices.org/
- European Central Bank: https://www.ecb.europa.eu/

### India regulatory reading priorities (reference date: 28 November 2026)

- RBI Master Direction on Regulation of Payment Aggregators, updated 11 November 2026: https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12896
- RBI Master Directions on Authorisation to operate a Payment System, 15 June 2026: https://www.rbi.org.in/scripts/BS_ViewMasDirections.aspx?id=13502
- RBI Master Directions index for current payment and settlement directions: https://www.rbi.org.in/ScriptS/BS_ViewMasterDirections.aspx?did=344
- NPCI UPI statistics: https://www.npci.org.in/product/upi/product-statistics
- BIS harmonised ISO 20022 data requirements for cross-border payments, updated February 2026: https://www.bis.org/publications/harmonised-iso-20022-data-requirements-enhancing-cross-border-payments-updated-report

**Regulatory caution:** A list of laws is not a legal applicability assessment. Confirm the current consolidated text, commencement dates, transition provisions, entity scope, exemptions and regulator FAQs before relying on any requirement.