"""The Gemini call (Module 1). The tracing and the error type are given; call_gemini() is yours to fill.

handler.py calls call_gemini(message_text, system_instruction) for every message, and shows the
reply and the token counts under the answer in the chat page.
"""

import logging
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from langsmith import traceable
from tenacity import retry, stop_after_attempt, wait_exponential

load_dotenv()  # the keys come from .env; never print them

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

MODEL_NAME = "gemini-3.5-flash-lite"


class GeminiAPIError(Exception):
    """Raised when Gemini still fails after the retries. handler.py turns it into a friendly reply."""


# Given: LangSmith records each call as an AI step, with its model, tokens and cost.
# It reads the token counts from the "usage_metadata" in the dict you return.
@traceable(run_type="llm", name="gemini_call",
           metadata={"ls_provider": "google_genai", "ls_model_name": MODEL_NAME})
def call_gemini(message_text: str, system_instruction: str) -> dict:
    """Ask Gemini one question and return its answer with the real token counts.

    Use genai.Client(api_key=os.getenv("GEMINI_API_KEY")) and client.models.generate_content(), with
    model=MODEL_NAME, contents=message_text and
    config=types.GenerateContentConfig(system_instruction=system_instruction).

    If a call fails, try again: at most 3 attempts in all, waiting a little longer each time
    (for example with tenacity: stop_after_attempt(3), wait_exponential(multiplier=1, min=1, max=4)).
    If all 3 attempts fail, raise GeminiAPIError with a short message.

    Return a dict with:
    - reply: the answer's text ("" if there is none);
    - usage_metadata: {"input_tokens", "output_tokens", "total_tokens"}, read from the response's
      usage_metadata (prompt_token_count, candidates_token_count, total_token_count);
    - duration: the seconds the call took, including any retries.
    """
    # Step 3: Start timer in outer function (never resets)
    start_time = time.perf_counter()
    
    # Step 1 & 2: Define retry helper with correct parameters
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=4),
        reraise=True
    )
    def _call_gemini_with_retry(message_text: str, system_instruction: str):
        """Internal helper that performs the API call with retry logic."""
        # Step 4: Create Gemini client
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        
        # Step 5: Call generate_content with required parameters
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=message_text,
            config=types.GenerateContentConfig(system_instruction=system_instruction)
        )
        
        # Step 6: Return response object
        return response
    
    # Step 7: Call helper with exception handling
    try:
        response = _call_gemini_with_retry(message_text, system_instruction)
    except Exception as e:
        raise GeminiAPIError("Gemini API unavailable after 3 attempts") from e
    
    # Step 8: Validate usage_metadata exists
    if not response.usage_metadata:
        raise GeminiAPIError("Missing token counts")
    
    # Step 9: Extract and validate token counts
    input_tokens = response.usage_metadata.prompt_token_count
    output_tokens = response.usage_metadata.candidates_token_count
    total_tokens = response.usage_metadata.total_token_count
    
    if input_tokens is None or output_tokens is None or total_tokens is None:
        raise GeminiAPIError("Missing token counts")
    
    # Step 10: Extract reply text
    reply = response.text or ""
    
    # Step 11: Calculate total duration
    duration = time.perf_counter() - start_time
    
    # Step 12: Return result dict
    return {
        "reply": reply,
        "usage_metadata": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens
        },
        "duration": duration
    }
