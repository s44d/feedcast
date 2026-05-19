import feedparser
from newspaper import Article

def fetch_hn_articles(max_articles: int = 5) -> list[dict]:
    flux = feedparser.parse("https://news.ycombinator.com/rss")
    articles = []
    for entry in flux.entries:
        if len(articles) >= max_articles:
            break
        print(f"Fetching: {entry.title}")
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
                "text": article.text
            })
        except Exception as e:
            print(f"  Error: {e}")
            continue
    return articles

if __name__ == "__main__":
    articles = fetch_hn_articles(max_articles=5)
    print(f"\n{len(articles)} articles fetched")
    for a in articles:
        print(f"- {a['title']} ({len(a['text'])} chars)")