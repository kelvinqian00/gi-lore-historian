"""Build the agent, run it, and shape its messages into an AskResponse."""

import re
from pathlib import Path

from langchain_core.messages import HumanMessage
from langchain_core.runnables import Runnable

from .graph import build_agent_graph
from .index import build_retriever
from .schemas import AskRequest, AskResponse, Source, TraceStep
from .tools import (
    build_web_search_tool, make_semantic_search_tool, make_metadata_search_tool,
    SEMANTIC_SEARCH_TOOL_NAME, METADATA_SEARCH_TOOL_NAME, NO_CHUNKS_FOUND, MORE_CHUNKS_FOUND, MORE_ARGS_REQUIRED
)


def build_agent(corpus_path: Path, k: int = 3, use_metadata_tool: bool = True) -> Runnable:
    """Index the corpus, wrap it in search tools, and compile the agent graph.

    The metadata search tool is included only when `use_metadata_tool` is True. Adds an
    optional Tavily web search tool when `TAVILY_API_KEY` is set.
    """
    retriever = build_retriever(corpus_path, k=k)
    search_tool = make_semantic_search_tool(retriever)
    tools = [search_tool]
    if use_metadata_tool:
        keyword_tool = make_metadata_search_tool(retriever)
        tools.append(keyword_tool)
    web_search = build_web_search_tool()  # None unless TAVILY_API_KEY is set
    if web_search is not None:
        tools.append(web_search)
    return build_agent_graph(tools)


def answer_question(request: AskRequest, agent: Runnable) -> AskResponse:
    """Run the agent on one question and convert its message list into an AskResponse.

    Tool calls and tool results become trace steps. Results from the corpus search tools
    are parsed back into `Source` objects using the `[source chunk_id=... score=...]`
    prefix each chunk is emitted with (see `tools.SOURCE_LINE`).
    """
    result = agent.invoke({"messages": [HumanMessage(content=request.question)]})

    used_retrieval, sources, trace = False, [], []
    for msg in result["messages"]:
        if getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                trace.append(TraceStep(node="agent", detail=f"name={tc['name']}, args={tc['args']}"))
        elif getattr(msg, "type", None) == "tool":
            if msg.name in [SEMANTIC_SEARCH_TOOL_NAME, METADATA_SEARCH_TOOL_NAME]:
                used_retrieval = True
                source_chunks = re.split(r"\n\n", msg.content)
                for chunk in source_chunks:
                    if chunk in [NO_CHUNKS_FOUND, MORE_CHUNKS_FOUND, MORE_ARGS_REQUIRED]:
                        continue
                    source = re.search(r"\[source chunk_id=(\d+) score=([\d.]+)\] ([\s\S]*)", chunk)
                    sources.append(Source(chunk_id=int(source.group(1)), score=float(source.group(2)), preview=source.group(3)[:160]))
            trace.append(TraceStep(node="tool", detail=msg.content))

    return AskResponse(answer=result["messages"][-1].content, used_retrieval=used_retrieval, sources=sources, trace=trace)
