import pandas as pd

from app.services.forecast.models import ARIMAForecaster, ProphetForecaster, XGBoostForecaster


def _sample_series():
    dates = pd.date_range("2025-01-01", periods=60, freq="D")
    values = [1000 + i * 2 for i in range(60)]
    return pd.Series(values, index=dates)


def test_arima_forecaster():
    series = _sample_series()
    result = ARIMAForecaster().predict(series, horizon=7)
    assert "value" in result
    assert result["value"] > 0


def test_prophet_forecaster():
    series = _sample_series()
    result = ProphetForecaster().predict(series, horizon=30)
    assert "value" in result
    assert result["value"] > 0


def test_xgboost_forecaster():
    series = _sample_series()
    result = XGBoostForecaster().predict(series, horizon=90)
    assert "value" in result
    assert result["value"] > 0
