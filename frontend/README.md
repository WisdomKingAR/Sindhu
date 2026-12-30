# Sindhu frontend

One page: chat on the left, the result on the right. Below 768 px it is one column.

## Run

```bash
cd frontend
npm install
cp .env.example .env      # calls the API; set VITE_USE_MOCK=true in .env for sample data without a backend
npm run dev               # http://localhost:5173
```

Set `VITE_USE_MOCK=false` to call the backend at `VITE_API_URL`. Restart the dev server after a change.

```bash
npm test
npm run build
```

## Mock

Every mock answer is labelled "sample". Groundwater figures are copied from `data/tables`
(`tests/mockData.test.js` checks them). The ocean profile is made up and cites no source.
Type `sample error` to see the error and Retry state.

## What the backend needs to match

The contract in `docs/02` section 6 leaves these open. This is how the page reads them.

| Case | What the page expects |
|---|---|
| `table` | `x` is the row labels; each series is a column (`name` is the heading, `y` the cells). Category cells use `safe`, `semi_critical`, `critical`, `over_exploited`, `saline` |
| `stat` | `x` is the place names, `series[0].y` the values, `y_label` the unit |
| `profile` | `x` is the measured value, each `series[i].y` the pressures, `invert_y` true |
| Category colour | Worked out from the value when `thresholds` is exactly `[70, 90, 100]` |
| `/api/catalog` | `languages` (and optionally `beta_languages`) as lists of language codes |

`bar`, `hbar`, `line` and `profile` are drawn. `stacked` shows as a table. `map` is ignored in Round 1.
