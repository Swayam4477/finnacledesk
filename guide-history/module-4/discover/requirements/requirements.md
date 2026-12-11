# Requirements — Module 4: Claim Decision in Code

## Goal

Implement `decide_claim()` in `claim_rules.py` to apply three business rules (FIN-001, FIN-003, FIN-008) and decide whether a confirmed expense claim should be approved automatically, refused, or sent to a manager for review. The function is pure Python with no AI calls, no file access, and no database queries, making it testable and deterministic. Because it does not interpret receipt text as instructions, its decisions depend only on the numeric and date facts supplied as arguments.

## Functional Requirements

### FR1: Apply FIN-001 meal limit by grade
Check the claim amount against the meal limit for the employee's grade. Look up the limit from `rules["meal_limit"]` using the grade as the key; do not hardcode the limits inside `decide_claim()`. A claim exactly at the limit passes; one rupee over fails. If the grade is missing or not in the rules dictionary, the check fails because the limit cannot be verified.

**Test:** `test_exactly_at_the_meal_limit_passes`, `test_one_rupee_over_the_meal_limit_goes_to_the_manager_not_approval`, `test_the_limit_depends_on_the_grade`, `test_no_known_limit_for_the_grade_goes_to_the_manager`

### FR2: Apply FIN-003 deadline (30 days)
Calculate the claim's age as the difference between `today` (the course date supplied as an argument) and the expense date. An expense at most 30 days old passes; 31 days or older fails and is refused. Parse the expense date string with `date.fromisoformat()` and compare as `datetime.date` objects, never as text.

**Test:** `test_thirty_days_old_passes`, `test_thirty_one_days_old_is_refused_by_fin_003`

### FR3: Apply FIN-008 duplicate detection
Refuse a claim if an earlier claim for the same employee has the same vendor and expense date. Normalize vendor names by stripping spaces, collapsing multiple spaces to one, and converting to uppercase. Build a set of normalized (vendor, date) pairs once from `earlier_claims`, then check the current claim's normalized pair with a single lookup.

**Test:** `test_a_duplicate_is_refused_by_fin_008`, `test_same_vendor_on_another_day_is_not_a_duplicate`

### FR4: Evaluate all three checks and record them
Always run and record all three checks in order (FIN-001, FIN-003, FIN-008), even if one fails. Each check includes `rule_id`, `name`, `checked` (what was compared, in plain words), and `passed` (boolean). Format amounts as whole rupees with commas and the rupee symbol: for example, "₹1,200 against the grade 3 limit of ₹2,500".

**Test:** `test_a_claim_that_passes_all_three_rules_is_approved`, `test_each_check_says_what_was_compared`

### FR5: Decide based on check results
If a duplicate is found, refuse the claim with `decided_by` set to "FIN-008". If the claim is late (not a duplicate), refuse with "FIN-003". If the claim is over the limit or has no known limit (and is not refused), send to manager review with `decided_by` set to an empty string. If all three checks pass, approve with "AUTO-001". A duplicate takes priority over a late claim.

**Test:** `test_a_duplicate_wins_over_the_deadline`, `test_a_claim_that_passes_all_three_rules_is_approved`

## Guardrails

**G1: Pure function with no side effects.** `decide_claim()` reads no files, makes no network calls, queries no database, and uses no clock. It depends only on its four arguments. This makes it testable in isolation and deterministic: it does not interpret receipt text as instructions, so its decisions are based only on the numeric and date facts supplied.

**How enforced:** No imports beyond `datetime.date`, no I/O operations, no calls to external systems. The function signature and docstring make the contract explicit.

**G2: Anything not clearly approved goes to manager review, never to automatic approval.** A claim one rupee over the limit, a claim with an unknown grade, and any situation not explicitly covered by the three rules must result in "manager_review", never "approved".

**How enforced:** The decision logic only returns "approved" when all three checks pass and the amount is at or under the known limit. All other non-refusal cases return "manager_review".

**G3: Duplicates and late claims are always refused, never sent for review.** A duplicate (FIN-008) or a claim over 30 days old (FIN-003) must be refused with the appropriate `decided_by` value, not sent to a manager.

**How enforced:** The decision logic checks for duplicates and late claims before considering manager review. The return value explicitly sets `decided_by` to "FIN-008" or "FIN-003" for these cases.

## How Requirements Will Be Tested

Each requirement is verified by one or more locked tests in `tests/test_module4.py`:

- FR1: Five tests verify the meal limit check, including exact limit, over limit, grade dependency, and unknown grade.
- FR2: Two tests verify the deadline, including exactly 30 days (passes) and 31 days (refused).
- FR3: Two tests verify duplicate detection, including normalization and same vendor on different days.
- FR4: Two tests verify that all three checks appear in the result and contain required fields.
- FR5: Multiple tests verify the decision logic, including priority of duplicate over deadline.

Additional verification:

- Run `uv run pytest tests/test_module4.py` to confirm all locked tests pass.
- Run `uv run pytest` to confirm earlier modules' tests still pass.
- File receipt RC-14 as employee E012 and confirm automatic approval (AUTO-001).
- Run `uv run check.py` to verify code formatting and style.
