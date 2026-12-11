# Execution Plan — Module 4

## Files to Change

### `claim_rules.py`
Replace the `raise NotImplementedError` in `decide_claim()` with the implementation of the three rules. This is the only file that changes.

## Implementation Order

1. **Parse and prepare data** (top of function):
   - Parse `claim["expense_date"]` to a `date` object using `date.fromisoformat()`.
   - Build a set of normalized (vendor, date) pairs from `earlier_claims` for duplicate detection.
   - Create a helper to normalize vendor names (strip, collapse spaces, uppercase).

2. **Check FIN-001 (meal limit)**:
   - Look up the grade's limit from `rules["meal_limit"]`.
   - If the grade is missing or not in the dictionary, mark the check as failed.
   - If a limit exists, compare `claim["amount"]` against it (at or under passes, over fails).
   - Record the check with rule_id, name, checked description, and passed flag.

3. **Check FIN-003 (deadline)**:
   - Calculate age as `today - expense_date`.
   - If age is at most 30 days, the check passes; otherwise it fails.
   - Record the check.

4. **Check FIN-008 (duplicate)**:
   - Normalize the current claim's vendor.
   - Check if the (normalized vendor, expense_date) pair is in the set.
   - Record the check.

5. **Decide based on the three checks**:
   - If FIN-008 failed (duplicate), return `{"decision": "refused", "decided_by": "FIN-008", "checks": [...]}`.
   - If FIN-003 failed (late), return `{"decision": "refused", "decided_by": "FIN-003", "checks": [...]}`.
   - If FIN-001 failed (over limit or no limit), return `{"decision": "manager_review", "decided_by": "", "checks": [...]}`.
   - If all three passed, return `{"decision": "approved", "decided_by": "AUTO-001", "checks": [...]}`.

## Tests to Write

No new tests. The locked tests in `tests/test_module4.py` verify the implementation.

## What Will Not Be Done

- No changes to `claim_decision.py`, `tests/test_module4.py`, or any other given files.
- No additional business rules beyond FIN-001, FIN-003, and FIN-008.
- No logging, no database writes, no AI calls inside `decide_claim()`.
- No automatic correction of claim data (vendor names, dates, amounts stay as supplied).
