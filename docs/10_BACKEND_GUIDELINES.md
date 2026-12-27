# 10 — Backend Guidelines

Day-to-day coding rules. The design is in 04, the API in 02, security in 09.

## Structure
- One job per module. Routes only parse, call and return.
- Only `executor.py` queries data. Only `llm.py` calls the model.
- Settings come from `config.py`. No `os.getenv` elsewhere in the app.
- Do not add a layer or library until something needs it.

## Python style
- Type hints on every function. `snake_case` for functions, `PascalCase` for classes, `UPPER_CASE` for constants.
- Keep functions short, about 40 lines. Return early.
- Format and lint with `ruff format` and `ruff check`.

## API
- Follow the contract in 02 section 6. Change the document and the frontend mock in the same commit.
- Every response model is a Pydantic model; request models use `extra="forbid"`.
- `clarify` and `refuse` are normal 200 responses, not errors.
- Errors use `{"error": {"code", "message"}}`. Never return a stack trace.
- Write blocking routes with `def`, not `async def`, so database and LLM calls do not stall the server.

## Database
- Fixed SQL templates with `:name` parameters. No f-strings holding user or model text.
- Keep SQL portable between SQLite and Postgres.
- The API connection is read-only. Only ingest scripts write.
- Ingest scripts can be re-run safely: load in one transaction and roll back if a total check fails.

## Data correctness
- Recompute percentages from sums.
- Missing stays missing (`NULL`), never 0.
- Keep the portal's year label unchanged.
- Record `assessed_as` for every groundwater row. Never compare across different unit types.
- Every row carries a `source_id`.

## LLM
- Prompts live next to their module, with a version constant used in the cache key.
- Validate all output. Retry once, then clarify.
- Set a timeout. Always have a template fallback for narration.

## Errors and logging
- Catch specific exceptions. No silent `except: pass`.
- Log request ID, intent, latency and error code. Never log keys or full prompts.

## Testing
- Add a test with each new intent, and a test with each bug fix.
- Tests run without network access; mock the LLM.
