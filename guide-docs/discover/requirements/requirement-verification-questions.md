# Requirement Verification Questions - Module 3a

## Question 1: How should the tool handle CSV parsing errors?
If `expense_claims.csv` is missing or malformed, what should the tool do?

A. Raise an exception that the MCP server will pass back to the desk  
B. Log the error to stderr and return an empty list  
C. Return an error message in the JSON response  
D. Other (please describe)

**Recommended: A** — The test file expects exceptions for real errors, and the desk can handle them consistently.

[Answer]: A. Raise an exception that the MCP server will pass back to the desk. Do not suppress genuine file or parsing errors by returning an empty list. Read `data/expense_claims.csv` on every tool call rather than caching it in memory, ensuring that the returned claims are always current.

---

## Question 2: Should the tool validate that the asker_id exists in employees.csv?
An asker might be "E999" (not in employees.csv). Should the tool check that first?

A. Yes, raise an error if the asker is not in employees.csv  
B. No, just return an empty list (they have no claims)  
C. Other (please describe)

**Recommended: B** — The test `test_an_unknown_employee_gets_no_claims()` expects an empty list for E999.

[Answer]: B. Do not validate the asker_id against employees.csv. Return an empty list for an unknown employee or an employee with no claims.

The tool must take no inputs at all, including employee ID or date range. It must obtain the asker_id exclusively from the request's `_meta` and return only claims belonging to that asker. The AI model must never be allowed to supply or override the employee identity through tool arguments.

If the asker_id is missing, None or empty, raise an error immediately with the message "No asker_id in request metadata". The error must contain the word "asker" to satisfy the regression test.

---

## Question 3: What fields from the CSV should the tool return?
The CSV has: claim_id, employee_id, expense_date, vendor, category, amount, status, decided_by, submitted_on.

A. All fields exactly as they are  
B. All fields except decided_by (internal use)  
C. Only the fields the test checks (claim_id, employee_id, expense_date, vendor, category, amount, status, submitted_on)  
D. Other (please describe)

**Recommended: A** — Return everything. The test checks eight fields, but it's safe to include decided_by too. The model can ignore what it doesn't need.

[Answer]: A. Return every column from `data/expense_claims.csv`, including claim_id, employee_id, expense_date, vendor, category, amount, status, decided_by and submitted_on.

Do not omit any field. If decided_by is empty for a pending claim, preserve it as an empty string rather than removing the field or replacing it with another value.

Return only the asker's own claims, sorted newest first by expense_date in descending order, not by submitted_on.

---

## Question 4: How should dates be formatted in the JSON output?
The CSV has dates as "2026-12-07". Should the tool change that format?

A. Keep them as YYYY-MM-DD strings from the CSV  
B. Convert them to ISO 8601 with time (2026-12-07T00:00:00Z)  
C. Other (please describe)

**Recommended: A** — The test expects "2026-12-07". Keep it simple; no conversion needed.

[Answer]: A. Preserve all dates as YYYY-MM-DD strings exactly as they appear in the CSV. Do not add timestamps, time zones or perform unnecessary date-format conversions. Claims must be sorted by expense_date in descending order so that the most recent expense appears first.

---

## Question 5: Should the tool convert amount to a number?
The CSV has amounts as "4200". Should the JSON return them as numbers or strings?

A. Numbers (4200)  
B. Strings ("4200")  
C. Other (please describe)

**Recommended: A** — Numbers are easier for the model to reason about (comparing totals, finding the largest claim).

[Answer]: A. Return amounts as whole numbers (Python integers), as represented in the CSV. For example, return 4200 instead of "4200", 4200.0 or "₹4200". Do not add currency symbols or formatting.

---

## Assumptions
1. The CSV files are in `data/expense_claims.csv` and `data/employees.csv` relative to the project root.
2. The CSV has a header row and uses standard Python csv.DictReader parsing.
3. "Newest first" means sorting by `expense_date` descending. If two claims have the same date, their order doesn't matter.
4. If the asker_id is None or empty, the tool raises an error immediately (the test `test_a_call_with_no_asker_is_refused` expects this).
