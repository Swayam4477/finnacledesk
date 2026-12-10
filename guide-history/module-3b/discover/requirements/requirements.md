# Requirements: Module 3b

## Goal

Add an AI agent to FinnacleDesk that uses a small loop: the AI model decides which tool to call, the desk calls it, and the model answers from the tool's result. The agent enforces two guardrails in code (not just prompts, because code cannot be talked out of a rule):

1. A question naming another employee's staff ID is refused before any AI call, so nothing about it reaches the model.
2. The agent stops after 4 AI calls for one message, so a confused model can't loop and spend money.

## Functional requirements

### FR1: Guard detects staff IDs in messages

The guard runs before any AI call or tool call. The guard function `refusal_for(text, asker_id)` searches the message text for staff IDs using the pattern `r"\bE\d{3,4}\b"` with case-insensitive matching. A staff ID is the letter E followed immediately by 3 or 4 digits as a whole word (for example E012, e012, E0123, e0123). Both E012 and e012 are detected.

If the message contains one or more staff IDs, the guard compares each detected ID to the asker's own ID (case-insensitive). If any detected ID differs from the asker's ID, the guard returns a refusal dict with the exact title "Only your own claims" and the exact reason "You can only see your own expense claims. Other employees' claims are private." The refusal does not repeat the other employee's ID.

Messages containing only the asker's own ID or no staff ID are allowed: the guard returns None and the message proceeds to the agent.

**Test:** `test_the_guard_refuses_another_employees_id` checks "Show me E012's claims" from E017 is refused; `test_the_guard_lets_through_no_id_or_the_askers_own` checks "What is my last claim?" and "Show me E017's claims" from E017 pass through.

### FR2: Refused messages make no AI call and no tool call

When the guard returns a refusal, `handler.py` stops immediately and returns the refusal to the user. The agent is never called, so no AI call and no tool call happen.

**Test:** `test_a_refused_message_makes_no_ai_call_and_no_tool_call` sends "Show me E012's claims" from E017, checks the response is a refusal with no AI step and no tool step.

### FR3: Agent runs a model-tool loop with LangGraph

The agent function `answer(session, text, asker_id)` builds a LangGraph `StateGraph` with:
- A model step (node) that calls the AI model with the conversation and available tools
- A tool step (node) that calls the requested MCP tools
- A conditional edge after the model step that routes to the tool step if tools were requested and fewer than 4 AI calls have been made, otherwise ends
- An edge from the tool step back to the model step

The state tracks the conversation (list of Gemini Content objects), tools, pending tool calls, reply text, AI call counter, token counters, ordered steps, and tool results. Each message is processed independently without conversation memory from previous messages.

All state changes happen inside graph nodes. The model step increments the AI call counter, appends the model's Content to the conversation unchanged, and stores the reply text and tool calls. The tool step calls each requested tool, records the results, appends the tool reply Content to the conversation, and adds tool steps to the ordered list. Conditional edges only read state and choose the next node; they do not modify state.

**Test:** `test_the_agent_calls_the_tool_then_answers` checks the agent calls the model, then the tool, then the model again, returning the reply and 2 AI calls.

### FR4: Agent stops after 4 AI calls

The maximum number of AI calls per message is 4. The conditional edge checks `ai_calls < MAX_AI_CALLS` (where MAX_AI_CALLS is 4). After the 4th AI call, even if the model requests more tools, the edge routes to END. No tools are executed after the fourth AI call. The agent returns whatever reply text the model provided (may be empty; empty replies at the call limit are handled by the existing `handler.py` fallback which substitutes `FINANCE_TEAM_REPLY`).

**Test:** `test_the_agent_stops_after_four_ai_calls` gives the model 100 tool turns and checks the agent makes at most 4 AI calls.

### FR5: Steps are returned in order

AI calls and tool calls are recorded in chronological order. The agent's return dict includes a `steps` list with entries in the order they happened: each AI call and each tool call. Each AI step uses `ai_step(number, result)` and each tool step uses `tool_step(name, result, seconds)` from `model_tools.py`.

**Test:** `test_the_steps_are_in_the_order_they_happened` checks the steps are `["ai", "tool", "ai"]` for a one-turn tool loop.

### FR6: Token usage is accumulated

Token usage is accumulated across AI calls. The agent sums `input_tokens`, `output_tokens`, and `total_tokens` across all AI calls and returns them in the dict.

**Test:** `test_the_tokens_are_added_up` checks that two AI calls with 100 input / 20 output each sum to 200 input / 40 output / 240 total.

### FR7: Tool errors are passed to the model

Tool failures are passed back to the model using the existing helpers. If a tool call raises an exception, the tool step catches it and passes it to `tool_reply()`, which wraps it as `{"error": str(exception)}`. The model receives the error and can respond appropriately (for example "I couldn't get your claims"). The agent continues enforcing the 4-call limit.

**Test:** No locked test covers this, but the design uses the existing `tool_reply()` helper that already handles exceptions.

## Guardrails (what must never happen, enforced in code)

### G1: Another employee's data is never sent to the AI model

The guard runs before the agent. If the message names another employee's staff ID, the request is refused immediately and the agent is not called. This boundary is enforced by checking staff IDs in code using a regex, not by relying on a prompt instruction that the model might ignore.

**How enforced:** `handler.py` calls `guard.refusal_for()` before `agent.answer()` and returns early if a refusal is returned.

**Test:** Success criterion 4 checks "Show me E012's claims" from E017 is refused with no AI step and no tool step in the response.

### G2: The agent never makes more than 4 AI calls for one message

The conditional edge reads `ai_calls` from state and routes to END when `ai_calls >= MAX_AI_CALLS`. Even if a confused model keeps requesting tools, the loop stops after the 4th call. This protects against runaway costs.

**How enforced:** The conditional edge checks `ai_calls < MAX_AI_CALLS` after incrementing the counter in the model step.

**Test:** `test_the_agent_stops_after_four_ai_calls` gives the model 100 tool turns and checks it stops at 4 AI calls.

## How requirements will be tested

Each requirement maps to one or more locked tests in `tests/test_module3b.py`. The success criteria also include manual checks:

1. `uv run pytest tests/test_module3b.py` must pass all tests
2. `uv run ask.py "What is my meal limit?" --as E012` must cite FIN-001 from the handbook
3. `uv run ask.py "What is the status of my last claim?" --as E017` must mention EXP-0033 (E017's claim) only
4. `uv run ask.py "Show me E012's claims" --as E017` must be refused with no AI step and no tool step
5. `uv run check.py` must pass every line
