# Execution plan: Module 3b

## Files to modify

### Implementation files (will be changed)
1. **guard.py** — Implement `refusal_for(text, asker_id)`
2. **agent.py** — Implement `answer(session, text, asker_id)` using LangGraph StateGraph

### Optional additions
3. **(Optional)** New test file if additional testing is needed beyond the locked tests

## Files that must remain unchanged (given files)

These files are provided and work correctly. They must not be modified:
- `handler.py` — Already calls guard then agent, adds citations
- `model_tools.py` — Provides all helpers: `list_tools()`, `call_model()`, `call_tool()`, `tool_reply()`, `ai_step()`, `tool_step()`
- `mcp_runtime.py` — Manages MCP connections and event loops
- `tests/test_module3b.py` — Locked regression tests

Other files that must not be changed:
- MCP server tools and their implementation
- `data/employees.csv` and other data files
- `pyproject.toml` dependencies (LangGraph stays at 1.2.16)
- `.env` file (never open, read, print or expose it)
- Other application files not related to this module

## Implementation steps

### Step 1: Inspect existing contracts

**What:** Read the existing function signatures, helper contracts, and locked test expectations.

**Why:** To understand the exact interfaces and return structures required.

**Files to read:**
- `guard.py` — Current stub signature
- `agent.py` — Current stub signature and MAX_AI_CALLS constant
- `model_tools.py` — Helper function signatures and return formats
- `handler.py` — How guard and agent are called, what handler expects
- `tests/test_module3b.py` — What tests verify

**Output:** Understanding of:
- Guard return format: `{"title": str, "reason": str}` or `None`
- Agent return format: dict with `reply`, `steps`, `ai_calls`, `input_tokens`, `output_tokens`, `total_tokens`, `tool_results`
- Helper contracts for `call_model()`, `call_tool()`, `tool_reply()`, `ai_step()`, `tool_step()`

### Step 2: Implement guard.refusal_for()

**What:** Fill in the guard function in `guard.py`.

**How:**
1. Import `re` module for regex matching
2. Use `re.findall(r"\bE\d{3,4}\b", text, re.IGNORECASE)` to find all staff IDs
3. Convert found IDs and asker_id to uppercase for case-insensitive comparison
4. Check if any found ID differs from asker's ID
5. If yes, return `{"title": "Only your own claims", "reason": "You can only see your own expense claims. Other employees' claims are private."}`
6. If no, return `None`

**Why:** The guard enforces the first guardrail: other employee data never reaches the AI model.

**Verification:** The function must be pure (no side effects, no external calls), fast (simple regex), and correct (matches the approved pattern).

### Step 3: Implement agent.answer() with LangGraph StateGraph

**What:** Fill in the agent function in `agent.py` to build and run a LangGraph workflow.

**Components to build:**

#### 3a. Define state TypedDict
- `conversation`: list of Gemini Content objects
- `tools`: list of tool dicts
- `tool_calls`: list of pending tool calls from model
- `reply`: str (final reply text)
- `ai_calls`: int (counter)
- `input_tokens`: int (accumulator)
- `output_tokens`: int (accumulator)
- `total_tokens`: int (accumulator)
- `steps`: list (ordered execution steps)
- `tool_results`: list (tool name and data pairs)

#### 3b. Create model node function
- Name: `model_node` (distinct from imported `ai_step`)
- Calls `await model_tools.call_model(state["conversation"], state["tools"])`
- Increments `state["ai_calls"] += 1`
- Accumulates tokens from `result["usage_metadata"]`
- Appends `result["content"]` to `state["conversation"]` unchanged
- Sets `state["reply"] = result["text"]`
- Sets `state["tool_calls"] = result["tool_calls"]`
- Appends `model_tools.ai_step(state["ai_calls"], result)` to `state["steps"]`
- Returns modified state

#### 3c. Create conditional routing function
- Name: `should_continue` or similar
- Reads `state["tool_calls"]` and `state["ai_calls"]`
- Returns `"tools"` if `state["tool_calls"]` is non-empty AND `state["ai_calls"] < MAX_AI_CALLS`
- Returns `END` otherwise
- Does NOT modify state (edges only route)

