# Code Generation Plan — Module 4

## Steps

- [x] **Step 1:** Create a helper function `_normalize_vendor(vendor: str) -> str` that strips leading and trailing spaces, collapses multiple spaces to one, and converts to uppercase.

- [x] **Step 2:** Parse `claim["expense_date"]` to a `date` object using `date.fromisoformat()`.

- [x] **Step 3:** Build a set of normalized (vendor, date) pairs from `earlier_claims`. For each earlier claim, normalize the vendor and parse the expense_date, then add the tuple to the set.

- [x] **Step 4:** Create the `checks` list to hold all three check results.

- [x] **Step 5:** Implement FIN-001 meal limit check:
  - Get the employee's grade from `claim.get("grade")`.
  - Look up the limit from `rules["meal_limit"].get(grade)`.
  - If no limit is found (grade missing or not in rules), mark the check as failed with an appropriate description.
  - If a limit exists, compare `claim["amount"]` against it (passes if at or under, fails if over).
  - Format the checked description with whole rupee amounts, commas, and the rupee symbol.
  - Append the check dict to `checks`.

- [x] **Step 6:** Implement FIN-003 deadline check:
  - Calculate the age as `(today - expense_date).days`.
  - Check passes if age is at most 30 days, fails if 31 or more.
  - Format the checked description to show the age and the limit.
  - Append the check dict to `checks`.

- [x] **Step 7:** Implement FIN-008 duplicate check:
  - Normalize the current claim's vendor.
  - Create a tuple of (normalized_vendor, expense_date).
  - Check if the tuple is in the earlier claims set (passes if not found, fails if found).
  - Format the checked description to show the vendor and date being checked.
  - Append the check dict to `checks`.

- [x] **Step 8:** Determine the decision based on the three checks:
  - Check if FIN-008 failed (duplicate): return refused with decided_by "FIN-008".
  - Check if FIN-003 failed (late): return refused with decided_by "FIN-003".
  - Check if FIN-001 failed (over limit or no limit): return manager_review with decided_by "".
  - If all three passed: return approved with decided_by "AUTO-001".

- [x] **Step 9:** Return the result dict with keys: decision, decided_by, checks.

- [x] **Step 10:** Run `uv run pytest tests/test_module4.py` to verify all locked tests pass.

- [x] **Step 11:** Run `uv run pytest` to verify all tests (including earlier modules) pass.

- [x] **Step 12:** Test the end-to-end flow with `uv run ask.py --receipt receipts/RC-14.png --as E012` followed by `uv run ask.py "Yes, file it" --as E012`, expecting automatic approval (AUTO-001).

- [x] **Step 13:** Run `uv run check.py` to verify code formatting and style.
