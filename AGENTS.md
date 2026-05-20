# Agent Guidelines

## Overview

The agent in `agents.py` uses a LangGraph state machine with a local `qwen2.5:3b` model via Ollama. It exposes two tools to the LLM: `fetch_feeds` and `summarize_article`. Podcast generation is triggered automatically by `tool_node` — it is not a tool the LLM controls.

## Graph

```
START → llm → [tool_calls?] → tool → llm → ...
                    ↓ no
                   END
```

## State

| Field | Type | Description |
|-------|------|-------------|
| `messages` | `list` | Full conversation history (append-only via `add_messages`) |
| `articles` | `list[dict]` | Fetched articles with `title`, `url`, `text`, `feed` |
| `summaries` | `list[dict]` | Collected summaries with `title`, `summary` |
| `total_articles` | `int` | Number of articles fetched, used to detect completion |

## Tools

### `fetch_feeds(max_per_feed: int = 3)`
Reads `feeds.yaml`, fetches articles from all configured RSS feeds, and stores results in state. Returns a numbered list of `[feed name] title` pairs and instructs the LLM to call `summarize_article` once per article.

### `summarize_article()` (stub)
Declared as a `@tool` so the LLM knows it exists, but the body is never executed — `tool_node` dispatches it manually using `len(summaries)` as the article index. When the last article is summarized, `generate_podcast()` is called automatically.

## Modifying the pipeline

- **Change feeds**: edit `feeds.yaml` — add or remove `{name, url}` entries; no code changes needed
- **Change articles per feed**: update `max_articles_per_feed` in `feeds.yaml`
- **Change the model**: update `ChatOllama(model=...)` in `agents.py` and `MODEL` in `summarize.py`
- **Change the voice or output path**: update `tts.py` — `generate_podcast()` accepts an `output_file` parameter
