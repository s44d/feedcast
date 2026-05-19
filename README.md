# Feedcast

Automated tech news podcast generator. Fetches top Hacker News articles, summarizes them using a local LLM, and synthesizes a `.wav` podcast file using an on-device TTS model.

## Pipeline

```
Hacker News RSS → fetch.py → summarize.py → tts.py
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

## Architecture

| File | Responsibility |
|------|---------------|
| `agents.py` | LangGraph agent loop orchestrating the pipeline |
| `fetch.py` | Parses HN RSS feed and scrapes full article text |
| `summarize.py` | Sends articles to Ollama and returns JSON summaries |
| `tts.py` | Assembles podcast script and synthesizes speech via Kokoro |
