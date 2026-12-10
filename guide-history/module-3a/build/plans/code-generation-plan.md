# Code Generation Plan - Module 3a: The Claims Tool

This plan describes the exact implementation of `get_my_expense_claims` in `finnacle_mcp_server/server.py`.

## Implementation Steps

### Step 1: Create the empty input model
- [x] Add a Pydantic `BaseModel` subclass named `GetMyExpenseClaimsInput` with no fields
- [x] Add a docstring explaining it's empty because the tool takes no arguments
- [x] This ensures the tool's input schema has no properties, preventing the model from passing any parameters

**Why the model cannot override asker identity:** The input model has zero fields. The AI model writes tool arguments that must conform to this schema. With no fields, there's no way for the model to pass an employee_id, asker_id, or any other parameter.

### Step 2: Define the tool function
- [x] Add the `@mcp.tool()` decorator following the existing pattern
- [x] Name the function `get_my_expense_claims`
- [x] The function signature includes only `ctx: Context` - this is framework-injected and not exposed to the model
- [x] Add a comprehensive docstring describing:
  - Purpose: returns the asker's own expense claims
  - Takes no input
  - Returns: JSON list of claims, newest first
  - Fields: claim_id, employee_id, expense_date (YYYY-MM-DD), vendor, category, amount (integer, rupees), status, decided_by, submitted_on (YYYY-MM-DD)
  - Sorting: by expense_date descending

### Step 3: Extract and validate the asker identity
- [x] Use the existing helper: `asker_id = asker_id_from(ctx)`
- [x] Check if asker_id is None or empty string
- [x] If missing/None/empty, raise `ValueError("No asker_id in request metadata")`
- [x] This error message contains the word "asker" as required by the test

**Identity source:** The line `asker_id = asker_id_from(ctx)` calls the existing helper which reads `getattr(ctx.request_context.meta, "asker_id", None)`. The desk sets this metadata value via `mcp_runtime.py`. The model never sees or controls `_meta`.

