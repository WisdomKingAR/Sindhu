# Sindhu: what the downloaded papers show

27 Dec 2026. "Read" means the PDF you downloaded. The three ocean papers were read in full; the Turkish, ambiguity and injection papers only in their key parts. Farmer and intent papers are from export abstracts only.

## Ocean papers: what each one measured
| Paper | What it does | What was tested | Weak point |
|---|---|---|---|
| AquaRAG, ICCISD 2026, 10.1109/ICCISD69924.2026.11731876 | LLM writes SQL over Argo tables, SQL is validated, read-only execution, then an LLM formats the reply | 60 queries: 88.3% ran successfully, against 50.0% for a model given only the schema. About 9.6 s per query | Measures whether SQL runs, not whether the answer is right |
| SeaSense, ICDSAAI 2026, 10.1109/ICDSAAI69492.2026.11505150 | LLM makes a structured query, FAISS retrieval, code does the arithmetic, LLM writes the text | DeepEval scores: faithfulness 0.667 with 65% pass, hallucination 0.200. Query count not stated | Text also says faithfulness 0.96, which disagrees with its own table |
| FloatChat, ICSSS 2025, 10.1109/ICSSS66939.2025.11346110 | LLM plus semantic search, and a separate transformer for analysis | Claims 96.2% accuracy on a set of over 10,000 Indian Ocean profiles; a user study of 18 people | Number of test queries and definition of accuracy not found. Do not quote its figures |

## Other papers
- **To RAG or Not to RAG** (IEEE Access 2026, 10.1109/ACCESS.2026.3670064). A separate classifier for unanswerable questions routed 98.4% of them correctly; without it, 49.3%. English only, with AI-generated unanswerable questions checked by people. Lesson: refusal needs its own test.
- **SQL or MongoDB, Turkish** (UBMK 2026, 10.1109/UBMK71847.2026.11745297). Same questions in two languages against the same gold results. A lenient scoring rule hid the Turkish drop. Lesson: parallel questions, strict scoring.
- **Prompt-to-SQL injections** (ICSE 2025, 10.1109/ICSE55347.2025.00007). Prompt instructions alone did not stop attacks; defences include limited database permissions, query rewriting and a second checking model. Our LLM writes no SQL and the plan already asks for a read-only role. Keep the role; it is the part that does not depend on the model.

## Hindi, Marathi and code-mixed (abstracts only)
- VoiceSetu, 10.1109/AIC70896.2026.11717064: Hindi, Marathi, English intent classifier for Maharashtra schemes, 87.65% on 18 intents.
- Saajhedar, 10.1109/ICCSC67078.2026.11468599: Hindi, Marathi, English farm-scheme assistant, intent accuracy 86.2%.
- Code-mixed intent and slots, 10.1109/RAIT65068.2025.11088903: 84.24% intent accuracy on a Hindi-English set.
- So a Marathi assistant is not new either. The farmer search export showed no groundwater assistant.

## What we can and cannot say
Cannot: that the Argo chat, schema grounding, validated SQL, arithmetic in code, or a Marathi interface is new.

Can, if our test is run and reported honestly: "In the three IEEE Argo chat papers we read, we found no clearly defined count of correct answers on a stated set of questions. We report one per language, with failures and refusals."

## Changes made to the docs (27 Dec)
1. 12_EVALUATION: the same 15 core questions in English, Hindi and Marathi, 5 of them refuse or clarify; 12 more Romanised and code-mixed rows reported separately; strict scoring; value check against the official report kept.
2. history/13_ROUND1_DECK: the sentence above, the claims we may not make, and the AquaRAG question to rehearse.
3. 00, 06, README and RESEARCH_NOTES updated to match.
