# Requirements Verification Questions — Module 4

## Question 1: Check order and priority
When a claim fails multiple rules (for example, it's both over the limit and a duplicate), which decision should win?

**Options:**
A. First failure wins: refuse if duplicate (FIN-008), else refuse if late (FIN-003), else review if over limit (FIN-001)
B. Duplicates always refused (FIN-008), late claims always refused (FIN-003), over-limit goes to manager review
C. Manager review for any failure, refused only if explicitly stated
D. Other (please describe)

**Recommended:** B — The docstring says duplicates are refused (FIN-008), late claims are refused (FIN-003), and "otherwise manager_review" for things like over-limit or unknown grades. The test `test_a_duplicate_wins_over_the_deadline` confirms a duplicate that's also late is refused by FIN-008.

[Answer]:
B — Evaluate and record all three checks before making the final decision. A duplicate claim is refused under FIN-008, which takes priority over a late claim. A late claim is refused under FIN-003. If neither refusal condition applies, an over-limit claim or a claim with an unknown grade goes to manager_review with an empty decided_by. If all three checks pass, return approved with decided_by set to AUTO-001.

---

## Question 2: Vendor normalization details
When comparing vendor names for duplicates, should we:

**Options:**
A. Normalize once when building the set: strip, collapse spaces, uppercase
B. Normalize both the set and the current claim's vendor at comparison time
C. Use a helper function that normalizes any vendor string the same way every time
D. Other (please describe)

**Recommended:** A — Build the set once with normalized (vendor, date) pairs from `earlier_claims`, then normalize the current claim's vendor once and check if the pair is in the set. This keeps the duplicate check to a single lookup as the requirements say.

[Answer]:
A — Normalize vendor names by stripping leading and trailing spaces, collapsing multiple spaces into one and converting them to uppercase. Use the same normalization for earlier claims and the current claim. Build a set of normalized (vendor, date) pairs once from earlier_claims and perform a single membership lookup for the current claim. A matching vendor and date is a duplicate under FIN-008.

---

## Question 3: Date comparison
The `expense_date` arrives as a string "YYYY-MM-DD". Should we:

**Options:**
A. Parse it once at the start of the function with `date.fromisoformat()`
B. Parse it only when needed for the FIN-003 check
C. Assume it's already a `date` object
D. Other (please describe)

**Recommended:** A — Parse it once at the start. The earlier claims come from the database with `expense_date` as strings too, so we parse those when building the duplicate set and when calculating the age.

[Answer]:
A — Parse expense_date once using date.fromisoformat(). Calculate the claim's age as the course date minus the expense date. The course date must come from APP_NOW through the supplied today argument, never from the computer's current clock. Exactly 30 days passes; 31 days or more fails and is refused under FIN-003. Keep decide_claim() pure and dependent only on its supplied arguments.

---

## Question 4: Checks list content
Each check should record `rule_id`, `name`, `checked`, and `passed`. What level of detail should `checked` contain?

**Options:**
A. Full details: "₹2,501 against the limit of ₹2,500 for grade 3"
B. Moderate: "2501 against limit 2500 for grade 3"
C. Minimal: "amount vs limit"
D. Other (please describe)

**Recommended:** B — Enough to understand what was compared and why it passed or failed, but plain numbers and text without formatting. The test `test_each_check_says_what_was_compared` only requires that `checked` is truthy (non-empty) and shows what was compared.

[Answer]:
A — Each check must contain rule_id, name, checked and passed. The checked field must explain what was compared in plain words, using whole rupee amounts with commas and the rupee symbol, as required by the official guide. For example, "₹1,200 against the grade 3 limit of ₹2,500". Date and duplicate checks must also clearly describe what was compared. Do not use vague descriptions or unformatted amounts.

---

## Question 5: Unknown or missing grade
If the grade is an empty string or not in the rule card's meal limits, the claim should:

**Options:**
A. Go to manager_review with FIN-001 marked as failed (no limit known)
B. Go to manager_review with FIN-001 marked as passed (not applicable)
C. Be refused
D. Other (please describe)

**Recommended:** A — The docstring says "anything not clearly fine goes to manager_review, never to approval: for example... a grade with no limit on the rule card." The test `test_no_known_limit_for_the_grade_goes_to_the_manager` confirms this. Mark FIN-001 as failed because we can't verify the amount is within the limit.

[Answer]:
A — A missing or unknown grade with no meal limit on the rule card must fail FIN-001 and go to manager_review, provided no refusal rule applies. Never approve a claim whose limit cannot be verified. A claim exactly at the meal limit passes FIN-001, while a claim even one rupee over the limit goes to manager_review, never to approval. For manager_review, decided_by must be an empty string.

---

## Question 6: Structure of the checks list
Should the three checks always appear in the list, or only the checks that were performed?

**Options:**
A. All three checks always appear, in order: FIN-001, FIN-003, FIN-008
B. Only the checks performed up to the first failure
C. Only failed checks
D. Other (please describe)

**Recommended:** A — The test `test_a_claim_that_passes_all_three_rules_is_approved` asserts that `[c["rule_id"] for c in result["checks"]] == ["FIN-001", "FIN-003", "FIN-008"]`, so all three must appear every time. This makes sense for an audit trail: you want to see what was checked, not just what failed.

[Answer]:
A — Always evaluate and record all three checks in the order FIN-001, FIN-003 and FIN-008, regardless of whether any individual check fails. Do not stop checking after the first failure. If a claim is both duplicate and late, refuse it under FIN-008. If all three checks pass, return approved with decided_by set to AUTO-001.

---

## Assumptions

1. **Vendor normalization:** "Extra spaces" means multiple consecutive spaces collapsed to one, and leading/trailing spaces stripped. "Ignoring capitals" means case-insensitive comparison (we'll uppercase both sides).

2. **Date parsing:** The `expense_date` in both `claim` and `earlier_claims` is a string in ISO format "YYYY-MM-DD". We'll use `date.fromisoformat()` to parse them.

3. **Age calculation:** "30 days passes, 31 fails" means the difference between `today` and `expense_date` must be at most 30 days. If the expense is on 2026-11-09 and today is 2026-12-09, that's exactly 30 days old and passes.

4. **Decision priority:** When all three checks pass, return "approved" with "AUTO-001". When a duplicate or late claim is detected, return "refused" with the rule ID. When a check fails but it's not a refusal case (over limit, no limit), return "manager_review" with an empty `decided_by`.

5. **Pure function:** `decide_claim()` has no side effects, makes no external calls, and depends only on its arguments. This makes it testable and trustworthy.
