# Execution Plan: Module 5 — Signed Links and "First Click Wins"

## Files to Change

### 1. `links.py` (modify)
Fill in the four functions with their implementations:

1. **`sign(payload, key)`** — Use Python's `hmac` and `hashlib` modules to compute HMAC-SHA256 of the payload (encoded as UTF-8) with the given key, then return the digest as 64 lowercase hexadecimal characters using `.hexdigest()`.

2. **`make_token(claim_id, decision, expires_at, key)`** — Construct the payload by joining the first three parts with dots: `f"{claim_id}.{decision}.{expires_at}"`. Call `sign()` on this payload with the key, then return the payload with the signature appended: `f"{payload}.{signature}"`.

3. **`check_token(token, key, now)`** — Parse the token by splitting on dots. Validate that it has exactly four parts, that the claim ID matches the pattern `EXP-\d+`, that the decision is "approve" or "reject", that the expiry is 1-12 digits, and that the signature is 64 hex characters. Reconstruct the payload from the first three parts, compute its signature with `sign()`, and compare it with the token's signature using `hmac.compare_digest()`. If anything is invalid, return `("invalid", "", "")`. If valid but `now >= expires_at`, return `("expired", claim_id, decision)`. Otherwise return `("ok", claim_id, decision)`.

4. **`record_decision(conn, claim_id, new_status)`** — Execute a single guarded UPDATE: `UPDATE claims SET status = ?, decided_by = ? WHERE claim_id = ? AND status = 'manager_review'` with parameters `(new_status, "manager", claim_id)`. Get the cursor's `rowcount`. Return `True` if `rowcount == 1`, `False` otherwise. Do not commit.

## Tests

Run the locked tests in `tests/test_module5.py` to verify each function:
- `test_the_signature_is_hmac_sha256_in_hex` — checks `sign()`
- `test_a_good_link_works` — checks `make_token()` and `check_token()` with a valid token
- `test_a_changed_letter_is_refused` — checks `check_token()` rejects altered tokens
- `test_a_link_signed_with_another_key_is_refused` — checks signature verification
- `test_a_badly_formed_token_is_refused` — checks form validation
- `test_an_expired_link_is_refused` — checks expiry logic
- `test_the_first_click_records_the_decision` — checks `record_decision()` returns True and updates the row
- `test_a_second_click_changes_nothing` — checks `record_decision()` returns False on a second call
- `test_a_claim_that_is_not_waiting_is_never_changed` — checks the WHERE clause guards correctly

Also run:
- `uv run pytest` to confirm earlier modules' tests still pass
- `uv run approvals.py list` to see a waiting claim with links
- `uv run approvals.py decide "<link>"` to test the full workflow
- `uv run check.py` for code quality checks

## What We Will Not Do

- We will not change `approvals.py`, `approval_pages.py`, or `tests/test_module5.py` (all given and locked)
- We will not add any other files
- We will not add logging, printing, or commits to `links.py`
- We will not handle database errors inside `record_decision()` — they propagate to the caller

## Unit of Work

This is one small unit: four pure functions in one file, tested by the locked test suite. All four functions work together to provide the signed link and "first click wins" functionality.
