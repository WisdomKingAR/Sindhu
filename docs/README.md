# PS38 — Sindhu documentation

> Conversational AI Assistant for Unified Groundwater & Ocean Data Discovery.
> Answer plain-language, multilingual questions on groundwater assessments and Arabian Sea Argo data with sourced charts. The groundwater figures come from published report PDFs; there is no INGRES integration.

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
| 09_SECURITY_STANDARD_PROMPT.md | Security rules and review prompt |
| 10_BACKEND_GUIDELINES.md | Backend coding rules |
| 11_FRONTEND_GUIDELINES.md | Frontend coding rules |
| 12_EVALUATION.md | The test sets, including the 300 question exam, and how we report them |
| 14_VOICE.md | Voice input: set up, safety, what was measured |
| 15_TRANSLATION_AND_SPEECH.md | Beta language answers and read aloud: set up, safety, what was measured |
| 16_LOCAL_PLANNER.md | Our trained planner: how it was built and how it scored |
| DATA_LINKS.md | Where to download the data |
| REFERENCES.md | Papers and sources |
| RELATED_WORK.md | What others have built, and what we may claim |
| RESEARCH_NOTES.md | Early research notes |
| history/ | The first handoff, the build prompts and the first deck plan |

**What is current.** 00, 12, 14, 15 and 16 describe the app as it was built. 01 to 08 and 11 were written before the build; where they differ, the main [README](../README.md) and 00 are right. 02 also holds the planner rules the code follows.
