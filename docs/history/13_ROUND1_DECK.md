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
| 1 | Cover | Sindhu, PS38 number and title, team VAST, short abstract |
| 2 | Team | Aaryan, Tejas (leader), Shreya, Vaidehi, with year of study |
| 3 | Problem and solution | Three cards, one user and question, flow, screenshot |
| 4 | Technical approach | Question, plan, validate, fixed query, fill and cite; stack logos |
| 5 | What is different | Comparison from the papers we read. Use the line under "What we can say" only after the test is run |
| 6 | Results | Correct plans per language with failures, category counts, change view, ocean profile |
| 7 | Feasibility, limits, prototype | Risks, limits, next steps, recording link, references |

Design: colours and fonts from the organisers' template (red E82828, cream F5F0E8, brown 463030; Oswald headings, Courier New labels). Layout ideas from the reference deck in `event/`, never its text or figures. Every number traces to a test, table or paper.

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
