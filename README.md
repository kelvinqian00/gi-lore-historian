# Genshin Impact Lore Historian

An AI agent that answers questions about the history of Teyvat, the world of Genshin Impact. It performs **agentic RAG** over a timeline of the game's lore, doing tool calls to retrieve chunks relating to the answer, then answering in the voice of an erudite historian.

<!-- TODO: demo GIF of the frontend answering questions -->
<!-- ![Demo](docs/demo.gif) -->

## Running it

Requires [uv](https://docs.astral.sh/uv/) and an OpenAI API key.

```bash
uv sync
cp .env.example .env        # then set OPENAI_API_KEY
uv run python -m agent_app  # http://127.0.0.1:8000
```

Open <http://127.0.0.1:8000> for the frontend or <http://127.0.0.1:8000/docs> for the interactive API docs.

The app can be toggled to disable the metadata tool with the `--no-metadata-tool` flag: `uv run python -m agent_app --no-metadata-tool`. `GET /health` reports which mode is active.

## Implementation details

### Architecture diagram

![Architecture diagram](docs/architecture.png)

### The corpus

The corpus, `data/GenshinTimeline.txt`, is adapted from the [Timeline page](https://genshin-impact.fandom.com/wiki/Timeline) of the [Genshin Impact Wiki](https://genshin-impact.fandom.com/wiki/Genshin_Impact_Wiki). The timeline spans eleven eras that run from *Old World* through *Recent Past*. The nations are the seven nations plus Khaenri'ah, the Golden Apple Archipelago, and "Currently Unknown Regions of Teyvat".

### The agent loop + tools

The agent is made up of a hand-built ReAct loop in LangGraph rather than a prebuilt agent:

```
START ──► agent ──(tool calls?)──► tools ──► agent ... ──(no tool calls)──► END
```

The agent uses `gpt-5.4-mini` as its OpenAI LLM.

| Tool | What it does | When it helps |
| --- | --- | --- |
| `semantic_search_tool(query)` | Top-k (default 3) cosine similarity search, with the actual similarity scores | Specific facts: a name, an object, a single event |
| `metadata_search_tool(era?, nation?)` | Uses a payload filter to return **every** chunk under an era and/or nation (up to 50). Can be turned off with `--no-metadata-tool` | Broad or temporal questions: "what was happening across Teyvat during the Cataclysm?" |

Every retrieved chunk is emitted with a `[source chunk_id=<n> score=<x>]` prefix. Metadata-search hits have a placeholder score of `0.000`, which also makes it easy to tell which tool found a chunk.

## Question testing

For testing results, see [here](docs/results.md).

## Next steps

- Deployment of the web app to Vercel or other hosting site.
- Formal evaluation, including an LLM-as-a-judge setup.
- Incorporation of more sophisticated tools or search strategies, e.g. true hybrid search or a knowledge graph.

## Background

This project was originally part of the AI Engineering Bootcamp, run by the AI Makerspace.

## Copyright Disclaimers

Genshin Impact game materials © COGNOSPHERE. All rights reserved. Other properties belong to their respective owners.

Lore text in `data/` is adapted from the Timeline page of the Genshin Impact Wiki, licensed under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), and excerpted and annotated for retrieval.

This is a non-commercial, educational fan project and is not affiliated with or endorsed by HoYoverse/COGNOSPHERE.
