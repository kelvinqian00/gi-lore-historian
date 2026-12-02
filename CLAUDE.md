# Genshin Impact Lore Historian

This is a standalone implementation of the Genshin Impact Lore Historian project that I am doing as part of the AI Engineering Bootcamp.

The original folder showing week-by-week iteration:
- Local: `../AIE11/00_Technical_Challenges/`
- Web: `https://github.com/kelvinqian00/AIE11/tree/main/00_Technical_Challenges`

## How it works

![Architecture diagram](docs/architecture.png)

## Running it

Requires [uv](https://docs.astral.sh/uv/) and an OpenAI API key.

```bash
uv sync
cp .env.example .env        # then set OPENAI_API_KEY
uv run python -m agent_app  # http://127.0.0.1:8000
```

Open <http://127.0.0.1:8000> for the frontend or <http://127.0.0.1:8000/docs> for the interactive API docs. The first boot embeds the corpus into `qdrant_storage/`, and later boots load it from disk. Delete `qdrant_storage/` after changing the corpus, the chunking, or the embedding model.

To run with semantic search only (e.g. to compare against the metadata tool), start the server with `uv run python -m agent_app --no-metadata-tool`. The system prompt adjusts to describe only the tools the agent has, and `GET /health` reports which mode is active.

## Implementation details

### The corpus

`data/GenshinTimeline.txt` (~200k characters) is adapted from the [Timeline page](https://genshin-impact.fandom.com/wiki/Timeline) of the [Genshin Impact Wiki](https://genshin-impact.fandom.com/wiki/Genshin_Impact_Wiki). The structure of the history is annotated with Markdown headers:

```
## <Era>            e.g. ## Archon War
### <Nation>        e.g. ### Inazuma
#### <Sub-area>     e.g. #### Enkanomiya
```

The eleven eras run from the *Old World* through the *Recent Past*. The nations are the seven nations plus Khaenri'ah, the Golden Apple Archipelago, and "Currently Unknown Regions of Teyvat".

### Indexing (`agent_app/index.py`)

1. **Header-based split.** `MarkdownHeaderTextSplitter` cuts the corpus at each header and records `era`, `nation`, and `subarea` as metadata on each section.
2. **Character split.** `RecursiveCharacterTextSplitter` (500 chars, 100 overlap) breaks long sections into retrieval-sized chunks. The chunks keep their header metadata.
3. Each chunk gets a `chunk_id` and is embedded with OpenAI `text-embedding-3-small` into an **on-disk Qdrant** collection. Indexing is idempotent: the collection is only created and filled if it is missing or empty, so only the first boot pays for embedding.

### Tools (`agent_app/tools.py`)

| Tool | What it does | When it helps |
| --- | --- | --- |
| `semantic_search_tool(query)` | Top-k (default 3) cosine similarity search, with the actual similarity scores | Specific facts: a name, an object, a single event |
| `metadata_search_tool(era?, nation?)` | Uses a Qdrant payload filter to return **every** chunk under an era and/or nation (up to 50), in corpus order. `era` and `nation` are `Literal` enums, so the model sees the valid values in the tool schema. Can be turned off with `--no-metadata-tool` | Broad or temporal questions: "what was happening across Teyvat during the Cataclysm?" |
| Tavily web search *(optional)* | Enabled only when `TAVILY_API_KEY` is set | Not used in any of the testing (see docs/results.md) |

Every retrieved chunk is emitted with a `[source chunk_id=<n> score=<x>]` prefix. That prefix is how structured citations survive the trip through the LLM's text-only tool messages. Metadata-search hits have a placeholder score of `0.000`, which also makes it easy to tell which tool found a chunk.

### The agent loop (`agent_app/graph.py`)

A hand-built ReAct loop in LangGraph rather than a prebuilt agent:

```
START → agent ──(tool calls?)──► tools ──► agent ... ──(no tool calls)──► END
```

- **agent node:** `gpt-5.4-mini` (temperature 0), with all tools bound. A system prompt gives it the persona: a historian of Teyvat who uses the tools for history questions, answers only from what they return, says "I don't know" when the corpus doesn't cover something, and politely declines questions that aren't about Teyvat's history.
- **router:** `should_continue` sends the graph to the tool node if the last message contains tool calls, and ends the run otherwise.
- **tool node:** LangGraph's `ToolNode` runs the requested tools and loops back to the agent.

### The API (`agent_app/api.py`, `service.py`, `schemas.py`)

A FastAPI service builds the agent once at startup. `POST /ask` takes `{"question": str, "k": int}` and returns a Pydantic-validated `AskResponse`:

- `answer`: the final message
- `used_retrieval`: whether either corpus tool was called
- `sources`: the retrieved chunks (`chunk_id`, `score`, `preview`), parsed back out of the tool messages
- `trace`: each tool call (with arguments) and each tool result, in order

### The frontend (`frontend/index.html`)

A single static page served at `/`. You can queue several questions at once. With **Multi-Attempts** on, each question is sent three times in parallel, which makes non-determinism easy to see side by side. Answers are rendered as Markdown, and a collapsible *Details* panel shows whether RAG was used, plus the sources and the full trace.
