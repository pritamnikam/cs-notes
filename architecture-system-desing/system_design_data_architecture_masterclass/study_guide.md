# **System Design & Data Pipeline Architecture – Masterclass**

Beginner to Architect
Hands-on learning
Docker + Python + Jupyter

The best way to understand system design is not to start by learning technology names such as Kafka, Spark, Airflow, Flink, Lambda or Kappa.

Instead, start with one simple question:

**How does information travel from one system to another, how is it processed, where is it stored, and how do we make sure it is reliable, scalable and available?**

We will build your understanding from zero knowledge to the level where you can design enterprise-grade data platforms and explain the architectural trade-offs.

## **1. The learning journey**

[Exploring Data Architecture and its benefits | by A Passionate Programmer - A Technology Enthusiast | Javarevisited | Medium](https://images.openai.com/static-rsc-4/p6gi4IpAkEcxPqla40IlKoi-anKeeTROUoS_F2HV047AcCR_3Y_xbyL-stmgt08oVvbnfC7Vtti7LVZl_u8QXVf1PFAplHWsxVsC51qeUtnQ7V6S5rYe_qjG00eaKLT1Qq3IhT59O0Aj2UPHJhfRFx6a52g3u1f6O8s5GooI65o?purpose=inline)

[Free Software Architecture Diagram Generator | Create System Diagrams Online - ConceptViz](https://images.openai.com/static-rsc-4/TFOrK0144zTdSWkUi7RT-BSZCZosz7xs-Af7j4pt5Bz8SHTKPj1Di4VM8EXjVRmEsccF7GpsM8jYuvpXpZuxrRtHZttzwZZ0Q9ZBesxWwCPLvvAJNcpR51Va3RzRbbZvgyYiXiSFnP3W3ZRKA90H5vFlSEJ8EfYqujEpZgG3tgM?purpose=inline)

[Modern Data Platform Accelerator | Dhristhi](https://images.openai.com/static-rsc-4/YhTB1mUfTwn04m4sXse7NCfxYI38lOfMhGGIA8E9BdRXfoF3fSklE4z9ayqj_8cx5bhMv41C8Z_CSrtU8jv-Trx6eMDS0ZRncYvoEM95PYomLKrYk3MaiGk3tT59wH1rBlDAgor4hkgeUyn2zJI8arcV7sLYHudvZsBJq5WFvGk?purpose=inline)

13

We will use a practical, progressive approach:

1. **Foundation – Understand systems**

   Applications, APIs, databases, distributed systems, networking, scalability and reliability.
2. **Data architecture fundamentals**

   OLTP, OLAP, data warehouses, data lakes, lakehouses, ETL, ELT and data modelling.
3. **Data movement and processing**

   Batch processing, streaming, event-driven systems, message queues and event logs.
4. **Architecture patterns**

   Orchestration, choreography, Lambda, Kappa, streaming-first and hybrid architectures.
5. **Technology landscape**

   Kafka, Flink, Spark, Airflow, Debezium, PostgreSQL, Iceberg, MinIO and more.
6. **System design patterns**

   CQRS, event sourcing, outbox, CDC, retries, idempotency, schema evolution and fault tolerance.
7. **Enterprise architecture**

   Security, governance, observability, data quality, cost optimisation and architecture decisions.
8. **Hands-on architect lab**

   Build, run, break, troubleshoot and scale a complete local data platform using Docker and Python.

## **2. The mental model: one business transaction**

Imagine you transfer ₹10,000 from your bank account to another account.

What happens behind the scenes?

1. The banking application receives your request.
2. The payment service validates the transaction.
3. The database records the transaction.
4. An event is published.
5. Other systems receive the event.
6. The fraud detection system evaluates it.
7. The analytics platform updates dashboards.
8. The notification service sends an SMS or push notification.

This is system design and data architecture working together.

[Supercharging Fraud Detection: Implementing Real-Time Architecture for Modern Banking | by Swapnil Konde | Medium](https://images.openai.com/static-rsc-4/ONAn4hBloJRk36lUp1oyYGQQPrYrngNs8ypXJdZD7uQfw4H6er7xrumYzqk1oeDuYnWeljnET4njgQE91ILvLIMJLw1BOMKrEPOcnUGJXcNfAiqoSoGqC0VIpJjAEyxldyIwhv7VxL_AgPa94tBZQk-BmJlr1KBK5ztcGfTNDX4?purpose=inline)

[medium.com](https://medium.com/%40swapnil_konde/supercharging-fraud-detection-implementing-real-time-architecture-for-modern-banking-507bfdc0169a?utm_source=chatgpt.com)

We will use this banking transaction example repeatedly to explain the different architectural concepts.

## **3. Your interactive masterclass website**

**System Design & Data Architecture Academy**

Created

The website includes:

- 12 learning modules.
- Interactive architecture diagrams.
- Simple English explanations and analogies.
- Lambda vs Kappa comparison.
- Orchestration vs choreography.
- Banking payment architecture case study.
- Architecture design checklist.
- Interactive knowledge assessment.
- Technology reference and glossary.

Open the interactive masterclass website

## **4. Download the complete hands-on engineering project**

**System Design Masterclass – Complete Project**

Website + Docker + Python + Jupyter notebooks

Ready to use

Download complete project ZIP

**Included project structure**

```
system-design-masterclass/
│
├── index.html
├── README.md
├── ARCHITECT_CHECKLIST.md
├── Dockerfile
├── docker-compose.yml
│
├── notebooks/
│   ├── 01_pipeline_fundamentals.ipynb
│   ├── 02_batch_etl_quality.ipynb
│   ├── 03_event_stream_redpanda.ipynb
│   ├── 04_idempotency_retries_dlq.ipynb
│   └── 05_capacity_partitioning.ipynb
│
└── services/
    └── pipeline/
        ├── producer.py
        └── consumer.py
```

## **5. Run the architecture locally using Docker**

The project includes a local data engineering environment.

**Local infrastructure**

[Kafka vs Redpanda: What Actually Matters in Real Projects | by Stanislav Bender | Medium](https://images.openai.com/static-rsc-4/_PAmdFAheUINt_ga4jqNInzeWggZXsJfgfFDu7Vnwj4_e1vrO6c5YTGLaRQyfPe9DC0y2lTZjd6Gveb6DnIdNnyz5DlANgXBwdJQ4eBsB4QmHKgqYipVCgZ-DClmczClxUMrv8Zaf2BsUjXyajBQrtCkBwHqi-QsLhz_f2hEFhQ?purpose=inline)

**Redpanda**

Kafka-compatible event streaming

Port 9092

[Homepage | DAO Systems Latino América](https://images.openai.com/static-rsc-4/S5rfUWpdahNrwuWj5WLrEglYfYQvGIihldTZtMXN3rhPAz_mzayK7AxRC9-_byOkD6dL65Y3EHx7iVS75PihiX34gaj0l8Dg2MOftoc5qTVT_Yie_nrO0ZAKPUEmmZ0hNjxtiqFUvnpqbHXBoJrQDmWvrpzzPSZUtb2UU8KpMPw?purpose=inline)

**PostgreSQL**

Relational database and transactions

5432

[MinIO là gì? Hướng dẫn cài đặt minio trên Windows - STACKJAVA](https://images.openai.com/static-rsc-4/wgZZRIyhvWpzq_oPkmP7y5LrPdZIf4zZO5n2ON-CAzJUevUsKK7K5Db4M_wA07zCl9giDE2cKEVMh8Af4HPMizqjreG5RkJxDC_bLncOXrsRynnAH2KEzt5nxi2310s-i1cB_hXLrIc5H5PmB43N7YnXZKMxWTxIJYUuwMh2GdI?purpose=inline)

**MinIO**

S3-compatible object storage / data lake foundation

9000

[Jupyter PNG Logo — Download Free Transparent Logo](https://images.openai.com/static-rsc-4/EhcZB4ZOJ5P1Jy8ABr9Ft2CP6wyQF_h54vDoM4r1ErKhwu2kocgCCjaha0TjPH0f0g3LEmTBPOWP0-ry8w4CILRzhYmkxa0K_3wRmM2GTILbRmF7FKc9YPfhQCcRKxvTc7aSGvl5kdN8fj2GxXTZpQWRhUmesNW3t7qbsSlYsng?purpose=inline)

**JupyterLab**

Python experiments and practical exercises

8888

[Redpanda Data - Crunchbase Company Profile & Funding](https://images.openai.com/static-rsc-4/4URT-sW6sYt6jZWl3v8F0ikcAfLXsTvLUwAx-eQoxrlIJ7W2eWsRzLDJ6eZlgdkVa4JbDidTSYnmYWwEz6wBy6ixgnKzHFrLlHGV_04rydBdE9FBV0PMcTbja7BWWRvnpC8gMNYjZGZk8QbrJUyWJt-7d7BxUdb1LbFMLAWUzVs?purpose=inline)

**Redpanda Console**

Visualise topics, events and consumers

8080

**Start everything:**

```
docker compose up -d --build
```

Then open:

| Service          | Local URL                                                             |
| ---------------- | --------------------------------------------------------------------- |
| JupyterLab       | [http://localhost:8888](http://localhost:8888?utm_source=chatgpt.com) |
| Redpanda Console | [http://localhost:8080](http://localhost:8080?utm_source=chatgpt.com) |
| MinIO Console    | [http://localhost:9001](http://localhost:9001?utm_source=chatgpt.com) |

Jupyter password/token: `local-learning`.

The Docker environment is intended for local learning, not production deployment.

## **6. Important architecture concepts to master**

These are the concepts I particularly recommend understanding deeply before attempting enterprise architecture.

[Java Thread Pools: Scalable Concurrency with Thread Reuse | Joshua Maia Rodrigues posted on the topic | LinkedIn](https://images.openai.com/static-rsc-4/jGcEnCEArkx6UvOcCPmtTFfkED4kFzeZe9LPbUaSUF0MCs5hF39pwv2hoQfwobhmh8eyvheGeBNhBJ79dZPW-qhF8Z6bp_fP9iyOSUt31VBa8-jv2PjrI3BsmmmF0dHqARh-7xRPmUF_ebDdB0iBskvOqQIJFrZjJyhaLUKPBO8?purpose=inline)

[Serving Layer Definition at Alana Toomey blog](https://images.openai.com/static-rsc-4/UuRmMQH3CznC9lOHSoNapGXQVt6XR2GQz32e2Hy056xj701-kGsocihMdj4mKtBJxfCTdtsltvz1GTfoLTZ9s5oz3G8THqXGh-TwSm_B1KQSlci8rZsTym-TebaKPV0GE46yZ6LsNIYsWGsU1RtpQyuCgcUx3qlF_MICstvpff8?purpose=inline)

[Exploring Kappa Architecture with Pathway](https://images.openai.com/static-rsc-4/JINxhipABYxCKmnDUPUOUm9rIJ8Jwyk5d0hqiApnfNG1YJDWyqPs69boMof-A2odvLzXHgpPxWg1niIjhHIYheodpcOZZwCk7rEObtEqbnVuinFdrUUVvmbU7ZZHO1pbwpWuTiQNA0-YB3yy_hUaKchqKEDhuuQq1E968OBZbuE?purpose=inline)

8

| Concept           | Question it answers                                       |
| ----------------- | --------------------------------------------------------- |
| ETL / ELT         | How do we move and transform data?                        |
| Batch / Streaming | When do we process data?                                  |
| Kafka             | How do systems exchange events?                           |
| CDC               | How do we capture database changes?                       |
| Orchestration     | Who controls workflow execution?                          |
| Choreography      | How do services coordinate through events?                |
| Lambda            | How do batch and real-time processing coexist?            |
| Kappa             | Can streaming and replay handle both?                     |
| CQRS              | Can reads and writes use different models?                |
| Event sourcing    | Can business state be reconstructed from events?          |
| Outbox            | How do we reliably publish database changes?              |
| Data lakehouse    | How do we combine data lake storage and table management? |

One important clarification: Gamma is not a universally established third alternative alongside Lambda and Kappa. We will examine the particular definitions used in different architecture discussions rather than assume one standard definition.

## **7. Recommended learning sequence**

My recommendation is to complete the following stages in order.

## **Your architect learning roadmap**

1. **Weeks 1–2: Foundations**

   Understand APIs, databases, distributed systems, SQL, data models and system design.
2. **Weeks 3–4: Data pipelines**

   Build batch ETL, understand CDC, queues, Kafka and streaming.
3. **Weeks 5–6: Architecture patterns**

   Implement Lambda, Kappa, orchestration, choreography, CQRS and event sourcing.
4. **Weeks 7–8: Engineering patterns**

   Implement retries, idempotency, outbox, DLQ, schema evolution and fault tolerance.
5. **Weeks 9–10: Enterprise architecture**

   Governance, security, observability, scalability, performance and disaster recovery.
6. **Weeks 11–12: Capstone**

   Design and build an end-to-end banking data platform.

## **8. The capstone project I recommend**

Build a miniature enterprise banking data platform.

[The Tech Stack Powering Wise - ByteByteGo Newsletter](https://images.openai.com/static-rsc-4/tGeUCjlRCrjbbECmWaazh-PfpjqXZKHelvxqFR2T5SWIyrXeWvzIARlCBKsUU6E0tRuUq3cd7seckmHL3mScWqxurLPuApTC3hNditV6q6ovoyr2i3zkJ_0_YURbOKNCLAlsgFVrWEO0dOfIKJ-UpZXPXDPGd-J9JxMZq8eH8Ek?purpose=inline)

[blog.bytebytego.com](https://blog.bytebytego.com/p/the-tech-stack-powering-wise?utm_source=chatgpt.com)

The finished architecture should support:

1. Payment transaction ingestion.
2. Database change capture.
3. Real-time event publishing.
4. Fraud detection stream.
5. Customer notification events.
6. Batch reconciliation.
7. Data lake storage.
8. Analytical warehouse.
9. Monitoring and operational dashboards.
10. Replay and recovery after failures.

This will help you understand not just individual technologies, but how architects combine them into a coherent enterprise platform.

**My advice:** Don't memorise Kafka, Spark, Flink or Airflow independently. Understand the problem each solves, build a small working example, deliberately introduce failures, and then understand the architectural trade-offs. That is how you develop genuine system-design skills.