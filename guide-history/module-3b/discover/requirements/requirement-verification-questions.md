# Requirements verification questions: Module 3b

## 1. Staff ID detection pattern

The guard must detect staff IDs like E012 or e012. Should it also catch variations like "E 012" (with space) or "employee E012"?

**Options:**
- A. Only match the exact pattern `E012` or `e012` (letter E followed immediately by exactly 3 digits), no spaces or extra words
- B. Match with optional spaces like `E 012` as well
- C. Match the ID anywhere in context like "employee E012's claims"
- D. Other (please describe)

**Recommendation:** A (exact pattern only), because the tests show "Show me E012's claims" and "show me e012's claims", which are exact patterns, and catching more variations adds complexity that the module doesn't require.

[Answer]: D. Other.

A staff ID is the letter E, in uppercase or lowercase, followed immediately by three or four digits, as a whole word.

Use the regular expression r"\bE\d{3,4}\b" with case-insensitive matching.

Both E012 and e012 must be detected. Four-digit staff IDs must also be detected. Do not match partial IDs embedded inside other words or IDs containing spaces.

Compare detected staff IDs with the asker's own ID case-insensitively. If the message contains multiple staff IDs, refuse the request if any one of them differs from the asker's own ID.

The guard must run before any AI call or tool call. Harmless messages and messages mentioning only the asker's own ID must not be refused.

---

## 2. Refusal message tone

When refusing a request about another employee's data, what should the title and reason say?

**Options:**
- A. Direct and clear: "Access denied" / "You can only view your own claims and expense data"
- B. Polite but firm: "Cannot show other employee data" / "For privacy reasons, I can only show your own expense information"
- C. Brief policy reference: "Data privacy rule" / "Company policy allows access to your own data only"
- D. Other (please describe)

**Recommendation:** B (polite but firm), because FinnacleDesk is a help desk that serves employees, so a respectful tone fits better than a terse "access denied", while still being clear about the boundary.

[Answer]: D. Other.

Use the following exact refusal title and reason:

Title: Only your own claims

Reason: You can only see your own expense claims. Other employees' claims are private.

Do not change the wording or repeat the other employee's ID in the refusal.

The refusal must be returned before any AI call or tool call is made. If no unauthorized staff ID is detected, return None.

---

## 3. Agent loop limit behavior

After the 4th AI call, if the model asks for more tools, what should the agent return?

**Options:**
- A. Return whatever reply text the model has given so far (may be empty)
- B. Add a fallback message like "I couldn't complete the answer" if the reply is empty
- C. Return an error or refusal step indicating the limit was reached
- D. Other (please describe)

**Recommendation:** A (return as-is), because the success criteria say `result["ai_calls"] <= 4` and the test checks that `model.calls <= 4`, implying a clean stop. The empty reply is handled by `handler.py` which substitutes `FINANCE_TEAM_REPLY` when the reply is empty.

[Answer]: A. Return whatever reply text is available when the fourth AI call completes, even if it is empty.

The agent must stop after a maximum of four AI calls for each message. If the fourth AI call requests additional tools, do not execute those tools and do not make another AI call.

Do not introduce a separate fallback message inside the agent. The existing handler.py already handles an empty reply by substituting the Finance team response.

The model step must increment the AI call counter in the state, and the conditional edge immediately after the model step must read that counter to decide whether to continue or end.

---

## 4. LangGraph state structure

What fields should the agent's state TypedDict hold?

**Options:**
- A. Only: `conversation` (list of Content), `tools` (list of tool dicts), `reply` (str), `ai_calls` (int)
- B. Add: `steps`, `tool_results`, `input_tokens`, `output_tokens`, `total_tokens` to track everything the return dict needs
- C. Minimal state in the graph, build the return dict from the state at the end
- D. Other (please describe)

**Recommendation:** B (track everything in state), because LangGraph nodes can only change state, so all the data that goes into the return dict must be accumulated in state fields. The steps list must grow in order, tokens must sum up, and tool results must be collected.

