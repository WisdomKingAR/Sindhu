# 01 — Product Requirements (PRD)

> Written before the build. Where this differs from the app, [README](../README.md) and [00_DECISIONS_AND_CHANGES](00_DECISIONS_AND_CHANGES.md) are right.

## 1. Problem
India's groundwater assessments (INGRES) and ocean profiles (ARGO) are public but need expert navigation: portals, block names, float IDs, file formats. People cannot simply ask a question in their own language and get a checked, cited answer.

**Scope:** the western states Maharashtra, Goa, Karnataka, Gujarat and Kerala, and Argo profiles from the Arabian Sea. Maharashtra is built first.

**Languages:** designed for English, Hindi, Marathi, Gujarati, Kannada, Konkani and Malayalam. Measured results are claimed only for English, Hindi and Marathi.

## 2. Users
| User | Example question |
|---|---|
| Farmer / citizen | "नाशिकमध्ये भूजल किती सुरक्षित आहे?" |
| District planner | "Which talukas in Nashik are over-exploited?" |
| Student / researcher | "Salinity with depth in the Arabian Sea, last 3 months" |
| Journalist | "Which talukas changed category between the last two assessments?" |

These are target users, not confirmed customers.

## 3. Goals and success measures
| Goal | Target | How to measure |
|---|---|---|
| Understand questions | At least 9 in 10 held-out questions give the correct plan, per language | 12_EVALUATION.md |
| No invented numbers | 0 unsupported figures shown | Guard tests with injected errors |
| Every answer is cited | 100% of data answers have source, period, link | API contract test |
| Fast enough to demo | Median under 6 s, cached under 1 s | Server timing log |

Report the measured score in the pitch, not the target.

## 4. Non-goals
- Forecasting or causal claims (the data cannot support them).
- Login and accounts (not needed to meet the problem statement).
- WhatsApp bot, all 22 languages, model fine-tuning (no time).
- States outside the western scope, and research claims about the data (no domain expert on the team).
- Live data feeds (groundwater is annual; ARGO is a dated snapshot).
- Village-level water depth (INGRES does not hold it).

## 5. User stories
1. As a citizen, I ask in my state's language and get the answer in the same language.
2. As a planner, I compare and rank areas and see a chart with 70/90/100% thresholds.
3. As a researcher, I see a depth profile and the float positions behind it.
4. As any user, I open the source and the query behind an answer.
5. As any user, I ask a follow-up such as "And for Pune?".
6. As any user, when a place is ambiguous I am asked which one.
7. As any user, when the data cannot answer, I am told so and offered questions that work.

## 6. Requirements
### P0 — must have
| ID | Requirement | Accepted when |
|---|---|---|
| F1 | Chat interface | Question sent, answer shown, loading and error states work |
| F2 | English, Hindi, Marathi text | Reply language matches the question, or the chosen toggle. Hindi and Marathi share a script, so the toggle wins |
| F3 | Groundwater value, compare, trend, rank | Correct chart and totals for state, district, taluka where loaded |
| F9 | Category change between two years | Lists units whose category changed, counts unmatched units, warns when the unit type differs |
| F4 | ARGO profile, time series, float map | Depth axis inverted; profile and float counts shown |
| F5 | Sourced charts | Dataset, year or date range, retrieval date, link |
| F6 | Query planner | LLM output validated against a schema before use |
| F7 | Place matching | Nashik, Nasik, नाशिक resolve to one place |
| F8 | Preloaded data | No portal or ERDDAP calls during a user request |

### P1 — should have
Follow-up context, clarifying questions, refusal, number check, "show the query", data catalogue, Gujarati, Kannada, Konkani and Malayalam (beta: no speaker on the team, so the worst-case plan in 00 applies).

### P2 — later
Voice, CSV export, category map (needs unit coordinates, which we do not have), coastal state beside its sea, Supabase, more years.

## 7. Open questions (ask the organisers)
The rules already published: at most 7 slides, software only, open or simulated data allowed, unauthorised third-party code disqualifies.
1. Are AI coding tools allowed? Does their output count as third-party code?
2. May we use hosted LLM APIs and internet at the finale?
3. May the prototype built for Round 1 be reused at the finale?

## 8. Demo script (3 minutes)
1. "Which talukas in Jalgaon district are over-exploited?"
2. "आणि अमरावती?" (only if follow-ups are built)
3. Open "Show the query".
4. "Which talukas in Maharashtra changed category between the last two assessments?"
5. "Salinity with depth in the Arabian Sea over the last 3 months"
6. "Will Pune run out of water in 2030?" (refusal)

Step 2 needs follow-ups. Step 4 needs two comparable years. Drop a step that is not working. Before the demo, check that each question really has rows.
