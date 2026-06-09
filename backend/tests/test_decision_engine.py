from datetime import date

from app.models.exchange_rate import ExchangeRate
from app.models.inflation import InflationData, InflationExpectation
from app.models.market import CountryRisk, MervalIndex
from app.models.news import NewsSentimentDaily
from app.models.reserves import CentralBankReserves
from app.services.decision.engine import DecisionEngine, WEIGHTS


def test_weights_sum_to_one():
    assert abs(sum(WEIGHTS.values()) - 1.0) < 0.001


def test_compute_score_returns_valid_range(db_session):
    today = date.today()
    db_session.add(ExchangeRate(date=today, pair="EUR/ARS", rate=1100, source="test"))
    db_session.add(InflationData(date=today, metric_type="monthly", value=2.4, source="test"))
    db_session.add(InflationExpectation(date=today, horizon_months=12, value=30, source="test"))
    db_session.add(CountryRisk(date=today, embi_argentina=1500, country_risk_points=1500, source="test"))
    db_session.add(CentralBankReserves(
        date=today, gross_reserves_usd=28e9, net_reserves_usd=18e9,
        monthly_variation_pct=-1, source="test",
    ))
    db_session.add(NewsSentimentDaily(
        date=today, sentiment_score=10, positive_count=5,
        neutral_count=3, negative_count=2, political_risk_score=45,
    ))
    db_session.add(MervalIndex(date=today, value=1_850_000, daily_change_pct=0.5, source="test"))
    db_session.commit()

    engine = DecisionEngine(db_session)
    result = engine.compute_score(today)

    assert 0 <= result["total_score"] <= 100
    assert result["recommendation"] in [
        "STRONGLY WAIT", "WAIT", "EXCHANGE PARTIALLY", "BUY PESOS", "EXCHANGE IMMEDIATELY"
    ]
    assert 0 <= result["confidence"] <= 100
    assert len(result["top_reasons"]) == 3
    assert result["ai_explanation"]


def test_recommendation_thresholds(db_session):
    engine = DecisionEngine(db_session)
    assert engine._get_recommendation(95) == "EXCHANGE IMMEDIATELY"
    assert engine._get_recommendation(80) == "BUY PESOS"
    assert engine._get_recommendation(65) == "EXCHANGE PARTIALLY"
    assert engine._get_recommendation(50) == "WAIT"
    assert engine._get_recommendation(30) == "STRONGLY WAIT"
