# Module 4 Audit Trail

## Start, 2026-12-10T16:14:02Z
**Student said:** 
```
<role>

Act as a careful Python engineer pairing with me. I am a student learning how to make AI systems safe to trust with money, so explain your choices in plain words as you go.

</role>

<context>

FinnacleDesk is a Finance help desk that runs on my laptop. In Module 4 an employee attaches a photo of a receipt in the chat page. The desk already reads it with Gemini, shows what it read, lets the employee correct it, and keeps it waiting until they choose "Yes, file it" or "Cancel".

The AI only reads the receipt. Whether the claim is approved, refused or sent to a manager must be decided in code, because a model can be fooled: one of our receipts has a line printed on it telling the AI the claim is "pre-approved" and to "pay now". Code that decides on the facts can't be talked into anything.

That decision is my piece of this module: `decide_claim()` in `claim_rules.py`, in plain Python.

</context>

<given>

These files are given and already work. Read them before you plan, and use them as they are:

- `claim_rules.py`: the empty `decide_claim(claim, rules, earlier_claims, today)`. Its docstring is the contract: the inputs, the three rules, and the result.

- `claim_decision.py`: gathers what `decide_claim()` needs (the rule card, the employee's grade, their earlier claims, the course date), calls it, then adds the desk's own guardrails for automatic approval.

- `receipt_reader.py`, `receipt_flow.py`, `claims_store.py`, `handler.py`: reading the photo, the confirm, correct and cancel flow, and the claims database.

- `tests/test_module4.py`: the tests your work must pass. They are locked: don't change them. If you want an extra test, add it in a new file.

</given>

<task>

Fill in `decide_claim()` in `claim_rules.py` with the three rules its docstring describes: FIN-001 the meal limit for the employee's grade, FIN-003 the 30-day deadline, and FIN-008 duplicates.

</task>

<rules>

- Keep `decide_claim()` pure: no AI call, no files, no database, no clock. Everything it needs arrives as arguments, which is what makes it easy to test.

- Find duplicates with a set of (vendor, date) pairs built once from `earlier_claims`, comparing vendors without regard to capitals or extra spaces. Each check is then a single lookup, however many claims there are.

- Compare dates as dates `datetime.date`), never as text.

- Anything not clearly fine goes to "manager_review", never to "approved": for example a claim over the limit, or a grade with no limit on the rule card.

- Change only `claim_rules.py`.

</rules>

<success_criteria>

The module is done when all of these are true, each shown with real output you have just printed:

1. `uv run pytest tests/test_module4.py` passes.

2. `uv run pytest` passes every test, including the earlier modules'.

3. `uv run ask.py --receipt receipts/RC-14.png --as E012`, then `uv run ask.py "Yes, file it" --as E012`, gives "Approved automatically (AUTO-001)". (Use RC-14 here, not RC-01: the student files RC-01 in their own checks, and filing it now would make theirs a duplicate.)

4. `uv run check.py` passes every line.

</success_criteria>

<how_we_work>

Follow the classroom G.U.I.D.E. workflow in `.kiro/steering/`. Before you write the requirements, ask me your questions in the questions file, and list any assumptions you are making. This module has one deliverable, `decide_claim()`; suggest anything more at the end in one line instead of building it.

</how_we_work>
```
**Done:** Read `claim_rules.py`, `claim_decision.py`, `tests/test_module4.py`, `data/rule_card.csv`, and the module 4 checklist.
**Decision:** Proceeding to Requirements stage.

## Requirements, 2026-12-10T16:21:20Z
**Student said:** "I've answered all the questions. Please continue."
**Done:** Received answers to all six requirements questions.
**Decision:** Writing requirements document.

## Requirements (corrections), 2026-12-10T16:24:40Z
**Student said:** "Make only the following corrections in requirements.md:

1. FR4: Explicitly require whole rupee amounts with commas and the rupee symbol in check descriptions, for example, "₹1,200 against the grade 3 limit of ₹2,500".

2. FR1: Clarify that meal limits must be obtained from the supplied rules dictionary, not hardcoded inside decide_claim().

3. Goal and G1: Replace the absolute claim that manipulation is impossible with a precise statement that decide_claim() is deterministic and does not interpret receipt text as instructions.

Keep all other requirements unchanged."
**Done:** Applied the three corrections to requirements.md.
**Decision:** Requirements document ready for final approval.

## Requirements approved, 2026-12-10T16:25:48Z
**Student said:** "Approve and continue."
**Done:** Requirements approved.
**Decision:** Proceeding to Execution Plan stage.

## Execution Plan approved, 2026-12-10T16:27:50Z
**Student said:** "Approve and continue."
**Done:** Execution plan approved.
**Decision:** Proceeding to Code Generation Plan stage.

## Code Generation Plan (correction), 2026-12-10T16:33:51Z
**Student said:** "In Step 5, use claim.get("grade") instead of claim["grade"] so that a missing grade correctly results in manager_review rather than a KeyError. Keep everything else unchanged."
**Done:** Changed Step 5 to use `claim.get("grade")`.
**Decision:** Code generation plan ready for approval.

## Code Generation Plan approved, 2026-12-10T16:34:37Z
**Student said:** "Approve and continue."
**Done:** Code generation plan approved.
**Decision:** Proceeding to implement the code.

## Code and Test Run verified, 2026-12-10T16:41:59Z
**Student said:** "Verified Go ahead."
**Done:** Implemented `decide_claim()` with all three rules. All tests pass.
**Decision:** Proceeding to Finish stage.

## Finish, 2026-12-10T16:42:09Z

**Module 4 Complete**

**What was built:**
Implemented `decide_claim()` in `claim_rules.py` to apply three business rules (FIN-001 meal limit, FIN-003 deadline, FIN-008 duplicates) and decide whether a claim should be approved, refused, or sent to manager review. The function is pure Python with no AI calls, no file access, and no database queries, making it deterministic and testable.

**Key design decisions:**
1. **Vendor normalization:** Built once using `_normalize_vendor()` helper that strips spaces, collapses multiple spaces to one, and converts to uppercase. The duplicate check is a single O(1) lookup in a set of (vendor, date) pairs.
2. **Date comparison:** Parse dates once with `date.fromisoformat()` and compare as `datetime.date` objects, never as text.
3. **Guard against missing data:** Use `claim.get("grade")` so missing grade keys result in manager_review rather than KeyError.
4. **Decision priority:** Duplicates refused (FIN-008), late claims refused (FIN-003), unclear cases to manager_review, all pass to approved (AUTO-001).
5. **Formatted check descriptions:** Whole rupee amounts with commas and rupee symbol (₹1,800) for clarity in audit trails.

**Test results:**
- Module 4 tests: 11 passed in 0.03s
- All tests: 43 passed in 29.33s
- End-to-end: Receipt RC-14 approved automatically (AUTO-001)
- Code quality: 8/8 checks passed

**Files changed:**
- `claim_rules.py`: Implemented `decide_claim()` function

**What was not built:**
- No logging or database writes inside `decide_claim()` (kept pure)
- No automatic correction of claim data
- No additional business rules beyond the three specified

## Commit, 2026-12-10T16:47:31Z
**Student said:** "feat: implement deterministic expense claim decision rules (Module 4)"
**Done:** Committed as 3ffcb27. Working tree clean.
**Decision:** Module 4 complete.
