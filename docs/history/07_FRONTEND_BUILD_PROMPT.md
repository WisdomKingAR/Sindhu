# 07 — Frontend Build Prompt

Copy everything below into your AI coding tool. Attach 02_TRD.md and 05_FRONTEND_ARCHITECTURE.md.

---

You are a senior frontend engineer. Build the web UI for **Sindhu**, where people ask about Indian groundwater (INGRES, western states) and ocean (ARGO, Arabian Sea) data in their own language and get an answer with a sourced chart.

**Stack:** React + Vite, Tailwind CSS, react-plotly.js, react-leaflet. No router, no state library. Follow the folder layout in 05 and the API contract in 02 section 6 exactly. Build against `api/mock.js` first; switch with `VITE_USE_MOCK`.

**Users:** farmers, district planners, students. Many are on phones and not technical.

**Design direction: a hydrographic survey chart.**
- Colours: paper `#F5F8F8`, ink `#10262E`, deep water `#0B5563`, shallow water `#BFE3E0`, line `#C9D8DA`.
- Category colours, always with a text label: Safe `#2E7D4F`, Semi-critical `#C58B00`, Critical `#D35400`, Over-exploited `#B3261E`, Saline / not computed `#6B7280`.
- Type: "Anek Latin" and "Anek Devanagari" for headings, "Noto Sans", "Noto Sans Devanagari", "Noto Sans Gujarati", "Noto Sans Kannada" and "Noto Sans Malayalam" for text (load the last three only when used).
- The memorable element is the depth profile and the chart area: large, calm, clearly labelled. Keep the rest quiet.
- Left-aligned, sentence case, no gradients, little motion.

**Screens and behaviour**
1. Header: name, interface toggle (EN, हिंदी, मराठी) and an "Answer in" menu: Auto, English, हिंदी, मराठी, then ગુજરાતી, ಕನ್ನಡ, कोंकणी, മലയാളം marked "beta" (show only those returned by `/api/catalog`). Send the choice as `language`.
2. Desktop: chat left (about 40%), result right. Below 768 px: one column.
3. First visit: three example questions, one in Marathi, sent on tap.
4. Composer: Enter sends, Shift+Enter adds a line, 500 character limit. Do not send while an input method is composing.
5. Handle `answer`, `clarify`, `refuse`, loading, error with Retry, and a 30 s timeout.
6. Charts: every `kind` in the contract (category change uses `table`); reversed y axis for profiles; 70/90/100 threshold lines.
7. Map: OpenStreetMap tiles with attribution; fit to points.
8. Under each result: source (title, period, retrieved date, link), warnings, and a collapsible "Show the query" with plan, SQL and row count.

**Quality and safety**
- Text from the API is untrusted: render as text only.
- Accept only `https:` source links.
- Keyboard reachable, visible focus, labels on controls, `aria-live` for new answers, `lang` attribute on all non-English text, taken from the response `language`.
- Respect reduced motion.
- No secrets in frontend code.

**Do not add:** login, landing page, fake statistics, sample numbers outside the mock file (label mock data "sample").

**Deliver** all files, `.env.example`, and run steps. Then run `npm run build`, fix every error, and tell me what you did not test.
