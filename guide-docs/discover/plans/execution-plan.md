# Execution Plan - Module 1: The Gemini Call

## Overview
This module implements the `call_gemini()` function body in `gemini_client.py`. The function will call Google's Gemini API with retry logic and return the response with accurate token counts.

## Files to Change

### 1. `gemini_client.py`
**What changes:** Fill the body of `call_gemini(message_text, system_instruction)` function (currently raises `NotImplementedError`).

**Why:** This is the only deliverable for Module 1. The function needs to:
- Create a Gemini client with the API key from environment
- Call `generate_content()` with the model, message, and system instruction
- Apply retry logic using tenacity's `@retry` decorator
- Extract token counts from the response's `usage_metadata`
- Measure total duration including retries
- Return a dict with `reply`, `usage_metadata`, and `duration`

**What stays unchanged:** 
- The imports (all required libraries are already imported)
- `MODEL_NAME` constant
- `GeminiAPIError` class
- The `@traceable` decorator line above the function
- The function signature

## Work Order

### Unit 1: Implement `call_gemini()`
1. Add the `@retry` decorator with exponential backoff configuration
2. Implement the function body:
   - Measure start time
   - Create Gemini client with API key
   - Call `generate_content()` with the required parameters
   - Validate that `usage_metadata` exists
   - Extract token counts from the response
   - Calculate duration
   - Return the formatted dict
3. Add error handling for missing token counts

## Tests to Run

### During development:
- `uv run pytest tests/test_module1.py -v` — Run all unit tests to verify correctness

### Final verification (all must pass):
1. `uv run pytest tests/test_module1.py` — All 7 tests pass (live test skipped)
2. `uv run ask.py "What is FinnacleDesk?" --as E012` — Live API call returns reply with token counts > 0
3. `uv run check.py` — All 7 integration checks pass
4. `curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"message":"Hello","employee_id":"E012","history":[],"image":null,"image_mime":null}'` — Chat endpoint returns reply with usage field (requires `uv run uvicorn main:app` in separate terminal)

## What We Will NOT Do

- ❌ Change any given files (`handler.py`, `main.py`, `ask.py`, `check.py`, `ui/`, `pyproject.toml`)
- ❌ Modify the locked test file `tests/test_module1.py`
- ❌ Add logging statements that might expose the API key
- ❌ Implement conversation history (that's Module 3)
- ❌ Add image support (not in scope for Module 1)
- ❌ Modify the `@traceable` decorator or its parameters
- ❌ Change library versions in `pyproject.toml`
- ❌ Create additional helper functions (the implementation fits in one function)

## Scope Boundaries

**In scope:**
- One function: `call_gemini()` body only
- Retry logic with tenacity
- Token count extraction
- Duration measurement
- Error handling for API failures and missing metadata

**Out of scope:**
- Conversation history handling (Module 3)
- Streaming responses (using synchronous `generate_content()`)
- Custom retry strategies beyond the specified exponential backoff
- Additional error types or custom exceptions
- Performance optimizations or caching
