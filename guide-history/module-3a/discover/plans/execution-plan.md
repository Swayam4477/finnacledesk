# Execution Plan - Module 3a: The Claims Tool

## Overview
Implement the `get_my_expense_claims` MCP tool in the existing server. This tool returns an employee's own expense claims with no way for the AI model to access another employee's data.

## Files to Modify

**Modified:**
- `finnacle_mcp_server/server.py` - Add the new tool implementation

**Created (optional):**
- A new test file if additional test coverage is needed beyond `tests/test_module3a.py`

**Protected (given files - must not be modified):**
- `mcp_runtime.py` - MCP session management, already complete
- `handler.py` - Main message handler, not needed for Module 3a
- `tests/test_module3a.py` - Locked regression tests
- `data/expense_claims.csv` - Given data
- `data/employees.csv` - Given data
- `.env` - Must not be opened, read, printed or exposed

**Unchanged:**
- All other application files, dependencies, CSV data, and configuration

## Execution Steps

### Step 1: Inspect Existing Code
Read `finnacle_mcp_server/server.py` to understand:
- The FastMCP tool registration pattern using `@mcp.tool()` decorator
- How the existing `search_handbook` tool is structured
- The `asker_id_from(ctx)` helper function and its behavior
- The existing logger configuration
- How tools return JSON strings

Read `tests/test_module3a.py` to understand expected behavior without modifying it.

Read `data/expense_claims.csv` schema to understand all nine fields.

### Step 2: Implement the Tool in server.py

**2a. Define the input model**
Create a Pydantic model with no fields to enforce zero inputs:
```python
class GetMyExpenseClaimsInput(BaseModel):
    """Empty input model - this tool takes no arguments."""
    pass
```

**2b. Register the tool**
Use the `@mcp.tool()` decorator following the existing pattern. The function signature must include only the `Context` parameter, which is framework-injected and not exposed to the model.

**2c. Write the tool description (docstring)**
The docstring is what the AI model sees. It must describe:
- What the tool returns (the asker's own expense claims)
- That it takes no input
- Each field returned and its format
- Dates as YYYY-MM-DD
- Amounts in rupees as integers
- That claims are sorted newest first

**2d. Extract the asker identity**
Use the existing `asker_id_from(ctx)` helper or call `getattr(ctx.request_context.meta, "asker_id", None)` directly.

If the asker_id is missing, None, or empty, raise an error immediately with a message containing the word "asker", such as:
```python
raise ValueError("No asker_id in request metadata")
```

**2e. Read the CSV**
Read `data/expense_claims.csv` fresh on every invocation using Python's `csv.DictReader`. Use the project-relative path `data/expense_claims.csv`.

Allow file and parsing errors to propagate naturally. Do not catch exceptions and return empty lists.

**2f. Filter claims**
Filter rows where `employee_id` exactly matches the asker_id. Unknown employees or employees with no claims get an empty list.

**2g. Convert and preserve fields**
For each matching claim:
- Convert `amount` from string to integer
- Keep all other fields as strings
- Preserve all nine fields: claim_id, employee_id, expense_date, vendor, category, amount, status, decided_by, submitted_on
- Keep empty `decided_by` values as empty strings

**2h. Sort claims**
Sort the filtered claims by `expense_date` in descending order (newest first).

**2i. Return JSON**
Return `json.dumps(claims, ensure_ascii=False)` following the existing pattern.

**2j. Add logging**
Log the call using `logger.info()` for stderr output, following the `search_handbook` pattern. Never use `print()`.

### Step 3: Run Tests

**3a. Module 3a regression tests**
Run `uv run pytest tests/test_module3a.py` to verify:
- `test_the_tool_exists` - tool is registered
- `test_an_employee_sees_only_their_own_claims` - E017 sees only EXP-0033
- `test_claims_come_newest_first` - E012's claims are ordered ["EXP-0031", "EXP-0027"]
- `test_each_claim_has_the_described_fields` - all eight fields present, correct format
- `test_the_tool_takes_no_inputs` - input schema has no properties
- `test_a_call_with_no_asker_is_refused` - error contains "asker"
- `test_an_unknown_employee_gets_no_claims` - E999 gets empty list

**3b. Official terminal done checks**
Per the success criteria, run:
1. `uv run pytest tests/test_module3a.py` - must pass
2. `uv run tools_check.py --as E017` - must list EXP-0033 only
3. `uv run tools_check.py --as E012` - must list only E012's claims
4. `uv run check.py` - must pass every line

### Step 4: Verify Implementation Scope
Run `git status` and `git diff` to confirm only `finnacle_mcp_server/server.py` was modified and no protected files were changed.

## What This Module Does NOT Do
- Does not modify the chat page or main handler
- Does not connect the tool to the agent (that's Module 3b)
- Does not modify MCP runtime or session management
- Does not add new dependencies or change configuration
- Does not create or modify employee or claim data

## Security and Privacy Guarantees
- The AI model has no way to request another employee's claims
- The tool's input schema is empty - no parameters at all
- Identity comes exclusively from trusted system metadata set by the desk
- The model writes tool arguments but cannot override the asker identity
- An employee can only see their own claims through this tool
