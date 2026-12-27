# PS38 — Sindhu documentation

> Conversational AI Assistant for Unified Groundwater & Ocean Data Discovery.
> Answer plain-language, multilingual questions on INGRES and ARGO data with sourced charts.

The project name is "Sindhu". A quick web search (27 Dec 2026) showed no obvious same-product clash. That does not prove the name is free.

| File | What it is |
|---|---|
| 00_DECISIONS_AND_CHANGES.md | Read first: what we decided, the risks, what changed from the first draft |
| 01_PRD.md | What we build and why |
| 02_TRD.md | Technical requirements, stack, data model, API |
| 03_SYSTEM_FLOW.md | Diagrams of every flow |
| 04_BACKEND_ARCHITECTURE.md | FastAPI modules, SQLite, Supabase migration |
| 05_FRONTEND_ARCHITECTURE.md | React structure, state, UI states |
| 06_BACKEND_IMPLEMENTATION_PLAN.md | Step-by-step backend build |
| 07_FRONTEND_BUILD_PROMPT.md | Paste into your AI coding tool |
| 08_BACKEND_BUILD_PROMPT.md | Paste into your AI coding tool |
| 09_SECURITY_STANDARD_PROMPT.md | Security rules and review prompt |
| 10_BACKEND_GUIDELINES.md | Backend coding rules |
| 11_FRONTEND_GUIDELINES.md | Frontend coding rules |
| 12_EVALUATION.md | The test set (45 core rows, 12 extra) and how we report it |
| 13_ROUND1_DECK.md | Slide-by-slide plan for 2 January |
| 14_VOICE.md | Voice input: set up, safety, what was measured |
| 15_TRANSLATION_AND_SPEECH.md | Beta language answers and read aloud: set up, safety, what was measured |
| DATA_LINKS.md | Where to download the data |

**Use order:** read 00-03, check the data (06, day 1-2), run prompt 08, then prompt 07, then prompt 09. Write the test questions (12) before the planner prompt.

**Assumptions**
- Stack: React + Vite + FastAPI (from the earlier PS38 research), not the Next.js/Express HackApp template.
- "Local production" means a production build running on your own laptop.
- SQLite replaces the DuckDB in the earlier notes. Supabase (Postgres) comes later.
- No login in version 1.
