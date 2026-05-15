# Database Synchronization POC

## Overview

This project is a basic Proof of Concept (POC) implementation of a polling-based database synchronization pipeline between two PostgreSQL databases using Python and Pandas.

The goal of this POC was to understand and implement the foundational concepts behind:

- Incremental data synchronization
- Replication workflows
- Checkpoint-based recovery
- Producer-consumer architecture
- Idempotent data synchronization
- Basic CDC (Change Data Capture) principles

The current implementation performs:

- Initial full synchronization from producer DB to consumer DB
- Incremental synchronization based on `updated_at` timestamp
- CSV export using Pandas
- Idempotent upserts into consumer DB
- Checkpoint-based crash recovery

---

## High Level Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Docker Network                        │
│                                                              │
│   ┌────────────────────┐       ┌────────────────────────┐   │
│   │    Producer DB     │       │      Consumer DB       │   │
│   │   (PostgreSQL)     │       │     (PostgreSQL)       │   │
│   │    [container]     │       │      [container]       │   │
│   └─────────┬──────────┘       └───────────▲────────────┘   │
│             │                              │                 │
│             │                              │                 │
│   ┌─────────▼──────────────────────────────┴────────────┐   │
│   │              Python Sync Engine (sync.py)           │   │
│   │                                                     │   │
│   │  1. Read last_sync.txt ──► get last checkpoint      │   │
│   │            │                                        │   │
│   │            ▼                                        │   │
│   │  2. Poll Producer DB every 10s                      │   │
│   │     SELECT * FROM users                             │   │
│   │     WHERE updated_at > checkpoint                   │   │
│   │            │                                        │   │
│   │            ▼                                        │   │
│   │  3. New rows found?                                 │   │
│   │     ├── NO  ──► wait 10s, poll again                │   │
│   │     └── YES ──► continue                            │   │
│   │            │                                        │   │
│   │            ▼                                        │   │
│   │  4. Load into Pandas DataFrame                      │   │
│   │            │                                        │   │
│   │            ▼                                        │   │
│   │  5. Export to CSV (csv_data/latest_export.csv)      │   │
│   │            │                                        │   │
│   │            ▼                                        │   │
│   │  6. UPSERT rows into Consumer DB                    │   │
│   │            │                                        │   │
│   │            ▼                                        │   │
│   │  7. Save new timestamp ──► last_sync.txt            │   │
│   │                                                     │   │
│   └─────────────────────────────────────────────────────┘   │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

---

## Current Features Implemented

### 1. Polling Based Replication

The synchronization service continuously polls the producer database at a fixed interval.

**Current implementation:**
- Polling interval = 10 seconds
- Fetches only incremental rows
- Uses timestamp-based synchronization

### 2. Incremental Synchronization

Instead of syncing the full table repeatedly, only newly inserted/updated rows are fetched.

**Current logic:**

```sql
SELECT * FROM users WHERE updated_at > :checkpoint ORDER BY updated_at ASC
```

This reduces:
- Repeated reads
- Unnecessary synchronization
- Database load

### 3. Checkpoint Recovery

The synchronization pipeline maintains the last successful synchronization timestamp.

This enables:
- Incremental continuation
- Crash recovery
- Synchronization resumption

**Current checkpoint mechanism:**
- Local checkpoint file (`last_sync.txt`)

### 4. Crash Recovery

If the synchronization service crashes:
- Checkpoint persists
- Service resumes from last synced timestamp
- Duplicate synchronization avoided through UPSERT logic

### 5. Idempotent Upserts

The consumer database synchronization uses PostgreSQL UPSERT operations.

**Current implementation:**

```sql
INSERT INTO users (...) VALUES (...)
ON CONFLICT (id) DO UPDATE SET ...
```

This ensures:
- Repeated processing remains safe
- Duplicate primary key errors avoided
- Synchronization becomes idempotent

### 6. Producer-Consumer Architecture

The project follows a simplified producer-consumer architecture.

| Role | Description |
|------|-------------|
| **Producer** | PostgreSQL source database — acts as source of truth |
| **Consumer** | PostgreSQL destination database — receives synchronized data |
| **Sync Engine** | Intermediary synchronization layer — extracts, transforms and loads data |

### 7. Pandas Based Data Processing

Pandas is currently used for:
- SQL result ingestion
- In-memory tabular processing
- CSV export generation

This acts as the transformation layer in the current POC.

---

## Project Structure

```
db-sync-poc/
│
├── docker-compose.yml
├── requirements.txt
├── sync.py
├── config.py
│
├── checkpoints/
│   └── last_sync.txt
│
├── csv_data/
│   └── latest_export.csv
│
└── init/
    ├── producer_init.sql
    └── consumer_init.sql
```

