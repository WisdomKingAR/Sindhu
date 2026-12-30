# 11 — Frontend Guidelines

> Written before the build. Where this differs from the app, [README](../README.md) and [00_DECISIONS_AND_CHANGES](00_DECISIONS_AND_CHANGES.md) are right.

Day-to-day coding rules. Structure is in 05, design direction in 07.

## Components
- Function components and hooks. One component per file, `PascalCase.jsx`.
- Split a component when it passes about 150 lines or does two jobs.
- Only `api/client.js` calls `fetch`. Components get data through props or `useChat`.
- Keep state as local as possible. Do not store values you can derive.

## Styling
- Define colours and fonts once as Tailwind theme tokens in `index.css`. No hex values in components.
- Design for 360 px width first.
- Category is always shown as colour plus text.

## Text and languages
- All interface text lives in `i18n/strings.js` with `en`, `hi` and `mr`.
- Set `lang` on all non-English content.
- Answer languages nobody on the team can read stay marked "beta".
- Allow for longer text; do not fix button widths.
- Have a Marathi and Hindi speaker read every string.
- Use one name per action everywhere.

## States
- Every request handles loading, success, empty and error.
- Disable Send while waiting. Keep the typed text if sending fails.
- Error messages say what happened and what to do next.

## Accessibility
- Use real buttons, labels and headings.
- Visible focus; everything works by keyboard.
- Announce new answers with `aria-live="polite"`.
- Give each chart a short text summary.

## Safety and performance
- No `dangerouslySetInnerHTML`. No secrets in `VITE_` variables.
- Lazy-load Plotly and Leaflet.
- Use stable `key` values, not array indexes, for messages.

## Before each merge
- [ ] `npm run build` passes
- [ ] Tried at 360 px and on desktop
- [ ] Keyboard only works
- [ ] English, Hindi and Marathi checked
- [ ] No console errors
