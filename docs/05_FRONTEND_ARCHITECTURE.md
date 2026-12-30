# 05 — Frontend Architecture

> Written before the build. Where this differs from the app, [README](../README.md) and [00_DECISIONS_AND_CHANGES](00_DECISIONS_AND_CHANGES.md) are right.

## 1. Layout (by feature)
```
frontend/src/
  main.jsx  App.jsx  index.css
  shared/          api/client.js, api/mock.js, ErrorState, Loading, i18n/
  features/
    chat/          MessageList  Composer  SuggestionChips  useChat.js
    results/       ResultPanel  ChartPanel  StatCard  DataTable  MapPanel
    trust/         SourceDrawer  QueryViewer  Warnings
    voice/         MicButton  PlayButton
```

## 2. Screen
```
+--------------------------------------------------+
| Sindhu   UI [EN|हिं|मरा]   Answer in [Auto ▾] |
+---------------------+----------------------------+
| conversation        | chart                      |
|                     | map (when relevant)        |
| [example questions] | source · show the query    |
| [ ask...     Send ] |                            |
+---------------------+----------------------------+
```
Under 768 px: one column, each result under its message.

## 3. State
| State | Where |
|---|---|
| messages, selected result, pending | `useChat` |
| session_id | `crypto.randomUUID()` kept in sessionStorage |
| language | state plus localStorage |

React state is enough. No router, no state library.

## 4. UI states
| State | Show |
|---|---|
| First visit | Three example questions (groundwater, ocean, Marathi) |
| Loading | "Reading your question"; disable Send |
| answer | Text, chart, sources, query |
| clarify | Question with tappable choices from `suggestions` |
| refuse | Plain reason and suggestions |
| Error | What failed and a Retry button |

## 5. Charts
| kind | Rendering |
|---|---|
| stat | Big value with category text |
| bar / hbar | Threshold lines at 70, 90, 100 when given |
| line | Year or date on x |
| stacked | Sector split |
| profile | y reversed (surface at top) |
| table | Coverage and category-change lists (from, to, both stage values) |

## 6. Rules
- Render model text as plain text. Never `dangerouslySetInnerHTML`.
- Leaflet popups take React children, not HTML strings.
- Source links: `https:` only, `rel="noopener noreferrer"`.
- No API keys in the frontend.
- Lazy-load Plotly and the map.
- Keep the map on the western coast and Arabian Sea. Basemap borders can be disputed, so do not show a national view.
- Config: `VITE_API_URL=http://localhost:8000` (public value).