[Answer]: B. Track everything required by answer() in the LangGraph state.

The state should maintain the conversation, available tools, pending tool calls, reply, AI call counter, token counters, ordered steps and tool results, along with any other fields required by the existing return contract.

Each AI call and each executed tool call must be recorded in the order in which they occur. Token usage must be accumulated across the AI calls.

Append the original Gemini Content objects returned by call_model() to the conversation unchanged.

All state changes must happen inside the graph nodes. Conditional edges must only read state and decide where to route next.

Each invocation of answer() must be independent. Do not introduce conversation memory from previous messages, as it is outside the scope of Module 3b.

---

## 5. Routing edge logic

After a model step, when should the edge route to the tool step versus END?

**Options:**
- A. Route to tool step if `tool_calls` is non-empty AND `ai_calls < MAX_AI_CALLS`; otherwise END
- B. Route to tool step only if `tool_calls` is non-empty (ignore the ai_calls limit in routing, enforce it in the model step instead)
- C. Route to tool step if `tool_calls` is non-empty AND `ai_calls <= MAX_AI_CALLS`; otherwise END
- D. Other (please describe)

**Recommendation:** A (non-empty tool_calls AND ai_calls < MAX_AI_CALLS), because after the 4th call, even if the model asks for tools, the agent must stop. The condition `ai_calls < MAX_AI_CALLS` means after incrementing to 4, the next iteration won't happen.

[Answer]: A. Route to the tool step only if tool_calls is non-empty and ai_calls is strictly less than MAX_AI_CALLS, where MAX_AI_CALLS = 4.

The model step must increment the AI call counter in the state after each AI call and store the model's reply and requested tool calls.

The conditional edge immediately after the model step must only read the state and decide:

- If the model requested tools and fewer than four AI calls have been made, route to the tool step.
- Otherwise, route to END.

After the tool step completes, always return to the model step.

Do not execute additional tools after the fourth AI call. Do not modify the state, set the reply or increment counters inside conditional edges. All state updates must happen inside nodes.

---

## 6. Tool error handling

If a tool call fails (raises an exception), should the agent:

**Options:**
- A. Let the exception propagate, failing the whole request
- B. Catch the exception, record it in the tool result, and pass it back to the model as an error message so the model can respond
- C. Catch the exception and return a generic error reply immediately
- D. Other (please describe)

**Recommendation:** B (catch and pass to model), because `tool_reply()` in `model_tools.py` already handles exceptions: it turns them into `{"error": str(result)}` in the function response, so the model sees the error and can say "I couldn't get your claims" or similar. The test fixture `FakeModel` doesn't test failures, but robust behavior is better.

[Answer]: B. Catch the tool exception, record the failed tool call and pass the failure back to the model.

Use the existing tool_reply() and tool_step() helpers from model_tools.py, which already support failed tool calls.

Record the failed tool call in the ordered steps and preserve the tool result as required by the existing return contract.

Allow the model to respond appropriately to the tool failure while continuing to enforce the maximum limit of four AI calls.

Do not modify model_tools.py, introduce a separate error-handling framework or add unnecessary retry mechanisms.

---

## Assumptions

1. The MCP server's tools (`search_handbook` and `get_my_expense_claims`) are already working from Module 2 and 3a.
2. The staff ID pattern is exactly one letter E (case-insensitive) followed immediately by 3 digits, as shown in `employees.csv` and the test cases.
3. The asker_id passed to `guard.refusal_for()` and `agent.answer()` is always a valid employee ID (the handler checks this before calling them).
4. The model's Content objects from `call_model()` must be appended to the conversation unchanged, as the instructions in `model_tools.py` state.
5. The agent does not need conversation memory from previous messages; each call to `answer()` is independent.
6. LangGraph 1.2.16 uses `StateGraph` with `add_node()`, `add_edge()`, `add_conditional_edges()`, and `.compile()` to build the graph.
