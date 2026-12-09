# Code Generation Plan - Module 1: The Gemini Call

## Implementation Strategy

This plan uses a **two-function structure** to correctly measure duration across all retry attempts:

1. **Outer function** (`call_gemini`): Preserves the public API, starts the timer once, handles final exception conversion, and calculates total duration
2. **Inner helper** (`_call_gemini_with_retry`): Decorated with `@retry`, performs the actual API call and response processing

This separation ensures the timer starts exactly once before the first attempt and is never reset during retries.

## Implementation Steps

### Step 1: Create the internal retry helper function
- [x] Define `_call_gemini_with_retry(message_text, system_instruction)` as a nested function inside `call_gemini()`
- [x] This helper will contain the actual Gemini API call logic
- [x] Decorate it with `@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=4), reraise=True)`

**Why:** Separating the retry logic into a helper function allows the outer function to maintain a single timer across all attempts. The `@retry` decorator will retry this helper up to 3 times total (the initial attempt plus 2 retries). The retry waits are: 1 second after the first failure, 2 seconds after the second failure. There is no wait after the third failure since the exception is raised. The `reraise=True` parameter ensures that after 3 failures, the original exception propagates rather than Tenacity's `RetryError`.

### Step 2: Configure retry parameters correctly
- [x] Use `stop_after_attempt(3)` — allows exactly 3 total attempts (initial + 2 retries)
- [x] Use `wait_exponential(multiplier=1, min=1, max=4)` — waits 1 second after first failure, 2 seconds after second failure
- [x] Use `reraise=True` — prevents `RetryError` wrapper, allowing clean exception handling

**Why:** These parameters match the requirements: exactly 3 attempts, exponential backoff starting at 1 second, and clean exception propagation. The wait times are: attempt 1 → (wait 1s) → attempt 2 → (wait 2s) → attempt 3 → (no wait, raise exception).

### Step 3: Start the timer in the outer function
- [x] At the very beginning of `call_gemini()`, capture `start_time = time.perf_counter()`
- [x] Place this BEFORE any try blocks or function calls
- [x] This ensures the timer starts exactly once per invocation

**Why:** `time.perf_counter()` provides reliable elapsed-time measurement with higher resolution than `time.time()`. Starting it in the outer function ensures it's initialized once and measures the total wall-clock time including all retry attempts, waits, and processing.

### Step 4: Implement the helper function body - Create Gemini client
- [x] Inside `_call_gemini_with_retry()`: `client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))`
- [x] Do not log or print the API key

**Why:** This creates the authenticated client. The API key comes from the environment (loaded by `load_dotenv()` at module level). Keeping this inside the helper means it's recreated on each retry attempt.

