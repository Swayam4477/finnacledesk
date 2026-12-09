# Requirements - Module 1: The Gemini Call

## Goal
Implement `call_gemini(message_text, system_instruction)` to send questions to Google's Gemini API and return the answer with accurate token counts and timing. The function must retry transient failures and report when the API is unavailable.

## Functional Requirements

### FR1: Call Gemini API
`call_gemini()` must create a Gemini client using the API key from the environment and call `generate_content()` with:
- `model=MODEL_NAME` (the given constant "gemini-3.5-flash-lite")
- `contents=message_text` (the user's question)
- `config=types.GenerateContentConfig(system_instruction=system_instruction)` (the desk's persona)

**Test:** The locked test `test_it_sends_the_question_and_the_instruction` verifies the model, contents, and config are passed correctly.

### FR2: Return answer with real token counts
The function must return a dict containing:
- `reply`: the response text (string, empty if Gemini returns no text)
- `usage_metadata`: a dict with `input_tokens`, `output_tokens`, `total_tokens` read from the response's `usage_metadata.prompt_token_count`, `usage_metadata.candidates_token_count`, `usage_metadata.total_token_count`
- `duration`: the total seconds elapsed (float), including any retries

Token counts must come from Gemini's response, never estimated or invented. If `usage_metadata` is missing or incomplete, raise `GeminiAPIError("Missing token counts")`.

**Test:** `test_it_returns_the_real_token_counts` checks that the returned counts match the response object. `test_it_reports_how_long_the_call_took` checks that duration is a non-negative number.

### FR3: Retry transient failures
If the API call raises any exception, retry up to 3 attempts total with exponential backoff: wait 1 second before the 2nd attempt, 2 seconds before the 3rd. Use tenacity's `@retry` decorator with `stop_after_attempt(3)` and `wait_exponential(multiplier=1, min=1, max=4)`.

After 3 failed attempts, raise `GeminiAPIError("Gemini API unavailable after 3 attempts")`.

**Test:** `test_a_failure_is_retried` verifies that one failure triggers a second attempt. `test_it_gives_up_after_three_attempts` verifies that 3 failures raise `GeminiAPIError` and that exactly 3 attempts are made.

### FR4: Measure total duration
The `duration` field must reflect the wall-clock time from the start of the first attempt to receiving the final response, including all retry waits.

**Test:** `test_it_reports_how_long_the_call_took` verifies the duration is returned.

## Guardrails

### GR1: API key security
The API key is read from `os.getenv("GEMINI_API_KEY")` only. The key must never be printed to stdout/stderr, written to any file, or logged.

**Enforcement:** No logging statements in `call_gemini()`. The key is passed directly to `genai.Client()` without intermediate storage.

**Test:** Manual check at Finish stage: `git diff --cached --name-only | xargs grep -lsE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_"` finds no keys in staged files.

### GR2: Preserve observability
The `@traceable` decorator must remain unchanged so LangSmith receives token counts and calculates cost.

**Enforcement:** Do not modify or remove the `@traceable` line.

**Test:** `uv run check.py` includes a LangSmith tracing check.

### GR3: No changes to given files
Only `gemini_client.py` may be modified (specifically the body of `call_gemini()`). The locked test file `tests/test_module1.py` and the given files (`handler.py`, `main.py`, `ask.py`, `check.py`, `ui/`, `pyproject.toml`) must not change.

**Enforcement:** Code review before commit.

**Test:** `git diff --name-only` should show only `gemini_client.py` and new guide-docs files.

## How Requirements Will Be Tested

1. **Unit tests:** `uv run pytest tests/test_module1.py` runs 7 tests with a fake Gemini client. All must pass (the 8th test marked `@pytest.mark.live` is skipped).

2. **Live API test:** `uv run ask.py "What is FinnacleDesk?" --as E012` calls the real Gemini API and prints JSON output. The `usage` field must show `input_tokens`, `output_tokens`, and `total_tokens` all greater than 0.

3. **Integration check:** `uv run check.py` runs 7 checks including calling `call_gemini()` with the real API and verifying the handler returns a reply. All checks must PASS.

4. **Key safety check:** At Finish stage, grep staged files for key patterns. Must find nothing.
