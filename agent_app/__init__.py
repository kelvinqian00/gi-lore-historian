"""Genshin Impact Lore Historian: an agentic-RAG service over a Teyvat timeline corpus.

index.py    -> load, chunk, and embed the corpus into an on-disk Qdrant collection
tools.py    -> the retrieval tools the agent can call (semantic + metadata search)
graph.py    -> the LangGraph agent loop (agent node, router, tool node)
service.py  -> builds the agent and shapes its messages into an AskResponse
schemas.py  -> Pydantic request/response models
api.py      -> FastAPI app and routes
__main__.py -> `python -m agent_app` entry point
"""
