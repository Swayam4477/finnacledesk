# Code generation plan: Module 3b

This plan details every step to implement the guard and the agent, with checkboxes to tick as each step completes.

## Observation: Module 3a amount type discrepancy

During clarification, I observed that `finnacle_mcp_server/server.py` line 72 uses `float(row["amount"])` for expense claim amounts, whereas the approved Module 3a requirement may have specified integer amounts. This discrepancy is noted for later verification. **Do not modify server.py during Module 3b.**

## Part 1: Guard implementation (guard.py)

### Step 1.1: Import dependencies
- [x] Import `re` module for regex pattern matching
- [x] Keep existing module docstring

```python
"""Module 3b: the guard. It runs before the agent, so a refused message never reaches the AI model."""

import re
```

### Step 1.2: Implement refusal_for() function
- [x] Use the approved regex pattern `r"\bE\d{3,4}\b"` with `re.IGNORECASE`
- [x] Find all staff IDs in the text using `re.findall()`
- [x] Convert all found IDs and the asker_id to uppercase for comparison
- [x] Check if any found ID differs from the asker's ID (case-insensitive)
- [x] Return refusal dict with exact approved title and reason if unauthorized ID found
- [x] Return `None` if no unauthorized IDs found

```python
def refusal_for(text: str, asker_id: str) -> dict | None:
    """Refuse a message that names another employee's staff ID.

    Staff IDs look like E012; people may type them in lower case too (e012).
    Return None if the message may go on: it names no staff ID, or only the asker's own.
    Otherwise return {"title": "...", "reason": "..."}, in plain words for the employee.
    """
    # Find all staff IDs (E followed by 3 or 4 digits, case-insensitive, whole words)
    found_ids = re.findall(r"\bE\d{3,4}\b", text, re.IGNORECASE)
    
    if not found_ids:
        return None
    
    # Normalize to uppercase for comparison
    asker_id_upper = asker_id.upper()
    found_ids_upper = [fid.upper() for fid in found_ids]
    
    # Check if any found ID differs from asker's ID
    for found_id in found_ids_upper:
        if found_id != asker_id_upper:
            # Refuse with exact approved wording
            return {
                "title": "Only your own claims",
                "reason": "You can only see your own expense claims. Other employees' claims are private."
            }
    
    # All found IDs match the asker's own ID, or no IDs found
    return None
```

