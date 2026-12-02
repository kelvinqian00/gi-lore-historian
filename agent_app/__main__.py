"""Start the Lore Historian server.

    uv run python -m agent_app                 # http://127.0.0.1:8000
    uv run python -m agent_app --port 9000
    uv run python -m agent_app --no-metadata-tool   # semantic search only
"""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent_app", description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", help="interface to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to serve on (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="auto-reload on code changes (dev)")
    parser.add_argument(
        "--metadata-tool",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="give the agent the era/nation metadata search tool (default: on; --no-metadata-tool to disable)",
    )
    args = parser.parse_args(argv)

    # The app is imported by uvicorn (possibly in a reload subprocess), so pass the setting by env var.
    from .api import METADATA_TOOL_ENV_VAR

    os.environ[METADATA_TOOL_ENV_VAR] = "1" if args.metadata_tool else "0"

    # Load OPENAI_API_KEY from the repo-root .env before anything imports the OpenAI client.
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    if not os.environ.get("OPENAI_API_KEY"):
        print("No OPENAI_API_KEY found. Copy .env.example to .env and add your key.", file=sys.stderr)
        return 2

    import uvicorn

    uvicorn.run("agent_app.api:app", host=args.host, port=args.port, reload=args.reload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