### Step 5: Implement the helper function body - Call generate_content
- [x] Call `response = client.models.generate_content(...)`
- [x] Pass `model=MODEL_NAME` (the given constant "gemini-3.5-flash-lite")
- [x] Pass `contents=message_text` (the user's question)
- [x] Pass `config=types.GenerateContentConfig(system_instruction=system_instruction)` (the desk's persona)

**Why:** This is the actual Gemini API call following the required format. Any exception raised here will trigger Tenacity's retry mechanism.

### Step 6: Implement the helper function body - Return the response object
- [x] At the end of `_call_gemini_with_retry()`, return the response object
- [x] Do NOT extract token counts or reply text in the helper
- [x] Let any API exceptions propagate naturally for retry handling

**Why:** The helper's job is only to get a valid response from Gemini. Token extraction and validation happen in the outer function after all retries succeed, to avoid duplicating that logic.

### Step 7: Call the helper from the outer function with exception handling
- [x] In the outer function, wrap the helper call in a try-except block:
  ```python
  try:
      response = _call_gemini_with_retry(message_text, system_instruction)
  except Exception as e:
      raise GeminiAPIError("Gemini API unavailable after 3 attempts") from e
  ```
- [x] Use exception chaining (`from e`) to preserve the original error

**Why:** After Tenacity exhausts all 3 attempts (with `reraise=True`), the original exception reaches this except block. We convert it to `GeminiAPIError` with a brief, user-friendly message while preserving the original exception for debugging. The `from e` chain ensures `handler.py` receives a `GeminiAPIError` (not `RetryError`) and can apply its friendly error message.

### Step 8: Validate usage_metadata outside the retry helper
- [x] After the try-except block, check `if not response.usage_metadata:`
- [x] If missing, raise `GeminiAPIError("Missing token counts")`
- [x] This validation happens AFTER all retries complete successfully

**Why:** Missing metadata is likely a contract violation, not a transient error, so we validate it outside the retry mechanism. This ensures we fail fast if Gemini returns a structurally invalid response. This check is done after retries to avoid unnecessary retry attempts for a non-retryable error.

### Step 9: Extract and validate token counts
- [x] Read `input_tokens = response.usage_metadata.prompt_token_count`
- [x] Read `output_tokens = response.usage_metadata.candidates_token_count`
- [x] Read `total_tokens = response.usage_metadata.total_token_count`
- [x] Check that each field is not `None` (zero is valid; `None` or missing attribute is not)
- [x] If any required field is `None` or missing, raise `GeminiAPIError("Missing token counts")`
- [x] Build the dict: `{"input_tokens": input_tokens, "output_tokens": output_tokens, "total_tokens": total_tokens}`

**Why:** Token counts must come directly from Gemini's response, never estimated or fabricated. LangSmith uses these values to calculate cost. Zero is a valid token count (e.g., empty prompt or response), but `None` or missing fields indicate invalid metadata. We validate after extracting to ensure all three required fields are present.

### Step 10: Extract the reply text
- [x] Get `reply = response.text` (the actual answer from Gemini)
- [x] Allow empty string as a valid response (do not check or transform)
- [x] If `response.text` is `None`, convert it to empty string: `reply = response.text or ""`

**Why:** The docstring explicitly allows `""` as a valid reply. Gemini might return no text for certain prompts. The `or ""` handles the case where Gemini returns `None` instead of an empty string, ensuring we always return a string as per the contract.

### Step 11: Calculate total duration
- [x] Compute `duration = time.perf_counter() - start_time`
- [x] This gives elapsed seconds as a float
- [x] This calculation happens AFTER successful response processing

**Why:** Duration measures the total wall-clock time from the timer start (before any attempts) to this point, including all API attempts, retry waits, and response processing. This shows the actual time the user waited.

### Step 12: Return the result dict
- [x] Return exactly this structure:
  ```python
  {
      "reply": reply,
      "usage_metadata": {
          "input_tokens": input_tokens,
          "output_tokens": output_tokens,
          "total_tokens": total_tokens
      },
      "duration": duration
  }
  ```

**Why:** This is the exact contract that `handler.py` expects and that LangSmith's `@traceable` decorator reads for token tracking and cost calculation. Any deviation breaks the integration.

## Implementation Notes

### Where the code goes
- Replace only the `raise NotImplementedError(...)` line in the `call_gemini()` function body
- Keep the existing `@traceable` decorator unchanged
- Keep all imports, constants, and other module contents unchanged

### Function structure
The implementation uses this structure:

```python
@traceable(...)  # existing, unchanged
def call_gemini(message_text: str, system_instruction: str) -> dict:
    """Existing docstring unchanged"""
    
    # Step 3: Start timer in outer function (never resets)
    start_time = time.perf_counter()
    
    # Step 1: Define retry helper (decorated, will be retried up to 3 times)
    @retry(stop=stop_after_attempt(3), 
           wait=wait_exponential(multiplier=1, min=1, max=4), 
           reraise=True)
    def _call_gemini_with_retry(message_text: str, system_instruction: str):
        # Steps 4-6: API call logic
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=message_text,
            config=types.GenerateContentConfig(system_instruction=system_instruction)
        )
        return response
    
    # Step 7: Call helper with exception handling
    try:
        response = _call_gemini_with_retry(message_text, system_instruction)
    except Exception as e:
        raise GeminiAPIError("Gemini API unavailable after 3 attempts") from e
    
    # Steps 8-9: Validate and extract token counts (outside retry)
    if not response.usage_metadata:
        raise GeminiAPIError("Missing token counts")
    
    input_tokens = response.usage_metadata.prompt_token_count
    output_tokens = response.usage_metadata.candidates_token_count
    total_tokens = response.usage_metadata.total_token_count
    
    if input_tokens is None or output_tokens is None or total_tokens is None:
        raise GeminiAPIError("Missing token counts")
    
    # Step 10: Extract reply
    reply = response.text or ""
    
    # Step 11: Calculate duration
    duration = time.perf_counter() - start_time
    
    # Step 12: Return result
    return {
        "reply": reply,
        "usage_metadata": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens
        },
        "duration": duration
    }
```

### Error handling flow
1. The retry helper attempts the API call
2. If it raises an exception, Tenacity waits (1s after 1st failure, 2s after 2nd failure) and retries
3. After 3 total attempts fail, Tenacity re-raises the original exception (due to `reraise=True`)
4. The outer function's except block catches it and raises `GeminiAPIError("Gemini API unavailable after 3 attempts") from e`
5. `handler.py` catches `GeminiAPIError` and shows its friendly message to the user
6. Tenacity's `RetryError` never reaches `handler.py` because of `reraise=True`

### Token count validation
- Validation happens AFTER the retry helper succeeds, outside the retry mechanism
- We check that `usage_metadata` exists (not `None`)
- We check that each of the three required fields (`prompt_token_count`, `candidates_token_count`, `total_token_count`) is not `None`
- Zero is a valid token count and must be accepted
- Missing fields or `None` values trigger `GeminiAPIError("Missing token counts")`
- We never estimate, calculate, or fabricate token counts

### Duration measurement
- Timer starts in the outer function before any API attempts using `time.perf_counter()`
- Timer is never reset during retries because it's in the outer function scope
- Duration includes: all API call attempts + all retry waits + response processing time
- Duration is calculated only after successful response processing
- If all retries fail, no duration is returned (the exception is raised instead)

### Response handling
- Empty string (`""`) is a valid reply as per the docstring
- If `response.text` is `None`, we convert it to `""` using `reply = response.text or ""`
- No other response transformations are applied

## Testing and Verification Plan

### Unit Test Coverage (using `tests/test_module1.py`)

Each test uses a fake Gemini client to control behavior without requiring a real API key.

#### Test 1: Successful first attempt
**Scenario:** API succeeds on first attempt  
**Expected:**
- Helper is called once
- Response is returned with correct reply, token counts, and duration
- Duration is a positive float

**Verification:** `test_it_returns_the_answer`, `test_it_reports_how_long_the_call_took`

#### Test 2: First attempt fails, second succeeds
**Scenario:** First call raises exception, second call succeeds  
**Expected:**
- Helper is called twice (initial attempt + 1 retry)
- 1-second wait occurs between attempts
- Final response is returned successfully
- Duration includes both attempts and the wait

**Verification:** `test_a_failure_is_retried`

#### Test 3: First two attempts fail, third succeeds
**Scenario:** First two calls raise exceptions, third succeeds  
**Expected:**
- Helper is called three times
- Waits: 1 second after 1st failure, 2 seconds after 2nd failure
- Final response is returned successfully
- Duration includes all three attempts and both waits

**Verification:** Covered implicitly by retry mechanism; can add explicit test in separate file if needed

#### Test 4: All three attempts fail
**Scenario:** All three calls raise exceptions  
**Expected:**
- Helper is called exactly three times (not four)
- `GeminiAPIError` is raised with message "Gemini API unavailable after 3 attempts"
- Original exception is chained (accessible via `__cause__`)
- Tenacity's `RetryError` is NOT raised
- Duration is not calculated (exception raised before that point)

**Verification:** `test_it_gives_up_after_three_attempts`

#### Test 5: Token counts are extracted correctly
**Scenario:** Successful API response with token metadata  
**Expected:**
- `input_tokens` = `response.usage_metadata.prompt_token_count`
- `output_tokens` = `response.usage_metadata.candidates_token_count`
- `total_tokens` = `response.usage_metadata.total_token_count`
- Values match exactly (never estimated or calculated)

**Verification:** `test_it_returns_the_real_token_counts`

#### Test 6: Missing usage_metadata
**Scenario:** Response has `usage_metadata = None`  
**Expected:**
- `GeminiAPIError("Missing token counts")` is raised
- No retry occurs (this is a contract violation, not transient)

**Verification:** Needs explicit test; can add to separate test file

#### Test 7: Individual token count is None
**Scenario:** `usage_metadata` exists but one field is `None`  
**Expected:**
- `GeminiAPIError("Missing token counts")` is raised
- Validation catches the missing field

**Verification:** Needs explicit test; can add to separate test file

#### Test 8: Zero token counts are accepted
**Scenario:** Response has valid `usage_metadata` with zero values  
**Expected:**
- Zero counts are accepted as valid
- Response is returned normally with `{"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}`

**Verification:** Needs explicit test; can add to separate test file

#### Test 9: Empty response string
**Scenario:** `response.text = ""`  
**Expected:**
- Reply is returned as empty string
- No error is raised

**Verification:** Covered by allowing empty strings in existing tests

#### Test 10: None response text
**Scenario:** `response.text = None`  
**Expected:**
- Reply is converted to empty string using `or ""`
- Response is returned normally with `"reply": ""`

**Verification:** Needs explicit test; can add to separate test file

#### Test 11: Correct API parameters
**Scenario:** Verify the API is called with correct parameters  
**Expected:**
- `model=MODEL_NAME` ("gemini-3.5-flash-lite")
- `contents=message_text` (the user's question)
- `config.system_instruction=system_instruction` (the desk's persona)

**Verification:** `test_it_sends_the_question_and_the_instruction`

#### Test 12: Return dictionary structure
**Scenario:** Verify the exact return structure  
**Expected:**
- Three top-level keys: `"reply"`, `"usage_metadata"`, `"duration"`
- `usage_metadata` is a dict with three keys: `"input_tokens"`, `"output_tokens"`, `"total_tokens"`
- All token values are integers (or zero)
- Duration is a float

**Verification:** Covered across multiple existing tests

### Integration Tests

#### Live API Test
**Command:** `uv run ask.py "What is FinnacleDesk?" --as E012`  
**Expected:**
- Real Gemini API is called successfully
- JSON response includes `"usage"` field
- All token counts are greater than 0
- Reply is non-empty string
- Duration is positive float

#### Full System Check
**Command:** `uv run check.py`  
**Expected:**
- All 7 checks PASS
- Gemini API test succeeds
- LangSmith tracing is functional
- Handler integration works correctly

#### Chat Endpoint Test
**Setup:** `uv run uvicorn main:app` (in separate terminal)  
**Command:** `curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"message":"Hello","employee_id":"E012","history":[],"image":null,"image_mime":null}'`  
**Expected:**
- 200 response status
- JSON includes `"reply"`, `"steps"`, `"usage"` fields
- Usage includes token counts

### LangSmith Tracing Verification
**Check:**
- `@traceable` decorator remains unchanged
- LangSmith receives token counts from the `usage_metadata` dict in the return value
- Cost calculation is accurate based on real token counts
- No manual cost calculation is performed in the code

**Verification:** Visual inspection of LangSmith dashboard after running tests

### Security Verification
**Command:** `git diff --cached --name-only | xargs grep -lsE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_"`  
**Expected:** No output (no API keys in staged files)

### Timing Verification (using controlled test)
To verify duration includes all retries and waits, create a test with mock delays:
- Mock first API call to fail after 0.1s
- Mock second API call to succeed after 0.1s
- Expected duration: ≥ (0.1s + 1s wait + 0.1s) = 1.2s
- Verifies that the 1-second retry wait is included in total duration