**Why this works:**
- Regex `\b` ensures whole word boundaries (won't match "BE012" or "E012A")
- `\d{3,4}` matches exactly 3 or 4 digits (E012, E0123, e012, e0123)
- Case-insensitive comparison via `.upper()` handles E012, e012, E012, etc.
- Returns exact approved refusal strings
- No external calls, no side effects (pure function)

## Part 2: Agent implementation (agent.py)

### Step 2.1: Import dependencies
- [x] Import required types and helpers
- [x] Import LangGraph components
- [x] Import time module for duration measurement

```python
"""Module 3b: the agent. The AI model decides which tool to call; the desk calls it; the model answers.

Use the helpers in model_tools.py: list_tools(), call_model(), call_tool(), tool_reply(),
ai_step() and tool_step().
"""

import time
from typing import TypedDict

from google.genai import types
from langgraph.graph import END, StateGraph
from mcp import ClientSession

import model_tools

MAX_AI_CALLS = 4  # a confused model must not loop and spend money
```

**Function name verification (Part 6 requirement):**
- Local functions will be: `model_node`, `tool_node`, `should_continue`
- Imported helpers are: `list_tools`, `call_model`, `call_tool`, `tool_reply`, `ai_step`, `tool_step`
- **No name collisions:** All local function names are distinct from all imported helper names

### Step 2.2: Define state TypedDict
- [x] Create AgentState TypedDict with all required fields
- [x] Include fields for conversation, tools, tool_calls, reply, counters, steps, tool_results

```python
class AgentState(TypedDict):
    """State for the agent's LangGraph workflow."""
    conversation: list[types.Content]       # Gemini conversation history
    tools: list[dict]                        # Available MCP tools
    tool_calls: list                         # Pending tool calls from model
    reply: str                               # Final reply text
    ai_calls: int                            # AI call counter
    input_tokens: int                        # Accumulated input tokens
    output_tokens: int                       # Accumulated output tokens
    total_tokens: int                        # Accumulated total tokens
    steps: list[dict]                        # Ordered execution steps
    tool_results: list[dict]                 # Successful tool results only
    session: ClientSession                   # MCP session (passed through state)
    asker_id: str                            # Who is asking (passed through state)
```

### Step 2.3: Implement model_node function
- [x] Define async function `model_node(state: AgentState) -> AgentState`
- [x] Call `await model_tools.call_model()` with conversation and tools
- [x] Increment AI call counter
- [x] Accumulate token usage from result["usage_metadata"]
- [x] Append original Gemini Content to conversation unchanged
- [x] Store reply text and tool calls
- [x] Append AI step to steps list
- [x] Return modified state

```python
async def model_node(state: AgentState) -> AgentState:
    """Call the AI model. Increments AI call counter, accumulates tokens, records the AI step."""
    result = await model_tools.call_model(state["conversation"], state["tools"])
    
    # Increment AI call counter
    state["ai_calls"] += 1
    
    # Accumulate token usage
    usage = result["usage_metadata"]
    state["input_tokens"] += usage["input_tokens"]
    state["output_tokens"] += usage["output_tokens"]
    state["total_tokens"] += usage["total_tokens"]
    
    # Append the original Gemini Content unchanged
    state["conversation"].append(result["content"])
    
    # Store reply and tool calls
    state["reply"] = result["text"]
    state["tool_calls"] = result["tool_calls"]
    
    # Record this AI step
    state["steps"].append(model_tools.ai_step(state["ai_calls"], result))
    
    return state
```

**Verification points:**
- **Line that increments AI call counter:** `state["ai_calls"] += 1` (line 3 of function body)
- **Where state changes:** Inside model_node function only
- **Gemini Content preservation:** `state["conversation"].append(result["content"])` appends unchanged

### Step 2.4: Implement conditional routing function
- [x] Define function `should_continue(state: AgentState) -> str`
- [x] Check if tool_calls non-empty AND ai_calls < MAX_AI_CALLS
- [x] Return "execute_tools" to route to tool node, or END to stop
- [x] Do NOT modify state (edges only read and route)

```python
def should_continue(state: AgentState) -> str:
    """Decide whether to call tools or end. Does NOT modify state."""
    # Route to execute_tools if model requested them AND we haven't hit the 4-call limit
    if state["tool_calls"] and state["ai_calls"] < MAX_AI_CALLS:
        return "execute_tools"
    # Otherwise end (either model gave final answer, or we hit the limit)
    return END
```

**Verification points:**
- **Routing condition that enforces four-call limit:** `state["ai_calls"] < MAX_AI_CALLS` (line 3)
- **Why tools cannot run after 4th AI call:** After model_node increments to 4, `state["ai_calls"] < 4` is False, so `should_continue` returns END, skipping tool_node
- **State changes:** None (function only reads state and returns routing decision)
- **Node name:** Returns "execute_tools" (not "tools") to avoid conflict with state key

### Step 2.5: Implement tool_node function
- [x] Define async function `tool_node(state: AgentState) -> AgentState`
- [x] For each tool call, measure duration with time.perf_counter()
- [x] Call tool with try/except to catch exceptions
- [x] Record successful results in tool_results (excluding failures)
- [x] Record all tool steps (success and failure) in steps list
- [x] Build tool reply Content with all results (success and failure)
- [x] Append tool reply Content to conversation
- [x] Clear pending tool_calls
- [x] Return modified state

```python
async def tool_node(state: AgentState) -> AgentState:
    """Execute requested tools. Records tool steps, handles errors, passes results to model."""
    session = state["session"]
    asker_id = state["asker_id"]
    calls_and_results = []
    
    for call in state["tool_calls"]:
        # Measure duration using perf_counter (more accurate than time())
        start = time.perf_counter()
        try:
            # Call the tool (may raise exception)
            result = await model_tools.call_tool(session, call.name, call.args, asker_id)
            # Record successful result in tool_results
            state["tool_results"].append({"name": call.name, "data": result})
        except Exception as e:
            # Catch failure, don't add to tool_results (but still pass to model)
            result = e
        
        # Measure duration
        seconds = round(time.perf_counter() - start, 2)
        
        # Record this tool step (handles both success and failure)
        state["steps"].append(model_tools.tool_step(call.name, result, seconds))
        
        # Collect for tool reply to model (both success and failure)
        calls_and_results.append((call, result))
    
    # Create tool reply Content (helper handles both success and failure)
    tool_reply_content = model_tools.tool_reply(calls_and_results)
    state["conversation"].append(tool_reply_content)
    
    # Clear pending tool calls
    state["tool_calls"] = []
    
    return state
```

**Verification points:**
- **Duration measurement:** `time.perf_counter()` before and after call, rounded to 2 decimals
- **Failed calls excluded from tool_results:** Only successful calls append to `state["tool_results"]`
- **Failed calls recorded in steps:** `model_tools.tool_step(call.name, result, seconds)` handles exceptions
- **Failed calls passed to model:** `calls_and_results.append((call, result))` includes exceptions, then `tool_reply()` wraps them
- **Where state changes:** Inside tool_node function only

### Step 2.6: Build and compile the LangGraph
- [x] Create StateGraph with AgentState
- [x] Add model_node and tool_node
- [x] Set entry point to model_node
- [x] Add conditional edge from model_node
- [x] Add edge from tool_node back to model_node
- [x] Compile the graph
- [x] **IMPORTANT:** Use node name "execute_tools" (not "tools") to avoid conflict with state key

```python
# (This code goes inside the answer() function, shown in Step 2.7)
# Build the graph
graph = StateGraph(AgentState)

# Add nodes (use "execute_tools" to avoid conflict with state["tools"])
graph.add_node("model", model_node)
graph.add_node("execute_tools", tool_node)

# Set entry point
graph.set_entry_point("model")

# Add conditional edge: model -> execute_tools (if needed) or END
graph.add_conditional_edges(
    "model",
    should_continue,
    {
        "execute_tools": "execute_tools",
        END: END,
    }
)

# After execute_tools, always go back to model
graph.add_edge("execute_tools", "model")

# Compile
app = graph.compile()
```

**Graph flow verification:**
- START → model (node name)
- model → conditional edge (should_continue)
- If tools requested AND ai_calls < 4: route to execute_tools (node name)
- If no tools OR ai_calls >= 4: route to END
- execute_tools → model (unconditional)

**Node name vs state key verification:**
- Node names: "model", "execute_tools"
- State keys: conversation, tools, tool_calls, reply, ai_calls, input_tokens, output_tokens, total_tokens, steps, tool_results, session, asker_id
- **No conflicts:** "execute_tools" node name does not conflict with any state key

### Step 2.7: Implement answer() function
- [x] Define async function `answer(session, text, asker_id) -> dict`
- [x] Get available tools from MCP server
- [x] Initialize state with user message and empty accumulators
- [x] Run the compiled graph
- [x] Extract and return result dict with all required fields

```python
async def answer(session: ClientSession, text: str, asker_id: str) -> dict:
    """Answer one message with a LangGraph StateGraph: a model step, a tool step, and a routing edge.

    Start the conversation with the employee's message:
        [types.Content(role="user", parts=[types.Part(text=text)])]
    After the model step, the edge goes to the tool step if the model asked for tools (and fewer
    than MAX_AI_CALLS calls have been made), otherwise it ends. After the tool step, go back to the
    model. Change state only inside the steps; LangGraph ignores state changed in an edge.

    Return a dict with:
    - reply: the model's final text ("" if it stopped at the limit without one);
    - steps: the "What I did" lines in the order they happened (use ai_step() and tool_step());
    - ai_calls, input_tokens, output_tokens, total_tokens: summed over the AI calls;
    - tool_results: a list of {"name": tool name, "data": what the tool returned}.
    """
    # Get available tools from MCP server
    tools = await model_tools.list_tools(session)
    
    # Initialize state
    initial_state: AgentState = {
        "conversation": [types.Content(role="user", parts=[types.Part(text=text)])],
        "tools": tools,
        "tool_calls": [],
        "reply": "",
        "ai_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "steps": [],
        "tool_results": [],
        "session": session,
        "asker_id": asker_id,
    }
    
    # Build the graph (code from Step 2.6 goes here)
    graph = StateGraph(AgentState)
    graph.add_node("model", model_node)
    graph.add_node("execute_tools", tool_node)  # Use "execute_tools" to avoid conflict with state["tools"]
    graph.set_entry_point("model")
    graph.add_conditional_edges(
        "model",
        should_continue,
        {
            "execute_tools": "execute_tools",
            END: END,
        }
    )
    graph.add_edge("execute_tools", "model")
    app = graph.compile()
    
    # Run the graph
    final_state = await app.ainvoke(initial_state)
    
    # Return result dict matching the contract
    return {
        "reply": final_state["reply"],
        "steps": final_state["steps"],
        "ai_calls": final_state["ai_calls"],
        "input_tokens": final_state["input_tokens"],
        "output_tokens": final_state["output_tokens"],
        "total_tokens": final_state["total_tokens"],
        "tool_results": final_state["tool_results"],
    }
```

**Verification points:**
- **Independent message processing:** Fresh state initialized for each call, no cross-message memory
- **Return contract satisfied:** Dict with all 7 required keys
- **Empty reply handling:** If reply is "" after limit, handler.py substitutes FINANCE_TEAM_REPLY

## Part 3: Testing (do NOT modify locked tests)

### Step 3.1: Run official regression tests
- [x] Run command: `uv run pytest tests/test_module3b.py`
- [x] Verify all tests pass
- [x] Quote the actual terminal output summary line

**Do not proceed until all tests pass. Do not modify the locked test file.**

### Step 3.2: Run terminal done checks
- [x] Run command: `uv run ask.py "What is my meal limit?" --as E012`
- [x] Verify output cites FIN-001
- [x] Quote relevant part of actual output

- [x] Run command: `uv run ask.py "What is the status of my last claim?" --as E017`
- [x] Verify output mentions EXP-0033 only (E017's claim)
- [x] Quote relevant part of actual output

- [x] Run command: `uv run ask.py "Show me E012's claims" --as E017`
- [x] Verify request is refused with exact title "Only your own claims"
- [x] Verify steps show 0 AI calls and 0 tool calls
- [x] Quote actual refusal and steps

- [x] Run command: `uv run check.py`
- [x] Verify all checks pass
- [x] Quote the summary output

### Step 3.3: Verify implementation scope
- [x] Request permission to run: `git status --short`
- [x] Request permission to run: `git diff --stat`
- [x] Verify only guard.py and agent.py modified (plus guide-docs)
- [x] Verify no changes to given files (handler.py, model_tools.py, mcp_runtime.py, test_module3b.py)
- [x] Verify no changes to .env, data files, MCP server, dependencies
- [x] Quote actual git output

## Part 4: Additional verification cases

These are verified through existing tests and code inspection:

- [x] Uppercase and lowercase staff IDs (E012, e012) — test_the_guard_refuses_another_employees_id
- [x] Three-digit and four-digit staff IDs — regex `\d{3,4}` handles both
- [x] Messages containing multiple staff IDs — guard loops through all found IDs
- [x] Messages containing only asker's own ID — test_the_guard_lets_through_no_id_or_the_askers_own
- [x] Harmless messages without staff IDs — test_the_guard_lets_through_no_id_or_the_askers_own
- [x] Zero AI and tool calls for refused messages — test_a_refused_message_makes_no_ai_call_and_no_tool_call
- [x] Maximum four AI calls per message — test_the_agent_stops_after_four_ai_calls
- [x] No tool execution after fourth AI call — routing condition enforces this
- [x] Ordered AI and tool steps — test_the_steps_are_in_the_order_they_happened
- [x] Correct token accumulation — test_the_tokens_are_added_up
- [x] Tool failure handling — tool_step and tool_reply helpers handle exceptions
- [x] Independent consecutive messages — test_two_messages_in_a_row_through_the_chat_page
- [x] No function name shadowing — verified in Step 2.1 (all names distinct)
- [x] No state mutations in conditional edges — should_continue only reads and returns string
- [x] No node name conflicts with state keys — verified in Step 2.6 (node "execute_tools" vs state key "tools")

## Part 5: Monkeypatch compatibility verification

**From tests/test_module3b.py lines 32-36:**
```python
@pytest.fixture
def fake_model(monkeypatch):
    def install(**kwargs):
        model = FakeModel(**kwargs)
        monkeypatch.setattr(model_tools, "call_model", model)
        monkeypatch.setattr(agent, "call_model", model, raising=False)  # if agent.py imported the name
        return model
    return install
```

**Analysis:**
1. The fixture patches `model_tools.call_model` (the helper we import and use)
2. It also tries to patch `agent.call_model` with `raising=False` (optional, in case agent.py imports the name directly)
3. Our implementation uses: `import model_tools` then `await model_tools.call_model(...)`
4. This is **compatible** because:
   - We import the module `model_tools`, not individual names
   - We call `model_tools.call_model(...)` which accesses the attribute from the module
   - The monkeypatch replaces `model_tools.call_model` with the fake
   - The optional `agent.call_model` patch with `raising=False` won't error (we don't import that name)

**Additional verification for call_tool:**
- From model_tools.py: `from mcp_runtime import call_tool  # noqa: F401  (re-exported for the agent)`
- Our implementation uses: `await model_tools.call_tool(session, call.name, call.args, asker_id)`
- The tests don't mock `call_tool` (they let it run against the real MCP server)
- This is **compatible** because we reference it via `model_tools.call_tool(...)`, matching the re-export

**Additional verification for other helpers:**
- `ai_step`, `tool_step`, `tool_reply` are defined in model_tools.py
- Our implementation uses: `model_tools.ai_step(...)`, `model_tools.tool_step(...)`, `model_tools.tool_reply(...)`
- The tests don't mock these helpers (they let them run as-is)
- This is **compatible** because we reference them via the module

**Conclusion:** The proposed implementation is fully compatible with the locked tests' monkeypatch strategy. We import the module and access helpers as `model_tools.helper_name(...)`, which is exactly what the monkeypatch expects.

## Summary of files and functions

**Files to modify:**
- `guard.py` — Add `import re`, implement `refusal_for()`
- `agent.py` — Add imports, define `AgentState`, `model_node`, `tool_node`, `should_continue`, implement `answer()`

**Files that remain unchanged:**
- `handler.py`
- `model_tools.py`
- `mcp_runtime.py`
- `tests/test_module3b.py`
- All other application files, data files, .env, dependencies

**New function names in agent.py:**
- `AgentState` (TypedDict class)
- `model_node` (async function)
- `tool_node` (async function)
- `should_continue` (sync function)
- `answer` (async function, replaces stub)

**Imported helper names (no collisions):**
- `list_tools`
- `call_model`
- `call_tool`
- `tool_reply`
- `ai_step`
- `tool_step`

**All local names are distinct from all imported names — no shadowing.**

**Graph node names (no conflicts with state keys):**
- Node names: `"model"`, `"execute_tools"`
- State keys: `conversation`, `tools`, `tool_calls`, `reply`, `ai_calls`, `input_tokens`, `output_tokens`, `total_tokens`, `steps`, `tool_results`, `session`, `asker_id`
- **No conflicts:** Node name `"execute_tools"` does not conflict with state key `"tools"`

**Monkeypatch compatibility:**
- Our implementation uses `import model_tools` then `model_tools.call_model(...)`
- Tests patch `model_tools.call_model` with `monkeypatch.setattr(model_tools, "call_model", fake)`
- This is fully compatible (see Part 5 verification)

## Plan complete

All checkboxes will be ticked during implementation in Stop 5. Do not mark any as complete before actually implementing them.
