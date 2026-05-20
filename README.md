# Feedcast

Automated tech news podcast generator. Fetches articles from multiple RSS feeds, summarizes them using a local LLM, and synthesizes a `.wav` podcast file using an on-device TTS model.

## Pipeline

```
RSS feeds (feeds.yaml) → fetch.py → summarize.py → tts.py
                              ↑            ↑             ↑
                           agents.py orchestrates all three
```

## Requirements

- [Ollama](https://ollama.com) running locally with `qwen2.5:3b` pulled
- Python 3.11+
- Model files in the project root: `kokoro-v1.0.onnx`, `voices-v1.0.bin`

## Setup

```bash
pip install -r requirements.txt
ollama pull qwen2.5:3b
```

## Usage

```bash
# Run the full agent pipeline (fetch → summarize → podcast)
python agents.py

# Run individual steps
python fetch.py
python summarize.py
python tts.py
```

Output is written to `output/podcast.wav`.

## Configuring feeds

Edit `feeds.yaml` to add or remove RSS feeds:

```yaml
max_articles_per_feed: 3

feeds:
  - name: Hacker News
    url: https://news.ycombinator.com/rss
  - name: The Verge
    url: https://www.theverge.com/rss/index.xml
```

## Architecture

| File | Responsibility |
|------|---------------|
| `agents.py` | LangGraph agent loop orchestrating the pipeline |
| `feeds.yaml` | List of RSS feed URLs and per-feed article limit |
| `fetch.py` | Fetches all configured feeds and scrapes full article text |
| `summarize.py` | Sends articles to Ollama and returns JSON summaries |
| `tts.py` | Assembles podcast script and synthesizes speech via Kokoro |
