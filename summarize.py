import re
import httpx
import json

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:3b"

def _call_ollama(prompt: str) -> str:
    response = httpx.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": 0.1}
        },
        timeout=60
    )
    response.raise_for_status()
    return response.json()["message"]["content"]

def _parse_json(content: str) -> dict | None:
    # Strip markdown code fences if present
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.MULTILINE)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return None

def summarize(article: dict) -> dict:
    prompt = f"""Summarize the article below using ONLY information explicitly stated in the provided text.
Do NOT add facts, names, companies, or details from your training data.
If the text does not mention something, do not include it.
Reply ONLY with valid JSON, no other text.

Return exactly this structure:
{{"title": "<original title unchanged>", "summary": "<3-4 sentence summary in English>"}}

Title: {article['title']}
Content: {article['text'][:3000]}"""

    for _ in range(2):
        content = _call_ollama(prompt)
        result = _parse_json(content)
        if result and "summary" in result:
            return result

    return {"title": article["title"], "summary": article["text"][:500]}

if __name__ == "__main__":
    from fetch import fetch_hn_articles
    articles = fetch_hn_articles(max_articles=3)
    for a in articles:
        print(f"Summarizing: {a['title']}")
        result = summarize(a)
        print(f"Title: {result['title']}")
        print(f"Summary: {result['summary']}\n")
