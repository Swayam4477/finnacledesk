# Requirements: Module 5 — Signed Links and "First Click Wins"

## Goal

The manager decides claims by opening an Approve or Reject link and pressing Confirm. Each link is cryptographically signed so it can't be forged or altered. Only the first decision counts: if the manager clicks Approve twice, or Approve then Reject, the second click changes nothing, even if both arrive at the same moment.

## Functional Requirements

### FR1: Sign a payload with HMAC-SHA256
`sign(payload, key)` returns the HMAC-SHA256 signature of the payload (UTF-8 encoded) using the given key, as exactly 64 lowercase hexadecimal characters.

**Test:** The locked test `test_the_signature_is_hmac_sha256_in_hex` checks that `sign("EXP-0035.approve.1800172800", KEY)` returns the expected 64-character hex string, that different inputs produce different signatures, and that all characters are in "0123456789abcdef".

### FR2: Make a signed token
`make_token(claim_id, decision, expires_at, key)` returns a token in the form `claim_id.decision.expires_at.signature`, where the signature is the result of `sign()` over the first three parts joined by dots.

**Test:** The locked test `test_a_good_link_works` creates a token and checks that it starts with "EXP-0035.approve." and has exactly three dots (four parts).

### FR3: Validate a token's signature and expiry
`check_token(token, key, now)` validates the token and returns a tuple `(outcome, claim_id, decision)`:

- **outcome** is "ok" if the token is well-formed, the signature is correct, and it hasn't expired
- **outcome** is "invalid" if the token has the wrong form (claim ID not matching `EXP-\d+`, decision not "approve" or "reject", expiry not 1-12 digits, signature not 64 hex chars) or the signature doesn't match
- **outcome** is "expired" if the form and signature are correct but `now >= expires_at`
- For "invalid", return empty strings for `claim_id` and `decision`

Signatures must be compared with `hmac.compare_digest()`, never with `==`, so the time taken doesn't reveal how many characters matched (this prevents timing attacks).

**Test:** The locked tests check that a good token returns "ok", that changing any character or using a different key returns "invalid", that a badly formed token returns "invalid", and that an expired token (where `now >= expires_at`) returns "expired".

### FR4: Record a decision only if the claim is still waiting
`record_decision(conn, claim_id, new_status)` records the manager's decision by updating the claim's status to `new_status` and setting `decided_by` to "manager", but only if the claim's status is still "manager_review". It returns True if this click was first (row count = 1), False if someone already decided (row count = 0).

This must be a single guarded UPDATE: `UPDATE claims SET status = ?, decided_by = ? WHERE claim_id = ? AND status = 'manager_review'`. The WHERE clause prevents a second click from changing anything. The function does not commit; `approvals.py` runs it inside its own transaction.

**Test:** The locked tests check that the first click records the decision and returns True, that a second click with a different decision changes nothing and returns False, and that a claim not in "manager_review" status is never changed.

## Guardrails

### G1: Links cannot be forged or altered
Every token carries an HMAC-SHA256 signature made with a secret key that only the desk holds. Changing a single character in the claim ID, decision, expiry, or signature makes the token invalid.

**Enforcement:** `check_token()` recalculates the signature for the first three parts of the token and compares it with `hmac.compare_digest()`. If they don't match, the outcome is "invalid".

**Test:** `test_a_changed_letter_is_refused` and `test_a_link_signed_with_another_key_is_refused` confirm that altered or wrongly-signed tokens are rejected.

### G2: Only the first decision counts
If the manager clicks Approve twice, or Approve and then Reject, the second click changes nothing, even if both arrive at the same moment.

**Enforcement:** `record_decision()` uses a single guarded UPDATE whose WHERE clause includes `status = 'manager_review'`. Two concurrent transactions cannot both update the same row: one commits first, changing the status to "approved" or "rejected", so the second transaction's WHERE clause finds no matching row and updates zero rows.

**Test:** `test_a_second_click_changes_nothing` confirms that the second call to `record_decision()` returns False and leaves the status unchanged.

### G3: The secret key never leaves the system
The signing key in `data/approval.key` is never printed, logged, or committed to version control.

**Enforcement:** The functions in `links.py` receive the key as a parameter and use it only for signing or verification. They don't print or log it. The key file is already in `.gitignore`.

**Test:** Manual inspection at Finish: `git diff --cached --name-only | xargs grep -lsE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_"` finds nothing, and `git check-ignore data/approval.key` confirms it's ignored.

## What We Will Not Do

- Change any file other than `links.py`
- Add logging to `links.py` (logging happens in `approvals.py`)
- Modify the locked test file `tests/test_module5.py`
- Handle database errors inside `record_decision()` (errors propagate to the caller)
