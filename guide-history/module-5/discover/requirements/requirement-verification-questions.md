# Requirements Verification Questions: Module 5

## Question 1: Signature algorithm digest size
The tests expect HMAC-SHA256 to produce a 64-character hexadecimal string. Should `sign()` return exactly 64 lowercase hex characters?

**Options:**
- A. Yes, use SHA256 and encode as lowercase hex (Recommended)
- B. Use SHA256 but allow uppercase hex
- C. Use a different hash algorithm
- D. Other (please describe)

**Recommendation:** A — The test checks for 64 hex characters, which is what SHA256's 32-byte digest becomes when hex-encoded. The test also checks all characters are in "0123456789abcdef", so lowercase is required.

[Answer]: A , Use HMAC-SHA256 and return exactly 64 lowercase hexadecimal characters.

---

## Question 2: Token validation strictness
When checking a token's form, should we validate that claim IDs match the pattern `EXP-\d+` (like EXP-0035), or just ensure the token has four dot-separated parts?

**Options:**
- A. Validate the claim ID pattern EXP-\d+ (Recommended)
- B. Accept any non-empty claim ID as long as the token has four parts
- C. Only check that the token has four parts total
- D. Other (please describe)

**Recommendation:** A — The docstring for `check_token()` says "claim IDs look like EXP-0035" and the test `test_a_badly_formed_token_is_refused` includes tokens that don't match the expected structure. Being strict here prevents accepting malformed tokens.

[Answer]: A , Validate the claim ID using the expected EXP- followed by digits format, following the exact contract in links.py.

---

## Question 3: Decision validation
Should `check_token()` validate that the decision is exactly "approve" or "reject", or accept any string in that position?

**Options:**
- A. Only accept "approve" or "reject" (Recommended)
- B. Accept any non-empty string as a decision
- C. Accept "approved" and "rejected" as alternatives
- D. Other (please describe)

**Recommendation:** A — The docstring says "the decision is approve or reject" (not "approved/rejected"), and `approvals.py` only creates these two values. Strict validation prevents accepting tokens with wrong decision values.

[Answer]: A, Accept only "approve" or "reject". Reject any other decision value.



---

## Question 4: Expiry timestamp validation
Should we validate that the expiry is a reasonable Unix timestamp (10 or fewer digits for dates through 2286), or accept any string of digits?

**Options:**
- A. Accept 1-12 digits, matching the TOKEN_PATTERN in approvals.py (Recommended)
- B. Accept any length of digits
- C. Validate it's a positive integer only
- D. Other (please describe)

**Recommendation:** A — The `TOKEN_PATTERN` in `approvals.py` uses `\d{1,12}`, so we should match that. This accepts timestamps from 1970 to year 2286 (12-digit timestamps).

[Answer]: A , Accept 1–12 digits for expiry, matching TOKEN_PATTERN in approvals.py. Also reject expired tokens when now >= expires_at.

---

## Question 5: Database error handling in record_decision
If `record_decision()` encounters a database error (like a constraint violation), should it raise the exception or return False?

**Options:**
- A. Raise the exception and let the caller handle it (Recommended)
- B. Return False for any error
- C. Log the error and return False
- D. Other (please describe)

**Recommendation:** A — The docstring doesn't mention error handling, and the tests don't check for it. The function's contract is simple: return True if the decision was recorded (row count = 1), False if it wasn't (row count = 0). Database errors should propagate so `approvals.py` can handle them in its transaction logic.

[Answer]:

A

Let database exceptions propagate. Return True only when the guarded UPDATE affects exactly one row, and False when it affects zero rows. Never commit inside record_decision().

I accept the five assumptions.

Additional mandatory requirements:

Use hmac.compare_digest() to verify signatures.

Use a single atomic UPDATE with WHERE status = 'manager_review' so only the first decision succeeds, including simultaneous clicks.

Never print or log the secret key.

Modify only links.py.

---

## Assumptions

1. **Character encoding:** All string inputs (payload, claim_id, decision) will be UTF-8 encodable, as specified in `sign()`'s docstring.

2. **Thread safety:** The "first click wins" logic only needs to handle concurrent transactions at the database level. SQLite's transaction isolation will prevent race conditions; the guarded UPDATE with the WHERE clause is sufficient.

3. **Key format:** The key passed to `sign()` and `make_token()` is always exactly 32 bytes, as shown in the test (`KEY = b"k" * 32`) and created by `approvals.py` (`secrets.token_bytes(32)`).

4. **No logging:** The functions in `links.py` should not log anything. Logging happens in `approvals.py`, which calls these functions.

5. **Token expiry boundary:** A token is expired when `now >= expires_at` (at or after), as stated in the `check_token()` docstring and confirmed by the test `test_an_expired_link_is_refused`.