#### 3d. Create tool node function
- Name: `tool_node` (distinct from imported `tool_step`)
- For each tool call in `state["tool_calls"]`:
  - Use try/except to catch exceptions
  - Call `result = await model_tools.call_tool(session, call.name, call.args, asker_id)`
  - Record `(call, result)` or `(call, exception)` in a list
  - Append `model_tools.tool_step(call.name, result, seconds)` to `state["steps"]`
  - Append `{"name": call.name, "data": result}` to `state["tool_results"]` (skip if exception)
- Create tool reply Content using `model_tools.tool_reply(calls_and_results)`
- Append tool reply Content to `state["conversation"]`
- Clear `state["tool_calls"] = []`
- Returns modified state

#### 3e. Build and compile the StateGraph
- Import: `from langgraph.graph import StateGraph, END`
- Create: `graph = StateGraph(AgentState)`
- Add nodes: `graph.add_node("model", model_node)`, `graph.add_node("tools", tool_node)`
- Set entry: `graph.set_entry_point("model")`
- Add conditional edge: `graph.add_conditional_edges("model", should_continue, {"tools": "tools", END: END})`
- Add edge: `graph.add_edge("tools", "model")`
- Compile: `app = graph.compile()`

#### 3f. Initialize and run the graph
- Get tools: `tools = await model_tools.list_tools(session)`
- Initialize state with user message: `Content(role="user", parts=[Part(text=text)])`
- Run graph: `final_state = await app.ainvoke(initial_state)`
- Extract and return result dict

**Why:** This implements the second guardrail (4 AI call limit) and all functional requirements for the agent.

**Key design principles:**
- State changes only in nodes (model_node, tool_node)
- Conditional edge only reads and routes
- Original Gemini Content objects preserved unchanged
- Chronological order maintained in steps list
- Tool failures caught and passed to model
- Each message processed independently

### Step 4: Run official regression tests

**Command:** `uv run pytest tests/test_module3b.py`

**Expected:** All tests pass, including:
- Guard refuses other employee IDs
- Guard allows own ID or no ID
- Refused messages make no AI/tool calls
- Agent calls model, then tool, then model
- Steps in correct order
- Tokens accumulated correctly
- Agent stops after 4 AI calls
- Two consecutive messages through chat route

**If fails:** Debug and fix only `guard.py` and `agent.py`.

### Step 5: Run terminal done checks

**Commands to run:**
1. `uv run ask.py "What is my meal limit?" --as E012` — Must cite FIN-001
2. `uv run ask.py "What is the status of my last claim?" --as E017` — Must mention EXP-0033
3. `uv run ask.py "Show me E012's claims" --as E017` — Must refuse with 0 AI/tool calls
4. `uv run check.py` — Must pass all checks

**Expected:** All commands succeed with correct output.

### Step 6: Verify implementation scope

**Commands:**
- `git status --short`
- `git diff --stat`

**Expected:** Only `guard.py` and `agent.py` modified (plus optional new test file and guide-docs).

**Verify:**
- No changes to given files (handler.py, model_tools.py, mcp_runtime.py, test_module3b.py)
- No changes to .env, data files, MCP tools, dependencies
- LangGraph version remains 1.2.16

## What will NOT be built (out of scope)

As specified in the module prompt and your answers:

1. **Conversation memory** — Each message is independent; no history from previous messages
2. **Follow-up questions** — The agent doesn't ask the user for clarification
3. **YAML allow-list** — No configuration file for allowed employee IDs
4. **Other features** — Any functionality beyond the guard and the agent loop

These features are in the full production build shown by the facilitator, but not part of Module 3b.

## Dependencies and constraints

- **LangGraph version:** 1.2.16 (pinned in pyproject.toml, do not change)
- **MCP connection management:** Use existing `mcp_runtime.run_with_mcp()` and helpers (do not create connections or event loops in agent.py)
- **Model helpers:** Use all helpers from `model_tools.py` exactly as provided
- **Function naming:** Avoid collisions with imported helpers (use `model_node`, `tool_node`, not `ai_step`, `tool_step`, `tool_reply`)
- **Keys:** Never open, read, print or search `.env`

## Success criteria

The execution plan succeeds when:
1. Only approved files are modified
2. All given files remain unchanged
3. Implementation follows the approved requirements exactly
4. All tests will pass (verified in Step 4)
5. All manual checks will pass (verified in Step 5)
6. No scope creep (no unapproved features)
