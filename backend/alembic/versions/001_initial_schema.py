"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-06-09

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "exchange_rates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("pair", sa.String(length=20), nullable=False),
        sa.Column("rate", sa.Float(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", "pair", "source", name="uq_exchange_rate"),
    )
    op.create_index("ix_exchange_rates_date", "exchange_rates", ["date"])
    op.create_index("ix_exchange_rates_pair", "exchange_rates", ["pair"])

    op.create_table(
        "inflation_data",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("metric_type", sa.String(length=50), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", "metric_type", "source", name="uq_inflation"),
    )
    op.create_index("ix_inflation_data_date", "inflation_data", ["date"])

    op.create_table(
        "inflation_expectations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("horizon_months", sa.Integer(), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", "horizon_months", name="uq_inflation_expectation"),
    )
    op.create_index("ix_inflation_expectations_date", "inflation_expectations", ["date"])

    op.create_table(
        "merval_index",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("daily_change_pct", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", name="uq_merval_date"),
    )
    op.create_index("ix_merval_index_date", "merval_index", ["date"])

    op.create_table(
        "sovereign_bonds",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("ticker", sa.String(length=20), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("yield_pct", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", "ticker", name="uq_bond_date_ticker"),
    )
    op.create_index("ix_sovereign_bonds_date", "sovereign_bonds", ["date"])

    op.create_table(
        "country_risk",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("embi_argentina", sa.Float(), nullable=False),
        sa.Column("country_risk_points", sa.Float(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", name="uq_country_risk_date"),
    )
    op.create_index("ix_country_risk_date", "country_risk", ["date"])

    op.create_table(
        "central_bank_reserves",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("gross_reserves_usd", sa.Float(), nullable=False),
        sa.Column("net_reserves_usd", sa.Float(), nullable=False),
        sa.Column("monthly_variation_pct", sa.Float(), nullable=True),
        sa.Column("source", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", name="uq_reserves_date"),
    )
    op.create_index("ix_central_bank_reserves_date", "central_bank_reserves", ["date"])

    op.create_table(
        "news_articles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("published_at", sa.DateTime(), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("url", sa.String(length=1000), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("classification", sa.String(length=30), nullable=True),
        sa.Column("sentiment_score", sa.Float(), nullable=True),
        sa.Column("category", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("url"),
    )
    op.create_index("ix_news_articles_published_at", "news_articles", ["published_at"])

    op.create_table(
        "news_sentiment_daily",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("sentiment_score", sa.Float(), nullable=False),
        sa.Column("positive_count", sa.Integer(), nullable=True),
        sa.Column("neutral_count", sa.Integer(), nullable=True),
        sa.Column("negative_count", sa.Integer(), nullable=True),
        sa.Column("political_risk_score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", name="uq_news_sentiment_date"),
    )
    op.create_index("ix_news_sentiment_daily_date", "news_sentiment_daily", ["date"])

    op.create_table(
        "forecasts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("forecast_date", sa.Date(), nullable=False),
        sa.Column("target_date", sa.Date(), nullable=False),
        sa.Column("metric", sa.String(length=50), nullable=False),
        sa.Column("model", sa.String(length=30), nullable=False),
        sa.Column("predicted_value", sa.Float(), nullable=False),
        sa.Column("lower_bound", sa.Float(), nullable=True),
        sa.Column("upper_bound", sa.Float(), nullable=True),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("forecast_date", "target_date", "metric", "model", name="uq_forecast"),
    )
    op.create_index("ix_forecasts_forecast_date", "forecasts", ["forecast_date"])

    op.create_table(
        "daily_scores",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("total_score", sa.Float(), nullable=False),
        sa.Column("recommendation", sa.String(length=30), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("exchange_rate_score", sa.Float(), nullable=False),
        sa.Column("inflation_trend_score", sa.Float(), nullable=False),
        sa.Column("expected_inflation_score", sa.Float(), nullable=False),
        sa.Column("country_risk_score", sa.Float(), nullable=False),
        sa.Column("reserves_score", sa.Float(), nullable=False),
        sa.Column("political_risk_score", sa.Float(), nullable=False),
        sa.Column("market_sentiment_score", sa.Float(), nullable=False),
        sa.Column("top_reasons", sa.Text(), nullable=True),
        sa.Column("ai_explanation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", name="uq_daily_score_date"),
    )
    op.create_index("ix_daily_scores_date", "daily_scores", ["date"])

    op.create_table(
        "daily_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("report_json", sa.Text(), nullable=False),
        sa.Column("notification_sent", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", name="uq_daily_report_date"),
    )
    op.create_index("ix_daily_reports_date", "daily_reports", ["date"])


def downgrade() -> None:
    for table in [
        "daily_reports",
        "daily_scores",
        "forecasts",
        "news_sentiment_daily",
        "news_articles",
        "central_bank_reserves",
        "country_risk",
        "sovereign_bonds",
        "merval_index",
        "inflation_expectations",
        "inflation_data",
        "exchange_rates",
    ]:
        op.drop_table(table)
