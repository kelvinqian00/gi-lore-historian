"""Retrieval tools the agent can choose to call: semantic search and era/nation metadata search."""

import os
from typing import Literal

from langchain_core.retrievers import BaseRetriever
from langchain_core.tools import BaseTool, tool

from qdrant_client import models

# Prefix emitted before each retrieved chunk; service.answer_question parses it back into Sources.
SOURCE_LINE = "[source chunk_id={chunk_id} score={score:.3f}]"

# Tool names; service.answer_question keys `used_retrieval` and `sources` off these.
SEMANTIC_SEARCH_TOOL_NAME = "semantic_search_tool"
METADATA_SEARCH_TOOL_NAME = "metadata_search_tool"

NO_CHUNKS_FOUND = "NO CHUNKS FOUND."
MORE_CHUNKS_FOUND = "MORE CHUNKS FOUND."
MORE_ARGS_REQUIRED = "AT LEAST ONE ARGUMENT REQUIRED."

# Valid filter values: these must match the `##` (era) and `###` (nation) headers in the corpus
# exactly, since MarkdownHeaderTextSplitter stores the header text as the metadata value.
# As Literal types, they show up as an `enum` in the tool schema the model sees.
Era = Literal[
    "Old World",
    "When the Doves Held Branches",
    "Unified Civilization",
    "War of Funerary Flame",
    "Interim Period",
    "Archon War",
    "Post-Archon War",
    "Pre-Cataclysm",
    "Cataclysm",
    "Post-Cataclysm",
    "Recent Past",
]
Nation = Literal[
    "Mondstadt",
    "Liyue",
    "Inazuma",
    "Sumeru",
    "Fontaine",
    "Natlan",
    "Snezhnaya",
    "Khaenri'ah",
    "Golden Apple Archipelago",
    "Currently Unknown Regions of Teyvat",
]

def build_web_search_tool() -> BaseTool | None:
    """Optional live web search via Tavily.

    Returns a Tavily search tool when `TAVILY_API_KEY` is set, else `None`. Web results don't
    carry a `SOURCE_LINE` prefix, so they appear in the trace but not in `sources`.
    """
    if not os.environ.get("TAVILY_API_KEY"):
        return None
    from langchain_tavily import TavilySearch

    return TavilySearch(max_results=3)


def make_semantic_search_tool(retriever: BaseRetriever) -> BaseTool:
    """Build the `semantic_search_tool`: top-k similarity search with real cosine scores.

    Args:
        retriever: from index.build_retriever().

    Returns:
        A LangChain tool the model can call.
    """
    @tool
    def semantic_search_tool(query: str) -> str:
        """This is a tool for searching the Genshin Timeline knowledge base for chunks that are semantically
        similar to `query`.
            
        Args:
            query: What to look up in the Genshin Timeline.
        
        Returns:
            The retrieved chunks, annotated with their chunk ID and similarity search score,
            or \"NO CHUNKS FOUND.\" if no chunks can be retrieved.
        """
        k = retriever.search_kwargs["k"]
        chunks_and_scores = retriever.vectorstore.similarity_search_with_score(query, k=k)
        if not chunks_and_scores:
            return NO_CHUNKS_FOUND
        else:
            return "\n\n".join([SOURCE_LINE.format(chunk_id=chunk.metadata['chunk_id'], score=score) + " " + chunk.page_content for (chunk, score) in chunks_and_scores])

    return semantic_search_tool

def make_metadata_search_tool(retriever: BaseRetriever) -> BaseTool:
    """Build the `metadata_search_tool`: returns every chunk filed under an era and/or nation.

    Args:
        retriever: from index.build_retriever().

    Returns:
        A LangChain tool the model can call.
    """
    @tool
    def metadata_search_tool(era: Era | None = None, nation: Nation | None = None) -> str:
        """This is a tool for searching all the chunks under a certain era and/or nation in Teyvat.

        Args:
            era: The name of the era that the events occurred in. Omit to search across all eras.
            nation: The name of the nation that the events occurred in. Omit to search across all nations.
        
        Returns:
            The retrieved chunks, annotated with their chunk ID and a dummy similarity search score of 0.0,
            or \"NO CHUNKS FOUND.\" if no chunks can be retrieved. If the result ends in \"MORE CHUNKS FOUND.\"
            that indicates that more than 50 chunks satisfy the args, so the tool call should be made with
            more narrow criteria. If both `era` or `nation` are missing, a message indicating that will be
            returned instead.
        """
        if era is None and nation is None:
            return MORE_ARGS_REQUIRED

        vstore = retriever.vectorstore
        client = vstore.client
        collection = vstore.collection_name

        filters = []
        if era:
            condition = models.FieldCondition(
                key="metadata.era",
                match=models.MatchValue(value=era)
            )
            filters.append(condition)
        if nation:
            condition = models.FieldCondition(
                key="metadata.nation",
                match=models.MatchValue(value=nation)
            )
            filters.append(condition)
        filter = models.Filter(must=filters)

        records, offset = client.scroll(collection, scroll_filter=filter, limit=50, with_payload=True)
        if not records:
            return NO_CHUNKS_FOUND
        else:
            records = sorted(records, key=lambda record: record.payload['metadata']['chunk_id'])
            result =  "\n\n".join([SOURCE_LINE.format(chunk_id=r.payload['metadata']['chunk_id'], score=0.0) + " " + r.payload['page_content'] for r in records])
            if offset:
                result += f"\n\n{MORE_CHUNKS_FOUND}"
            return result

    return metadata_search_tool
