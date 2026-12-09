# Requirement Verification Questions - Module 1

## Question 1: Retry behavior
When Gemini returns an error (like 503 "model overloaded"), how should the retry waits work?

**Options:**
- A) Wait 1 second, then 2 seconds, then 4 seconds (exponential: 2^0, 2^1, 2^2)
- B) Wait 1 second, then 2 seconds (stop after 2 attempts total)
- C) Wait 1 second between each retry (fixed interval)
- D) Other (please describe)

**Recommended:** A — Exponential backoff gives the model time to recover and matches the rules (tenacity's `wait_exponential(multiplier=1, min=1, max=4)` produces waits of 1s, 2s, 4s).

**Why:** Exponential backoff is the standard pattern for API retries. It's gentle on overloaded services and matches what the rules specify.

[Answer]:
A

## Question 2: Empty response handling
If Gemini returns a response with no text (empty string), what should `call_gemini()` return?

**Options:**
- A) Return `{"reply": "", "usage_metadata": {...}, "duration": ...}` (empty string is valid)
- B) Retry the call, treating it as a failure
- C) Raise GeminiAPIError("No response text")
- D) Other (please describe)

**Recommended:** A — An empty reply is a valid response. The handler or UI can decide how to present it.

**Why:** The docstring says `reply: the answer's text ("" if there is none)`, explicitly allowing empty strings. Gemini might legitimately return nothing for some prompts.

[Answer]:

A
## Question 3: Duration measurement
Should `duration` include the time spent on retries, or only the final successful call?

**Options:**
- A) Include all retry time (total time from first attempt to final response)
- B) Only the final successful call's time
- C) Average of all attempts
- D) Other (please describe)

**Recommended:** A — Total time including retries shows the employee how long they actually waited.

**Why:** The docstring says "the seconds the call took, including any retries." This is what matters to the user experience.

[Answer]:
A

## Question 4: Error message detail
When all 3 attempts fail, what should the GeminiAPIError message say?

**Options:**
- A) "Gemini API unavailable after 3 attempts"
- B) Include the last error details: "Gemini API unavailable after 3 attempts: 503 The model is overloaded"
- C) Just "API Error"
- D) Other (please describe)

**Recommended:** A — Brief and clear. The handler turns it into a friendly message anyway.

**Why:** The rules say "raise GeminiAPIError with a short message." The handler already has a generic user-facing message, so we don't need to expose technical details.

[Answer]:
A

## Question 5: Which exceptions should trigger retry?
Should we retry all exceptions, or only specific ones?

**Options:**
- A) Retry all exceptions (network errors, 503s, timeouts, etc.)
- B) Only retry on specific status codes (503, 429, 500)
- C) Only retry RuntimeError
- D) Other (please describe)

**Recommended:** A — Retry all exceptions. Transient failures can appear in many forms.

**Why:** The tests show RuntimeError as the failure type, but real API calls can fail in various ways (network, timeout, rate limit). Retrying all exceptions is safer and simpler.

[Answer]:
A

## Question 6: Token count validation
If Gemini's response is missing token counts (usage_metadata is None or incomplete), what should we do?

**Options:**
- A) Return zeros: `{"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}`
- B) Raise GeminiAPIError("Missing token counts")
- C) Estimate based on text length
- D) Other (please describe)

**Recommended:** B — Token counts are required for cost tracking. Missing counts means something is wrong.

**Why:** The rules say "never estimate or invent them: LangSmith's cost comes from these numbers." If Gemini doesn't provide counts, we should fail rather than lie.

[Answer]:
B

---

## Assumptions

1. **API key validation:** We assume `.env` contains a valid `GEMINI_API_KEY`. If it's missing or invalid, the genai.Client will raise an exception.

2. **Response structure:** We assume Gemini's response object always has a `.text` attribute (even if empty) and a `.usage_metadata` object with the three token count fields.

3. **Model availability:** We assume `MODEL_NAME = "gemini-3.5-flash-lite"` is a valid model identifier. If it changes, only the constant needs updating.

4. **No streaming:** We're using `generate_content()` which returns the full response at once, not streaming.

5. **Single message:** Module 1 handles one message at a time (no conversation history), as confirmed by `handler.py` which passes only `message_text`.

Please fill in your answers in the `[Answer]:` lines above, then let me know when you're ready to proceed.
