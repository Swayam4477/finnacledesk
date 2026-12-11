# Code Generation Plan: Module 5 — Signed Links and "First Click Wins"

## Steps

### Step 1: Import required modules
- [x] Add imports at the top of `links.py`: `import hmac`, `import hashlib`, and `import re`

### Step 2: Implement sign()
- [x] Remove the `raise NotImplementedError` line
- [x] Encode the payload string as UTF-8 bytes: `payload.encode("utf-8")`
- [x] Create an HMAC object using `hmac.new(key, payload_bytes, hashlib.sha256)`
- [x] Return the hexadecimal digest: `hmac_obj.hexdigest()`

### Step 3: Implement make_token()
- [x] Remove the `raise NotImplementedError` line
- [x] Construct the payload by joining the three parts with dots: `payload = f"{claim_id}.{decision}.{expires_at}"`
- [x] Call `sign(payload, key)` to get the signature
- [x] Return the token: `f"{payload}.{signature}"`

### Step 4: Implement check_token() — parse and validate structure
- [x] Remove the `raise NotImplementedError` line
- [x] Split the token on dots: `parts = token.split(".")`
- [x] Check if there are exactly 4 parts; if not, return `("invalid", "", "")`
- [x] Extract the four parts: `claim_id, decision, expiry_str, provided_sig = parts`

### Step 5: Implement check_token() — validate each field
- [x] Validate claim_id matches pattern `EXP-\d+` using `re.fullmatch(r"EXP-\d+", claim_id)`
- [x] Validate decision is "approve" or "reject"
- [x] Validate expiry_str matches pattern `\d{1,12}` using `re.fullmatch(r"\d{1,12}", expiry_str)`
- [x] Validate provided_sig matches pattern `[0-9a-f]{64}` using `re.fullmatch(r"[0-9a-f]{64}", provided_sig)`
- [x] If any validation fails, return `("invalid", "", "")`

### Step 6: Implement check_token() — verify signature
- [x] Reconstruct the payload: `payload = f"{claim_id}.{decision}.{expiry_str}"`
- [x] Compute the expected signature: `expected_sig = sign(payload, key)`
- [x] Compare signatures using `hmac.compare_digest(expected_sig, provided_sig)`
- [x] If they don't match, return `("invalid", "", "")`

### Step 7: Implement check_token() — check expiry
- [x] Convert expiry_str to int: `expires_at = int(expiry_str)`
- [x] Check if `now >= expires_at`
- [x] If expired, return `("expired", claim_id, decision)`
- [x] Otherwise return `("ok", claim_id, decision)`

### Step 8: Implement record_decision()
- [x] Remove the `raise NotImplementedError` line
- [x] Execute the guarded UPDATE: `cursor = conn.execute("UPDATE claims SET status = ?, decided_by = ? WHERE claim_id = ? AND status = 'manager_review'", (new_status, "manager", claim_id))`
- [x] Get the row count: `rowcount = cursor.rowcount`
- [x] Return `True` if `rowcount == 1`, else return `False`

### Step 9: Run the locked tests
- [x] Run `uv run pytest tests/test_module5.py -v` and confirm all tests pass

### Step 10: Run all tests and checks
- [x] Run `uv run pytest` and confirm all tests pass
- [x] Run `uv run check.py` and confirm all checks pass
- [x] Run `uv run approvals.py list` and confirm a waiting claim appears with links
- [x] Run `uv run approvals.py decide "<approve link>"` twice and confirm first prints "Decision recorded: approved", second prints "Decision already recorded"

## Notes

- Use `hmac.compare_digest()` for signature comparison (Step 6) to prevent timing attacks
- The WHERE clause in the UPDATE (Step 8) ensures "first click wins" by checking `status = 'manager_review'`
- Do not commit in `record_decision()` — the caller manages the transaction
