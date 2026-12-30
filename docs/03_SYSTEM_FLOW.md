# 03 — System Flow

> Written before the build. Where this differs from the app, [README](../README.md) and [00_DECISIONS_AND_CHANGES](00_DECISIONS_AND_CHANGES.md) are right.

## 1. Overview
```mermaid
flowchart LR
  U[User] --> FE[React UI]
  FE -->|POST /api/chat| API[FastAPI]
  API --> P[Planner LLM]
  API --> E[Executor]
  E --> DB[(SQLite, later Supabase)]
  I1[ingest_assessments.py] --> DB
  I2[ingest_argo.py] --> DB
```

## 2. One question
```mermaid
flowchart TD
  A[Message] --> B{Rate limit and length OK?}
  B -->|No| X[Error]
  B -->|Yes| D[Planner: question + previous plan, detects language]
  D --> E{Valid plan?}
  E -->|No| F[Clarify]
  E -->|refuse| G[Refuse + 3 suggestions]
  E -->|query| H{Places and years exist?}
  H -->|Ambiguous or unknown| F
  H -->|Yes| I[SQL template]
  I --> J{Rows?}
  J -->|None| K[No data + coverage]
  J -->|Yes| L[Chart builder]
  L --> M[Narrator LLM]
  M --> N{Only known placeholders, no digits?}
  N -->|No| O[Template sentence]
  N -->|Yes| P2[Code fills the values]
  P2 --> Q[Add sources and query]
  O --> Q
  Q --> R[Response]
```

## 3. Sequence
```mermaid
sequenceDiagram
  participant U as User
  participant F as Frontend
  participant A as API
  participant L as Gemini
  participant D as Database
  U->>F: Ask
  F->>A: POST /api/chat
  A->>L: Plan (no data sent)
  L-->>A: JSON plan
  A->>A: Validate and match places
  A->>D: Parameterised query
  D-->>A: Rows
  A->>L: Word this sentence (placeholder names and labels)
  L-->>A: Text with placeholders
  A->>A: Guard, then fill values
  A-->>F: Text, chart, sources, query
  F-->>U: Render
```

## 4. Data ingestion (before the demo)
```mermaid
flowchart LR
  A[INGRES Excel/PDF] --> B[Parse and clean] --> C[Check totals] --> D[(DB)]
  E[argopy] --> F[Apply mode and QC rules] --> G[Parquet] --> D
```
If a total check fails, stop. Do not load partial data silently.

## 5. Failure handling
| Failure | Behaviour |
|---|---|
| LLM down or rate limited | Cached answer, else 503 with a clear message |
| Narrator fails | Template sentence; chart still shown |
| Unknown place | Offer closest three |
| Same name in two states | Ask which state |
| Forecast or cause question | Refuse, suggest answerable questions |
| No rows | Say so and show what is available |