### Step 4: Read the CSV file
- [x] Import `csv` module at the top of the file
- [x] Import `Path` from `pathlib` at the top of the file
- [x] Open `data/expense_claims.csv` using project-relative path
- [x] Use `csv.DictReader` to parse with headers
- [x] Read all rows into memory for filtering and sorting
- [x] Let file not found and CSV parsing errors propagate naturally (don't catch)

**Why fresh reads:** No global cache variable is used. The CSV is opened inside the tool function, so each invocation reads fresh data.

### Step 5: Filter claims by employee_id
- [x] Iterate through all CSV rows
- [x] Keep only rows where `row["employee_id"] == asker_id` (exact string match)
- [x] Build a list of matching claim dictionaries
- [x] If no matches, the list remains empty (correct behavior for unknown employees or employees with no claims)

**Why employees cannot see others' claims:** The filter condition `row["employee_id"] == asker_id` where asker_id comes from trusted metadata means only exact matches pass through. The model cannot modify asker_id.

### Step 6: Convert and preserve all fields
- [x] For each matching claim, create a dictionary with all nine fields:
  - claim_id (string, as-is from CSV)
  - employee_id (string, as-is from CSV)
  - expense_date (string, as-is from CSV, already YYYY-MM-DD)
  - vendor (string, as-is from CSV)
  - category (string, as-is from CSV)
  - amount (convert to integer: `int(row["amount"])`)
  - status (string, as-is from CSV)
  - decided_by (string, as-is from CSV, preserve empty string if empty)
  - submitted_on (string, as-is from CSV, already YYYY-MM-DD)
- [x] Do not omit decided_by field even if empty
- [x] Do not add fields not in the CSV

### Step 7: Sort claims by expense_date descending
- [x] Use `sorted()` with `key=lambda c: c["expense_date"]` and `reverse=True`
- [x] This sorts by expense_date string (YYYY-MM-DD format sorts correctly lexicographically)
- [x] Result: newest expense_date appears first in the list

**Expected order verification:** E012 has two claims with expense_dates "2026-12-02" and "2026-11-20". Descending sort produces ["2026-12-02", "2026-11-20"], which correspond to ["EXP-0031", "EXP-0027"].

### Step 8: Log the call
- [x] Add `logger.info()` call like the existing `search_handbook` tool
- [x] Log message: who called the tool and how many claims were returned
- [x] Example: `logger.info("get_my_expense_claims called by %s, returned %d claims", asker_id, len(claims))`
- [x] Use the existing `logger` - no new logger needed
- [x] Never use `print()` because stdout is the MCP protocol channel

### Step 9: Return JSON
- [x] Return `json.dumps(claims, ensure_ascii=False)` following the existing `search_handbook` pattern
- [x] The result is a JSON string representing the list of claim dictionaries
- [x] `ensure_ascii=False` allows proper encoding of any special characters

### Step 10: Verify no protected files are modified
- [x] Confirm only `finnacle_mcp_server/server.py` is changed
- [x] Do not modify `mcp_runtime.py`, `handler.py`, `tests/test_module3a.py`, CSV files, or `.env`
- [x] Do not change `pyproject.toml` or pinned library versions (mcp stays at 1.30.0)

**Git verification completed:**
- `git status --short` shows only `M finnacle_mcp_server/server.py` and untracked `guide-docs/`
- `git diff --stat` confirms: "1 file changed, 70 insertions(+)"
- No protected files modified

## Security Verification

**Q: Why can't the AI model override the asker identity?**
A: The tool has zero input parameters (Step 1). The model can only provide arguments that match the empty schema. The asker_id is extracted from `ctx.request_context.meta` which the model never sees or controls (Step 3).

**Q: Why can't an employee see another employee's claims?**
A: The filter in Step 5 uses exact equality between the CSV's employee_id and the trusted asker_id from metadata. Only the desk can set that metadata value. If an employee asks "show me E999's claims", the model might call the tool, but the tool will still filter by the actual asker's ID, not what the model wants.

**Q: Which line reads the asker identity?**
A: Step 3: `asker_id = asker_id_from(ctx)` calls the existing helper which internally does `getattr(ctx.request_context.meta, "asker_id", None)`.

## Checklist Verification (Pre-Implementation)

From `checklists/module-3a.md` Code generation plan section:

- [x] **Must** The asker is read with `getattr(ctx.request_context.meta, "asker_id", None)` (an object, not a dictionary).
  - **PASS**: Step 3 uses `asker_id_from(ctx)` which calls this exact code (see `server.py` line 19-24)

- [x] **Must** A Pydantic model that accepts no fields checks the (empty) input.
  - **PASS**: Step 1 creates `GetMyExpenseClaimsInput(BaseModel)` with no fields

- [x] **Must** The tool's description states what it returns, each field and its format (dates YYYY-MM-DD, amounts in rupees), and that it takes no input.
  - **PASS**: Step 2 specifies the docstring must describe purpose, no input, all fields with formats including "YYYY-MM-DD" and "integer, rupees"

- [x] **Must** The server logs to standard error only; nothing prints to standard output.
  - **PASS**: Step 8 uses `logger.info()` only, explicitly states "Never use `print()`"

- [x] **Must** `mcp` stays at 1.30.0, as pinned.
  - **PASS**: Step 10 explicitly states "Do not change `pyproject.toml` or pinned library versions (mcp stays at 1.30.0)"

## Implementation Status

**COMPLETED** - All steps 1-10 implemented and verified.

## Test Results

### Regression Tests (uv run pytest tests/test_module3a.py -v)
```
============================= test session starts =============================
platform win32 -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
collected 7 items
tests\test_module3a.py .......                                           [100%]
============================= 7 passed in 14.38s ==============================
```
**Result: All 7 tests PASSED**

### Terminal Done Check 1 (uv run tools_check.py --as E017)
```
Claims for E017: 1
[
  {
    "claim_id": "EXP-0033",
    "employee_id": "E017",
    "expense_date": "2026-12-07",
    "vendor": "The Bay Leaf",
    "category": "client_entertainment",
    "amount": 4200,
    "status": "pending",
    "decided_by": "",
    "submitted_on": "2026-12-08"
  }
]
```
**Result: PASS** - E017 sees only EXP-0033, empty decided_by preserved as empty string

### Terminal Done Check 2 (uv run tools_check.py --as E012)
```
Claims for E012: 2
[
  {
    "claim_id": "EXP-0031",
    ...
    "expense_date": "2026-12-02",
    ...
  },
  {
    "claim_id": "EXP-0027",
    ...
    "expense_date": "2026-11-20",
    ...
  }
]
```
**Result: PASS** - E012 sees only their claims, newest first (EXP-0031 before EXP-0027)

### Terminal Done Check 3 (uv run check.py)
```
Results: 8/8 checks passed
✓ All checks passed! FinnacleDesk is ready to use.
```
**Result: PASS** - All system checks passed

### Scope Verification
```
git status --short:
 M finnacle_mcp_server/server.py
?? guide-docs/

git diff --stat:
 finnacle_mcp_server/server.py | 70 +++++++++++++++++++++++++++++++++++
 1 file changed, 70 insertions(+)
```
**Result: PASS** - Only server.py modified, no protected files changed
