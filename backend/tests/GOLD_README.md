# Gold questions

`gold_questions.jsonl` holds the English core set (15 rows), written before the planner prompt. Never paste these into the prompt or into `dev_questions.jsonl`. If a prompt change is made to fix one, that question has been used for tuning (docs/12).

Mix: en01-en07 groundwater, en08-en10 ocean, en11-en15 refuse or clarify (forecast, outside the five states, year not held, variable not held, ambiguous).

## Who wrote the Hindi and Marathi rows

Claude (an AI tool) wrote the 30 core and 12 Romanised or mixed rows on 27 December 2026, translating the English set. No speaker has checked them, and the writer knew the system, so scores on them are weaker evidence than rows written by the team. They are in `gold_questions.jsonl`. Say this wherever a score on them is shown. The blank tables below are still the place for the team's own versions.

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

## Hindi and Marathi (a speaker writes these)

Write each the way you would ask it. Do not translate word for word. The expected plan stays the same as the English row; only `lang` changes. Someone who did not write the planner prompt should write some of them.

| ID | English | Hindi | Marathi |
|---|---|---|---|
| en01 | What was the stage of groundwater extraction in Pune district in 2025? |  |  |
| en02 | Which districts in Maharashtra extract the most groundwater? |  |  |
| en03 | Compare the stage of extraction in Niphad and Sinnar talukas of Nashik district in 2025. |  |  |
| en04 | How did the stage of groundwater extraction in Jalgaon district change from 2023 to 2025? |  |  |
| en05 | In Latur district, how much groundwater was extracted for irrigation, domestic and industrial use in 2024? |  |  |
| en06 | Which talukas in Amravati district were over-exploited in 2025? |  |  |
| en07 | Which talukas in Maharashtra changed category between the 2024 and 2025 assessments? |  |  |
| en08 | How does salinity change with depth in the Arabian Sea in 2024? |  |  |
| en09 | How did the surface temperature of the Arabian Sea change during 2025? |  |  |
| en10 | Show where Argo floats recorded profiles in the Arabian Sea in 2023. |  |  |
| en11 | What will the stage of groundwater extraction in Nashik district be in 2030? |  |  |
| en12 | What is the stage of groundwater extraction in Jaipur district, Rajasthan, in 2025? |  |  |
| en13 | What was the stage of groundwater extraction in Kolhapur district in 2015? |  |  |
| en14 | What is the nitrate level in the groundwater of Nagpur district? |  |  |
| en15 | What is the stage of groundwater extraction in Karjat taluka in 2025? |  |  |

Keep the trap in en15: the Hindi and Marathi versions must say Karjat taluka without naming a district.

## Extra set: 12 rows to write

Romanised means Hindi or Marathi typed in English letters. Code-mixed means Devanagari with English terms such as "stage of extraction". Use the same expected plan as the base row, with `lang` set to `hi` or `mr`.

| Row | Language | Style | Base | Expected action | Question |
|---|---|---|---|---|---|
| hi-rom-1 | Hindi | Romanised | en01 | query |  |
| hi-rom-2 | Hindi | Romanised | en06 | query |  |
| hi-rom-3 | Hindi | Romanised | en11 | refuse |  |
| mr-rom-1 | Marathi | Romanised | en03 | query |  |
| mr-rom-2 | Marathi | Romanised | en05 | query |  |
| mr-rom-3 | Marathi | Romanised | en15 | clarify |  |
| hi-mix-1 | Hindi | Code-mixed | en02 | query |  |
| hi-mix-2 | Hindi | Code-mixed | en07 | query |  |
| hi-mix-3 | Hindi | Code-mixed | en13 | refuse |  |
| mr-mix-1 | Marathi | Code-mixed | en04 | query |  |
| mr-mix-2 | Marathi | Code-mixed | en09 | query |  |
| mr-mix-3 | Marathi | Code-mixed | en14 | refuse |  |
