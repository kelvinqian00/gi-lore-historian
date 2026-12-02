"""FastAPI app and routes.

The agent is built once at startup and held for the life of the process. Because Qdrant
persists to disk, only the first boot pays for embedding the corpus.

Endpoints:
    GET  /                    -> the frontend (frontend/index.html)
    GET  /static/background   -> the frontend background image
    GET  /health              -> {"status": "ok", "agent_ready": bool, "metadata_tool": bool}
    POST /ask                 -> AskRequest in, AskResponse out
    GET  /docs                -> interactive API docs
"""

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from . import service
from .schemas import AskRequest, AskResponse

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR.parent / "data"
FRONTEND_DIR = APP_DIR.parent / "frontend"

# Set by `python -m agent_app --no-metadata-tool` ("0") to run with semantic search only. An env
# var is used because uvicorn imports this module itself (in a subprocess when using --reload).
METADATA_TOOL_ENV_VAR = "METADATA_TOOL_ENABLED"


def metadata_tool_enabled() -> bool:
    return os.environ.get(METADATA_TOOL_ENV_VAR, "1") != "0"


def find_corpus() -> Path | None:
    """Return the single .txt file in data/, or None if there isn't exactly one."""
    found = sorted(DATA_DIR.glob("*.txt"))
    return found[0] if len(found) == 1 else None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build the agent once, before the first request, and record any startup failure."""
    app.state.agent = None
    app.state.startup_error = None
    app.state.metadata_tool = metadata_tool_enabled()
    corpus = find_corpus()
    if corpus is None:
        app.state.startup_error = f"Expected exactly one .txt in {DATA_DIR}/."
    else:
        try:
            app.state.agent = service.build_agent(corpus, use_metadata_tool=app.state.metadata_tool)
            metadata_status = "on" if app.state.metadata_tool else "off"
            print(f"[agent_app] agent ready — indexed {corpus.name}, metadata tool {metadata_status}", file=sys.stderr)
        except Exception as exc:
            # Stay up so /health and /docs still work and report the problem.
            app.state.startup_error = str(exc)
            print(f"[agent_app] agent failed to start: {exc}", file=sys.stderr)
    yield


app = FastAPI(title="Genshin Impact Lore Historian", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "agent_ready": app.state.agent is not None,
        "metadata_tool": app.state.metadata_tool,
    }


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    """Answer one question with the agentic-RAG graph."""
    if app.state.agent is None:
        raise HTTPException(status_code=503, detail=app.state.startup_error or "Agent not ready.")
    return service.answer_question(request, app.state.agent)


@app.get("/")
def frontend() -> FileResponse:
    """Serve the frontend page."""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/static/background")
def frontend_background() -> FileResponse:
    """Serve the frontend background image."""
    return FileResponse(FRONTEND_DIR / "Genshin_Background.jpeg")
