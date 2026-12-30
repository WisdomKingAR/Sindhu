# Gold questions

| File | Rows | Used for |
|---|---|---|
| `gold_questions.jsonl` | 102 | 30 each in English, Hindi and Marathi, and 12 Romanised or code-mixed. |
| `dev_questions.jsonl` | 43 | Tuning the prompt |
| `fresh_questions.jsonl` | 45 | Comparing the training rounds of our planner |
| `exam_questions.jsonl` | 300 | The 100 per language exam. Results in `exam_results/` |

Never paste gold or exam questions into the prompt or into `dev_questions.jsonl`. If a prompt
change is made to fix one, that question has been used for tuning (docs/12).

The Hindi and Marathi rows are not yet checked by a speaker.

## Conventions

"Docs" means the file says it. "Choice" means we decided it because the docs do not say. The team should confirm each choice.

| Topic | Rule | From |
|---|---|---|
| No year in the question | `years` is null. Code then uses the latest year held for that state (Maharashtra 2025) and says so in the answer | Choice. Docs do not say |
| "Last two assessments" | The planner gets [2024, 2025] | Choice |
| "From 2023 to 2025" | List every year: [2023, 2024, 2025] | Choice |
| Which talukas are over-exploited | `intent` = `category_count`, `metric` null. The plan should also carry `category` = `over_exploited`, which these rows do not score | Choice. The intent list has no list intent |
| Which districts extract the most | `rank` on `extract_total_ham`, places = the state | Docs 12 example |
| Sector split | `sector_split` with `metric` = `extract_total_ham` | Choice |
| Category change | `metric` null | Choice |
| Float positions | `float_map`, `metric` null | Choice |
| Basin | The string `Arabian Sea`. Ocean questions have `places` null | Choice |
| Refuse and clarify | Every field except `action` is null. Score these on `action` only, because the docs do not define the other fields | Choice |
| null and empty list | The scorer should treat `places: []` as null | Choice |
| Names | 2025 district names (docs 02). Taluka names spelled as in the 2025 table | Docs, choice |
| Bare district or taluka name | Means the district (docs 02). Questions here say which | Docs |
| Karjat | A taluka in both Ahilyanagar and Raigad, so ask which. This is scored after place matching, not on the raw model output | Docs 02 |

## Expected values

Computed from `data/tables/all_states_taluka.csv`, Maharashtra rows. Percentages are 100 x sum of extraction / sum of extractable. Figures are in ham. **Not yet checked by a person against the report.** docs/12 asks for values copied by hand from the report, so do that before calling these the expected values.

For en07 the 2024 names were mapped to 2025 names first: Ahmednagar to Ahilyanagar, Aurangabad to Chhatrapati Sambhajinagar (district and taluka), Osmanabad to Dharashiv (district and taluka), Yawatmal to Yavatmal, N and S Solapur to N. and S. Solapur, and the three Mumbai suburban units to Mumbai Sub. With that mapping all 359 units match. Three Mumbai units are left out because `assessed_as` differs; none of them changed category. Without the mapping the answer comes out short of units, so the executor needs it.
