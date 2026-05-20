import feedparser
import yaml
from pathlib import Path
from newspaper import Article

def load_feeds_config(config_path: str = "feeds.yaml") -> dict:
    path = Path(__file__).parent / config_path
    with open(path) as f:
        return yaml.safe_load(f)

def fetch_articles(feed_url: str, feed_name: str, max_articles: int = 5) -> list[dict]:
    flux = feedparser.parse(feed_url)
    articles = []
    for entry in flux.entries:
        if len(articles) >= max_articles:
            break
        print(f"[{feed_name}] Fetching: {entry.title}")
        try:
            article = Article(entry.link)
            article.download()
            article.parse()
            if len(article.text) < 200:
                print(f"  Ignored: text too short")
                continue
            articles.append({
                "title": entry.title,
                "url": entry.link,
                "text": article.text,
                "feed": feed_name,
            })
        except Exception as e:
            print(f"  Error: {e}")
            continue
    return articles

def fetch_all_feeds(max_per_feed: int | None = None, config_path: str = "feeds.yaml") -> list[dict]:
    config = load_feeds_config(config_path)
    limit = max_per_feed if max_per_feed is not None else config["max_articles_per_feed"]
    all_articles = []
    for feed in config["feeds"]:
        try:
            articles = fetch_articles(feed["url"], feed["name"], max_articles=limit)
            all_articles.extend(articles)
        except Exception as e:
            print(f"Warning: failed to fetch feed '{feed['name']}': {e}")
    return all_articles

# Backward-compat shim — used by summarize.py __main__ block
def fetch_hn_articles(max_articles: int = 5) -> list[dict]:
    return fetch_articles(
        "https://news.ycombinator.com/rss",
        feed_name="Hacker News",
        max_articles=max_articles,
    )

if __name__ == "__main__":
    articles = fetch_all_feeds()
    print(f"\n{len(articles)} articles fetched")
    for a in articles:
        print(f"- [{a['feed']}] {a['title']} ({len(a['text'])} chars)")
