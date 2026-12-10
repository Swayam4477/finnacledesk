# Requirements - Module 3a: The Claims Tool

## Goal
Add a tool `get_my_expense_claims` to the MCP server that returns an employee's own expense claims as JSON, with no way for the AI model to request another employee's data.

## Functional Requirements

**FR1: The tool returns only the asker's claims**  
The tool reads `data/expense_claims.csv`, filters by `employee_id` matching the asker, and returns those rows as a JSON list. If the asker has no claims, return an empty list. Unknown employees (not in `employees.csv`) get an empty list, not an error.

*Test:* `test_an_employee_sees_only_their_own_claims()` and `test_an_unknown_employee_gets_no_claims()` pass.

**FR2: Claims come newest first**  
Sort results by `expense_date` descending so the most recent expense appears first in the list.

*Test:* `test_claims_come_newest_first()` checks that E012's claims are ["EXP-0031", "EXP-0027"] in that order.

**FR3: Each claim has all CSV fields**  
Return all nine columns from `data/expense_claims.csv`: claim_id, employee_id, expense_date, vendor, category, amount, status, decided_by, submitted_on. Dates stay as YYYY-MM-DD strings. Amounts are integers (4200, not "4200"). Empty `decided_by` values (for pending claims) remain as empty strings; do not omit the field or replace it with None.

*Test:* `test_each_claim_has_the_described_fields()` checks all eight fields and the date format.

**FR4: The tool takes no inputs**  
The Pydantic input model accepts no fields. The model cannot name an employee in the tool's arguments.

*Test:* `test_the_tool_takes_no_inputs()` checks the tool's input schema has no properties.

**FR5: The tool description guides the AI model**  
The docstring states what the tool returns, each field's meaning and format, that amounts are in rupees, and that it takes no input.

*Test:* Manual review during code generation.

## Guardrails

**G1: Asker identity comes from the system, never the model**  
The tool reads `asker_id` from `ctx.request_context.meta` using the existing `asker_id_from(ctx)` helper or directly with `getattr(ctx.request_context.meta, "asker_id", None)`. The tool's input schema has no properties—the model cannot provide, select, or override the employee identity through tool arguments. If the asker_id is missing, None, or empty, raise an error containing the exact word "asker", such as "No asker_id in request metadata". The model writes the tool's arguments, so the tool gives it no way to override who is asking.

*Why:* An employee must never see another employee's claims. The desk sets `asker_id` in `_meta`; the model never touches it.

*Test:* `test_a_call_with_no_asker_is_refused()` checks that a call with no asker fails with "asker" in the error.

**G2: The tool logs to stderr only**  
Use `logger.info()` and `logger.error()`, never `print()`. The MCP server uses stdout for the protocol; a stray print breaks the connection.

*Test:* All tests pass without protocol errors.

**G3: Real file errors are raised, not hidden**  
If `expense_claims.csv` is missing or malformed, let the exception propagate. The MCP server will pass it back to the desk. Don't suppress real errors by returning an empty list.

*Test:* Code review during generation.

**G4: Fresh data on every call**  
Read `data/expense_claims.csv` on every tool invocation. Don't cache claims in memory, so the tool always returns current data.

*Test:* Code review during generation.

## Implementation Scope

**Only `finnacle_mcp_server/server.py` may be modified** as part of Module 3a implementation. An optional new test file may be created if necessary.

**The following given files must not be modified:**
- `mcp_runtime.py`
- `handler.py`
- `tests/test_module3a.py`

Do not modify other existing application files, dependencies, CSV data or configuration.

**Do not open, read, print or expose `.env`.**
