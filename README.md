# Genshin Impact Lore Historian

An AI agent that answers questions about Genshin Impact lore using agentic RAG over a timeline of Teyvat's history.

## Running it

Requires [uv](https://docs.astral.sh/uv/) and an OpenAI API key.

```bash
uv sync
cp .env.example .env        # then set OPENAI_API_KEY
uv run python -m agent_app  # http://127.0.0.1:8000
```

## Background

This project was originally part of the AI Engineering Bootcamp, run by the AI Makerspace.

## Copyright Disclaimers

Genshin Impact game materials © COGNOSPHERE. All rights reserved. Other properties belong to their respective owners.

Lore text in `data/` is adapted from the Timeline page of the Genshin Impact Wiki, licensed under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

This is a non-commercial, educational fan project and is not affiliated with or endorsed by HoYoverse/COGNOSPHERE.