---

## Technology Stack

| Component | Technology |
|-----------|------------|
| Programming Language | Python |
| Databases | PostgreSQL |
| Data Processing | Pandas |
| ORM / DB Layer | SQLAlchemy |
| Containerization | Docker |
| Orchestration | Docker Compose |

---

## Setup Instructions

### 1. Clone Repository

```bash
git clone <repo-url>
cd db-sync-poc
```

### 2. Create Python Virtual Environment

```bash
python3 -m venv venv
```

**Activate:**

Linux / Mac:
```bash
source venv/bin/activate
```

Windows:
```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Start Databases

```bash
docker compose up -d
```

### 5. Run Synchronization Service

```bash
python sync.py
```

---

## Database Initialization

### Producer DB

Initialized with:
- `users` table
- Seed data

### Consumer DB

Initialized with:
- `users` table only
- Consumer data population occurs entirely through synchronization pipeline

---

## Current Synchronization Flow

### Initial Sync

```
Producer DB
    ↓
Fetch all rows
    ↓
Convert to Pandas DataFrame
    ↓
Export CSV
    ↓
UPSERT into Consumer DB
    ↓
Save checkpoint
```

### Incremental Sync

```
Read checkpoint
    ↓
Fetch rows after checkpoint
    ↓
Export incremental CSV
    ↓
UPSERT into Consumer DB
    ↓
Update checkpoint
```

---

## Concepts Demonstrated

This POC demonstrates the following engineering concepts:

- Polling-based replication
- Incremental synchronization
- Checkpoint recovery
- Crash recovery
- Idempotent synchronization
- Producer-consumer architecture
- ETL workflow fundamentals
- Basic CDC concepts
- Transactional upserts
- Stateful synchronization systems

---

## Current Limitations

The current implementation is intentionally simplified for learning and POC purposes.

### 1. Local Checkpoint File

**Current issue:**
- Checkpoint stored locally
- Becomes single point of failure
- Loss of file causes sync state loss

**Proposed Improvement:** Replace local checkpoint file with a metadata database (`replication_offsets` table) for durable replication state management.

---

### 2. Schema Drift Handling Missing

**Current limitation:**
- Assumes static schema
- Assumes identical producer/consumer schemas

**Real Production Concerns:** Need handling for new columns, removed columns, datatype changes, schema evolution, and relational schema dependencies.

**Possible Production Approaches:**
- Schema Registry
- Versioned Event Contracts
- Flyway / Liquibase migrations
- Dynamic Schema Mapping using `information_schema.columns`

---

### 3. Insert-Only Synchronization

**Current implementation primarily handles:**
- Inserts
- Basic updates

**Missing:**
- Deletes
- Transactional consistency
- Schema migration propagation

**Production Level Solution:** Move from polling to WAL-based CDC.

**Proposed Production Architecture:**

```
Postgres
    ↓
WAL Stream
    ↓
Debezium
    ↓
Kafka
    ↓
Consumers
```

This enables real-time CDC, delete detection, transaction ordering, lower DB load, and scalable streaming replication.

---

### 4. Row-by-Row Upserts

**Current limitation:**

```python
for _, row in df.iterrows():
```

**Issues:**
- High network roundtrips
- Poor scalability
- Inefficient batch handling

**Proposed Improvement:** Use batch inserts, PostgreSQL COPY, bulk loading, or staging tables.

---

### 5. Timestamp Precision Issue

**Current synchronization depends on:**

```sql
updated_at > checkpoint
```

**Potential issue:** Multiple rows sharing the same timestamp can cause missed synchronization edge cases.

**Proposed Production Solution:** Use WAL LSN (Log Sequence Number), composite ordering, or monotonic sequence IDs.

---

## Future Improvements Planned

### Short Term
- Metadata-based checkpointing
- Batch inserts
- Schema introspection
- Dynamic column synchronization
- Structured logging
- Retry handling

### Long Term
- WAL-based CDC
- Debezium integration
- Kafka streaming
- Schema registry
- Distributed consumers
- Observability stack
- Scalable replayable CDC architecture

---

## Learning Outcomes From This POC

This project helped in understanding:

- How replication systems fundamentally work
- Challenges in incremental synchronization
- Checkpoint and offset management
- Crash recovery strategies
- Idempotent database operations
- CDC architecture evolution
- Scaling limitations of polling systems
- Transition path from polling to WAL CDC

---

## Conclusion

This POC serves as a foundational implementation for understanding replication systems, ETL pipelines, synchronization architectures, and CDC workflows.

While intentionally simplified, it establishes the conceptual base for evolving toward production-grade streaming CDC systems using technologies like:

- **Debezium**
- **Apache Kafka**
- **Flyway**
- **Liquibase**