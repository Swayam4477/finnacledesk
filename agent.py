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


def should_continue(state: AgentState) -> str:
    """Decide whether to call tools or end. Does NOT modify state."""
    # Route to execute_tools if model requested them AND we haven't hit the 4-call limit
    if state["tool_calls"] and state["ai_calls"] < MAX_AI_CALLS:
        return "execute_tools"
    # Otherwise end (either model gave final answer, or we hit the limit)
    return END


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
    
    # Build the graph
    graph = StateGraph(AgentState)
    graph.add_node("model", model_node)
    graph.add_node("execute_tools", tool_node)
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

