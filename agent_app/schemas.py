"""Pydantic request/response models for the /ask endpoint."""

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """What a client POSTs to /ask."""

    question: str = Field(..., min_length=1, description="The user's question.")
    k: int = Field(3, ge=1, le=10, description="Max chunks the retriever may return.")


class Source(BaseModel):
    """One retrieved chunk the answer was grounded in."""

    chunk_id: int = Field(..., description="Which chunk, so the answer is traceable.")
    score: float = Field(..., description="Similarity score for this chunk (0.0 for metadata-search hits).")
    preview: str = Field(..., description="First ~160 characters of the chunk text.")


class TraceStep(BaseModel):
    """One step the agent took: a node that fired and what happened there."""

    node: str = Field(..., description='Graph node, e.g. "agent" or "tool".')
    detail: str = Field(..., description="What happened: a tool call or a tool result.")


class AskResponse(BaseModel):
    """What /ask returns."""

    answer: str = Field(..., description="The agent's final answer.")
    used_retrieval: bool = Field(..., description="Did the agent call a corpus search tool?")
    sources: list[Source] = Field(default_factory=list, description="Chunks the agent retrieved.")
    trace: list[TraceStep] = Field(default_factory=list, description="The path the agent took.")
