from app.services.collectors.base import BaseCollector
from app.services.collectors.bcra import BCRACollector
from app.services.collectors.ecb import ECBCollector
from app.services.collectors.exchangerate_api import ExchangeRateAPICollector
from app.services.collectors.indec import INDECCollector
from app.services.collectors.markets import MarketsCollector
from app.services.collectors.wise import WiseCollector

__all__ = [
    "BaseCollector",
    "ECBCollector",
    "WiseCollector",
    "ExchangeRateAPICollector",
    "INDECCollector",
    "BCRACollector",
    "MarketsCollector",
]
