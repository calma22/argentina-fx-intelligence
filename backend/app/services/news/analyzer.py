import json
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.logging import get_logger
from app.models.news import NewsArticle, NewsSentimentDaily

logger = get_logger(__name__)

CLASSIFICATION_PROMPT = """Analyze this Argentine economic news headline and summary.
Classify as: positive_peso, neutral, or negative_peso for EUR->ARS exchange decision.
Also assign sentiment_score from -100 (very negative for peso) to +100 (very positive for peso).
Detect political risk events: presidential_decrees, milei_announcements, imf, elections,
capital_controls, tax_changes, currency_regulations.

Respond ONLY with JSON:
{"classification": "positive_peso|neutral|negative_peso", "sentiment_score": 0, "political_event": null, "reason": "brief"}

Headline: {title}
Summary: {summary}
"""


class NewsAnalyzer:
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()

    def analyze_pending(self) -> list[dict]:
        stmt = select(NewsArticle).where(NewsArticle.classification == "pending").limit(50)
        articles = self.db.execute(stmt).scalars().all()
        results = []

        for article in articles:
            analysis = self._analyze_article(article.title, article.summary or "")
            article.classification = analysis["classification"]
            article.sentiment_score = analysis["sentiment_score"]
            if analysis.get("political_event"):
                article.category = analysis["political_event"]
            results.append(analysis)

        self.db.commit()
        return results

    def compute_daily_sentiment(self, target_date: date | None = None) -> dict:
        target = target_date or date.today()
        start = datetime.combine(target, datetime.min.time())
        end = start + timedelta(days=1)

        stmt = select(NewsArticle).where(
            NewsArticle.published_at >= start,
            NewsArticle.published_at < end,
            NewsArticle.classification != "pending",
        )
        articles = self.db.execute(stmt).scalars().all()

        if not articles:
            stmt = select(NewsArticle).order_by(NewsArticle.published_at.desc()).limit(30)
            articles = self.db.execute(stmt).scalars().all()

        positive = sum(1 for a in articles if a.classification == "positive_peso")
        neutral = sum(1 for a in articles if a.classification == "neutral")
        negative = sum(1 for a in articles if a.classification == "negative_peso")

        if articles:
            avg_sentiment = sum(a.sentiment_score for a in articles) / len(articles)
        else:
            avg_sentiment = 0.0

        political_articles = [a for a in articles if a.category in (
            "political", "imf", "capital_controls", "tax"
        )]
        political_risk = min(100, 50 + len(political_articles) * 5 - avg_sentiment * 0.2)

        stmt = insert(NewsSentimentDaily).values(
            date=target,
            sentiment_score=avg_sentiment,
            positive_count=positive,
            neutral_count=neutral,
            negative_count=negative,
            political_risk_score=political_risk,
            created_at=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["date"],
            set_={
                "sentiment_score": avg_sentiment,
                "positive_count": positive,
                "neutral_count": neutral,
                "negative_count": negative,
                "political_risk_score": political_risk,
                "created_at": datetime.utcnow(),
            },
        )
        self.db.execute(stmt)
        self.db.commit()

        return {
            "sentiment_score": avg_sentiment,
            "positive_count": positive,
            "neutral_count": neutral,
            "negative_count": negative,
            "political_risk_score": political_risk,
        }

    def _analyze_article(self, title: str, summary: str) -> dict:
        if self.settings.openai_api_key:
            return self._analyze_with_openai(title, summary)
        return self._analyze_with_rules(title, summary)

    def _analyze_with_openai(self, title: str, summary: str) -> dict:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.settings.openai_api_key)
            prompt = CLASSIFICATION_PROMPT.format(title=title, summary=summary[:300])
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=200,
            )
            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except Exception as e:
            logger.warning("openai_analysis_failed", error=str(e))
            return self._analyze_with_rules(title, summary)

    def _analyze_with_rules(self, title: str, summary: str) -> dict:
        text = f"{title} {summary}".lower()
        score = 0.0
        political_event = None

        positive_words = ["sube reservas", "acuerdo imf", "superavit", "baja inflacion", "dolar barato"]
        negative_words = ["devaluacion", "cepo", "inflacion alta", "crisis", "default", "fuga"]
        political_words = {
            "decreto": "presidential_decrees",
            "milei": "milei_announcements",
            "imf": "imf",
            "fmi": "imf",
            "eleccion": "elections",
            "cepo": "capital_controls",
            "impuesto": "tax_changes",
        }

        for word in positive_words:
            if word in text:
                score += 15
        for word in negative_words:
            if word in text:
                score -= 20
        for word, event in political_words.items():
            if word in text:
                political_event = event
                score -= 10

        score = max(-100, min(100, score))
        if score > 15:
            classification = "positive_peso"
        elif score < -15:
            classification = "negative_peso"
        else:
            classification = "neutral"

        return {
            "classification": classification,
            "sentiment_score": score,
            "political_event": political_event,
            "reason": "rule-based analysis",
        }
