from datetime import date, datetime, timedelta

import feedparser
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.news import NewsArticle

logger = get_logger(__name__)

NEWS_FEEDS = [
    ("Reuters Argentina", "https://feeds.reuters.com/reuters/ARtopNews"),
    ("Financial Times", "https://www.ft.com/argentina?format=rss"),
    ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss"),
    ("Buenos Aires Times", "https://www.batimes.com.ar/rss"),
    ("Ambito Financiero", "https://www.ambito.com/rss/economia.xml"),
    ("La Nacion Economia", "https://www.lanacion.com.ar/arc/outboundfeeds/rss/category/economia/"),
    ("Infobae Economia", "https://www.infobae.com/arc/outboundfeeds/rss/category/economia/"),
]

POLITICAL_KEYWORDS = [
    "milei", "decreto", "imf", "fmi", "eleccion", "election", "cepo",
    "control cambiario", "capital control", "impuesto", "tax", "bcra",
    "reservas", "dolar", "peso", "inflacion", "inflation",
]


class NewsCollector:
    def __init__(self, db: Session):
        self.db = db

    def collect(self, days_back: int = 1) -> list[dict]:
        articles: list[dict] = []
        cutoff = datetime.utcnow() - timedelta(days=days_back)

        for source_name, feed_url in NEWS_FEEDS:
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:20]:
                    published = self._parse_date(entry)
                    if published and published < cutoff:
                        continue

                    title = entry.get("title", "")
                    url = entry.get("link", "")
                    if not url or not title:
                        continue

                    summary = entry.get("summary", entry.get("description", ""))[:500]
                    category = self._detect_category(title, summary)

                    article = {
                        "published_at": published or datetime.utcnow(),
                        "source": source_name,
                        "title": title[:500],
                        "url": url[:1000],
                        "summary": summary,
                        "category": category,
                    }
                    articles.append(article)
                    self._upsert_article(article)

            except Exception as e:
                logger.warning("news_feed_failed", source=source_name, error=str(e))

        self.db.commit()
        logger.info("news_collected", count=len(articles))
        return articles

    def _parse_date(self, entry) -> datetime | None:
        for attr in ("published_parsed", "updated_parsed"):
            parsed = getattr(entry, attr, None)
            if parsed:
                return datetime(*parsed[:6])
        return None

    def _detect_category(self, title: str, summary: str) -> str | None:
        text = f"{title} {summary}".lower()
        for kw in POLITICAL_KEYWORDS:
            if kw in text:
                if kw in ("milei", "decreto", "eleccion", "election"):
                    return "political"
                if kw in ("imf", "fmi"):
                    return "imf"
                if kw in ("cepo", "control cambiario", "capital control"):
                    return "capital_controls"
                if kw in ("impuesto", "tax"):
                    return "tax"
        return "economy"

    def _upsert_article(self, article: dict) -> None:
        stmt = insert(NewsArticle).values(
            published_at=article["published_at"],
            source=article["source"],
            title=article["title"],
            url=article["url"],
            summary=article.get("summary"),
            category=article.get("category"),
            classification="pending",
            sentiment_score=0.0,
            created_at=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_nothing(index_elements=["url"])
        self.db.execute(stmt)
