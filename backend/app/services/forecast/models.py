import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")


class ARIMAForecaster:
    def predict(self, series: pd.Series, horizon: int) -> dict:
        try:
            from statsmodels.tsa.arima.model import ARIMA

            model = ARIMA(series.values, order=(2, 1, 1))
            fitted = model.fit()
            forecast = fitted.forecast(steps=horizon)
            value = float(forecast[-1])
            std = float(np.std(series.values[-30:])) if len(series) >= 30 else float(np.std(series.values))
            return {
                "value": value,
                "lower": value - 1.96 * std,
                "upper": value + 1.96 * std,
            }
        except Exception:
            last = float(series.iloc[-1])
            trend = float(series.iloc[-1] - series.iloc[-min(7, len(series))]) / min(7, len(series))
            value = last + trend * horizon
            return {"value": value, "lower": value * 0.95, "upper": value * 1.05}


class ProphetForecaster:
    def predict(self, series: pd.Series, horizon: int) -> dict:
        try:
            from prophet import Prophet

            df = pd.DataFrame({
                "ds": pd.to_datetime(series.index),
                "y": series.values,
            })
            model = Prophet(
                yearly_seasonality=False,
                weekly_seasonality=False,
                daily_seasonality=False,
            )
            model.fit(df)
            future = model.make_future_dataframe(periods=horizon)
            forecast = model.predict(future)
            value = float(forecast["yhat"].iloc[-1])
            lower = float(forecast["yhat_lower"].iloc[-1])
            upper = float(forecast["yhat_upper"].iloc[-1])
            return {"value": value, "lower": lower, "upper": upper}
        except Exception:
            last = float(series.iloc[-1])
            growth = 0.002 * horizon
            value = last * (1 + growth)
            return {"value": value, "lower": value * 0.93, "upper": value * 1.07}


class XGBoostForecaster:
    def predict(self, series: pd.Series, horizon: int) -> dict:
        try:
            import xgboost as xgb

            values = series.values.astype(float)
            window = 7
            X, y = [], []
            for i in range(window, len(values)):
                X.append(values[i - window : i])
                y.append(values[i])

            if len(X) < 5:
                raise ValueError("insufficient data")

            X = np.array(X)
            y = np.array(y)
            model = xgb.XGBRegressor(
                n_estimators=50,
                max_depth=3,
                learning_rate=0.1,
                verbosity=0,
            )
            model.fit(X, y)

            last_window = values[-window:].reshape(1, -1)
            preds = []
            current = last_window.copy()
            for _ in range(horizon):
                pred = model.predict(current)[0]
                preds.append(pred)
                current = np.roll(current, -1)
                current[0, -1] = pred

            value = float(preds[-1])
            std = float(np.std(preds))
            return {
                "value": value,
                "lower": value - std,
                "upper": value + std,
            }
        except Exception:
            last = float(series.iloc[-1])
            ma = float(series.tail(14).mean())
            value = last * 0.6 + ma * 0.4 + horizon * 0.001 * last
            return {"value": value, "lower": value * 0.94, "upper": value * 1.06}
