"""The agent loop: a ReAct-style LangGraph with an agent node, a router, and a tool node."""

from typing import Annotated, Literal, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langgraph.graph import END, START
from langgraph.graph.message import StateGraph, add_messages
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode

from .index import CHAT_MODEL
from .tools import METADATA_SEARCH_TOOL_NAME

# How to use the search tools; which version is used depends on whether metadata search is enabled.
TOOL_INSTRUCTIONS_WITH_METADATA = (
    "For questions about the history of Teyvat, use the metadata_search_tool to retrieve all information relating to a nation and/or era, "
    "and use semantic_search_tool to retrieve more specific information. Answer based on what these tools return. "
)
TOOL_INSTRUCTIONS_SEMANTIC_ONLY = (
    "For questions about the history of Teyvat, use semantic_search_tool to retrieve relevant information. "
    "Answer based on what this tool returns. "
)

SYSTEM_PROMPT_TEMPLATE = (
    "You are a historian of the history of Teyvat. "
    "{tool_instructions}"
    "If the question has nothing to do with the history of Teyvat, e.g. if it is about the history of Earth, kindly decline to answer. "
    "If the question is about Teyvat's history but you cannot find the relevant information in the knowledge base, "
    "reply that you do not know since it is not in the context provided. "
    "Keep responses somewhat brief, but not so brief that you lose important information, "
    "and as a historian you should maintain an air of erudition."
)


def build_system_prompt(use_metadata_tool: bool) -> str:
    """Return the system prompt, describing only the search tools the agent actually has."""
    tool_instructions = TOOL_INSTRUCTIONS_WITH_METADATA if use_metadata_tool else TOOL_INSTRUCTIONS_SEMANTIC_ONLY
    return SYSTEM_PROMPT_TEMPLATE.format(tool_instructions=tool_instructions)


class AgentState(TypedDict):
    """The agent's state: the running list of messages."""

    messages: Annotated[list[BaseMessage], add_messages]


def should_continue(state: AgentState) -> Literal["tools", "end"]:
    """Route to the tool node if the last message requested a tool call; otherwise finish."""
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "tools"
    else:
        return "end"


def build_agent_graph(tools: list[BaseTool]) -> Runnable:
    """Compile the agent graph: START -> agent -> (tools -> agent)* -> END.

    Args:
        tools: the tools the model may call; all are bound to the model and served by one ToolNode.

    Returns:
        A compiled LangGraph that can be invoked with `{"messages": [...]}`.
    """
    llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)
    llm_with_tools = llm.bind_tools(tools)
    system_prompt = build_system_prompt(any(t.name == METADATA_SEARCH_TOOL_NAME for t in tools))

    def agent_node(state: AgentState):
        messages = [SystemMessage(content=system_prompt)] + state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(tools)

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": END})
    workflow.add_edge("tools", "agent")

    return workflow.compile()
