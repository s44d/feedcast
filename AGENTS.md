# Agent Guidelines

## Overview

The agent in `agents.py` uses a LangGraph state machine with a local `qwen2.5:3b` model via Ollama. It exposes two tools to the LLM: `fetch_hn` and `summarize_article`. Podcast generation is triggered automatically by `tool_node` — it is not a tool the LLM controls.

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
| `articles` | `list[dict]` | Fetched articles with `title`, `url`, `text` |
| `summaries` | `list[dict]` | Collected summaries with `title`, `summary` |
| `total_articles` | `int` | Number of articles fetched, used to detect completion |

## Tools

### `fetch_hn(max_articles: int = 3)`
Calls `fetch_hn_articles()` and stores results in state. Returns a numbered list of titles and instructs the LLM to call `summarize_article` once per article.

### `summarize_article()` (stub)
Declared as a `@tool` so the LLM knows it exists, but the body is never executed — `tool_node` dispatches it manually using `len(summaries)` as the article index. When the last article is summarized, `generate_podcast()` is called automatically.

## Modifying the pipeline

- **Change the model**: update `ChatOllama(model=...)` in `agents.py` and `MODEL` in `summarize.py`
- **Change article count**: update the `max_articles` default in `fetch_hn` or pass it in the user message
- **Change the voice or output path**: update `tts.py` — `generate_podcast()` accepts an `output_file` parameter
