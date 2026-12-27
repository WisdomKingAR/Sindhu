# 13 — Round 1 Deck (due 2 January)

## Template rules
- At most 7 slides including the 2 intro slides (cover, team). That leaves 5.
- Our reading: the template's "Topics to be Covered" slide is a guide, so delete it too. Ask the organisers if unsure.
- Cover all topics: introduction, problem understanding, solution, tech stack and flow diagram, limitations, USP, prototype or wireframe link.
- Points, not paragraphs.
- Delete the rules slide. **Upload as PDF**: the template says other formats are not supported (the website mentions PPT/PDF, so follow the stricter one).
- Skip the optional startup slides unless we really want to pitch it as a startup.

## Slides
| # | Title | Content |
|---|---|---|
| 1 | Cover | Sindhu, PS38, team VAST |
| 2 | Team | Aaryan, Tejas (leader), Shreya, Vaidehi |
| 3 | The problem | Data is public but hard to ask. One named user and one example question. INGRES and ARGO in one line each |
| 4 | Solution | One chat for both, western coast, source on every answer, one screenshot |
| 5 | How it works | Flow from 03 (question -> plan -> fixed query -> chart); stack; "the model never types a number" |
| 6 | What is different, and limits | Per-language test counts including failures and refusals; category change view; Konkani. Limits from below. Use the line under "What we can say" only after the test is run |
| 7 | Prototype | Screenshot, link or recording, next steps to 21 January |

## What we can say (only with our own results beside it)
"In the three IEEE Argo chat papers we read, we found no clearly defined count of correct answers on a stated set of questions. We report one per language, with failures and refusals."

## Limits to state ourselves
- Annual groundwater data, not live, no village water levels, no forecasts.
- Argo floats are offshore; we show no link between ocean and groundwater.
- Gujarati, Kannada, Konkani and Malayalam are beta: no speaker has checked them.
- Category changes can come from method or boundary revisions.

## Claims we may not make
- "First" or "only": public chatbots for INGRES and for ARGO already exist.
- Multilingual, maps or charts as the unique point: others have them.
- Research findings about groundwater or the sea.
- That Argo chat, schema grounding, validated SQL, arithmetic in code or a Marathi assistant is new: published papers already describe them (RELATED_WORK.md).
- FloatChat's 96.2% accuracy as a benchmark: we found no test-query count or definition for it.
- Any number we did not measure.

## Questions to rehearse
- There are many INGRES chatbots already. Why yours?
- AquaRAG already validates SQL over Argo data. What is different? (The model writes no SQL and no numbers, and we check whether the answer is right, not only whether the query runs. Say the second part only after the test.)
- Why are ocean and groundwater in one tool?
- What stops the model inventing a figure?
- Where did the data come from, and how did you check it?
- Who checked Konkani? (Nobody yet. English is shown beside it, and numbers come from code.)
- How much of this did AI write? (Answer truthfully, and be able to explain any file.)
