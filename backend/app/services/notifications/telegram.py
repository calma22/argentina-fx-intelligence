import httpx

from app.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class TelegramNotifier:
    def __init__(self):
        self.settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.telegram_bot_token and self.settings.telegram_chat_id)

    async def send_daily_report(self, report: dict) -> bool:
        if not self.is_configured:
            logger.warning("telegram_not_configured")
            return False

        message = self._format_message(report)
        return await self._send(message)

    def send_daily_report_sync(self, report: dict) -> bool:
        if not self.is_configured:
            logger.warning("telegram_not_configured")
            return False

        message = self._format_message(report)
        url = f"https://api.telegram.org/bot{self.settings.telegram_bot_token}/sendMessage"
        try:
            with httpx.Client(timeout=15) as client:
                response = client.post(
                    url,
                    json={
                        "chat_id": self.settings.telegram_chat_id,
                        "text": message,
                        "parse_mode": "HTML",
                    },
                )
                response.raise_for_status()
                return True
        except Exception as e:
            logger.error("telegram_send_failed", error=str(e))
            return False

    async def _send(self, message: str) -> bool:
        url = f"https://api.telegram.org/bot{self.settings.telegram_bot_token}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    url,
                    json={
                        "chat_id": self.settings.telegram_chat_id,
                        "text": message,
                        "parse_mode": "HTML",
                    },
                )
                response.raise_for_status()
                return True
        except Exception as e:
            logger.error("telegram_send_failed", error=str(e))
            return False

    def _format_message(self, report: dict) -> str:
        score = report.get("total_score", 0)
        rec = report.get("recommendation", "WAIT")
        confidence = report.get("confidence", 0)
        reasons = report.get("top_reasons", [])
        forecasts = report.get("forecasts", [])

        lines = [
            "<b>🇦🇷 Argentina FX Intelligence</b>",
            "",
            f"<b>Score:</b> {score:.0f}/100",
            f"<b>Recommendation:</b> {rec}",
            f"<b>Confidence:</b> {confidence:.0f}%",
            "",
            "<b>Top 3 Reasons:</b>",
        ]
        for i, reason in enumerate(reasons[:3], 1):
            lines.append(f"{i}. {reason}")

        if forecasts:
            lines.append("")
            lines.append("<b>Forecasts:</b>")
            for f in forecasts:
                horizon = f.get("horizon_days", 0)
                eur_ars = f.get("eur_ars")
                if eur_ars:
                    lines.append(f"  {horizon}d EUR/ARS: {eur_ars:,.0f}")

        return "\n".join(lines)
