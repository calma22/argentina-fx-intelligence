# Argentina FX Intelligence

Autonomous macroeconomic analysis system that helps European citizens living in Argentina decide when to exchange EUR into Argentine Pesos.

Every day at **08:00 Argentina time**, the system collects market data, runs forecasts, computes a weighted decision score (0–100), generates an AI explanation, and sends a Telegram notification.

## Features

- **Daily Score (0–100)** with actionable recommendations:
  - `STRONGLY WAIT` (0–39)
  - `WAIT` (40–59)
  - `EXCHANGE PARTIALLY` (60–74)
  - `BUY PESOS` (75–89)
  - `EXCHANGE IMMEDIATELY` (90–100)

- **Data Sources**: ECB, Wise API, ExchangeRate API, INDEC, BCRA (REM + reserves), Yahoo Finance (Merval), country risk feeds, and 7 news RSS sources

- **Forecast Engine**: ARIMA, Prophet, XGBoost ensemble for 7/30/90-day EUR/ARS, inflation, and country risk

- **News AI**: Classifies articles as positive/neutral/negative for the peso; detects political events

- **Purchasing Power Simulator**: Compare immediate, weekly, monthly, and AI-guided exchange strategies

- **Telegram Bot**: Daily score, recommendation, forecasts, and top 3 reasons

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌────────────┐
│  Next.js    │────▶│   FastAPI    │────▶│ PostgreSQL │
│  Dashboard  │     │   Backend    │     │  Database  │
└─────────────┘     └──────┬───────┘     └────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
         Collectors   Forecasts    Telegram
         News AI      Decision     Scheduler
```

## Quick Start (Docker)

### Prerequisites

- Docker & Docker Compose
- (Optional) API keys for enhanced data: Wise, ExchangeRate API, OpenAI, Telegram

### Installation

```bash
git clone <your-repo-url>
cd argentina-fx-intelligence

cp .env.example .env
# Edit .env with your API keys (optional)

docker compose up --build -d
```

### First Run

Trigger the initial data pipeline:

```bash
curl -X POST http://localhost:8000/api/v1/pipeline/run
```

Open the dashboard: **http://localhost:3000**

API documentation: **http://localhost:8000/docs**

## Local Development

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start PostgreSQL (or use Docker for db only)
docker compose up db -d

export DATABASE_URL=postgresql://argfx:argfx_secret@localhost:5432/argentina_fx
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
export NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

### Run Tests

```bash
cd backend
pytest -v --cov=app
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `WISE_API_TOKEN` | No | Wise API for live EUR/ARS rates |
| `EXCHANGERATE_API_KEY` | No | ExchangeRate-API.com key (demo works) |
| `OPENAI_API_KEY` | No | Enables GPT-based news classification |
| `TELEGRAM_BOT_TOKEN` | No | Telegram bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | No | Your Telegram chat ID |
| `DAILY_JOB_HOUR` | No | Scheduler hour (default: 8, Argentina time) |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/v1/dashboard` | Today's score, indicators, forecasts |
| GET | `/api/v1/dashboard/history` | Score history (30 days) |
| POST | `/api/v1/simulation` | Purchasing power simulation |
| POST | `/api/v1/pipeline/run` | Trigger daily data pipeline |

### Simulation Example

```bash
curl -X POST http://localhost:8000/api/v1/simulation \
  -H "Content-Type: application/json" \
  -d '{"monthly_salary_eur": 3000, "months": 12}'
```

## Decision Engine Weights

| Component | Weight |
|-----------|--------|
| Exchange Rate Trend | 25% |
| Inflation Trend | 20% |
| Expected Inflation (REM) | 15% |
| Country Risk | 10% |
| Central Bank Reserves | 10% |
| Political Risk | 10% |
| Market Sentiment | 10% |

## Telegram Setup

1. Create a bot via [@BotFather](https://t.me/BotFather)
2. Get your chat ID via [@userinfobot](https://t.me/userinfobot)
3. Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`
4. Restart the backend

## Database Schema

Tables: `exchange_rates`, `inflation_data`, `inflation_expectations`, `merval_index`, `sovereign_bonds`, `country_risk`, `central_bank_reserves`, `news_articles`, `news_sentiment_daily`, `forecasts`, `daily_scores`, `daily_reports`

Migrations managed via Alembic:

```bash
cd backend
alembic upgrade head
```

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/routes/       # FastAPI endpoints
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/
│   │   │   ├── collectors/   # Data source adapters
│   │   │   ├── forecast/     # ARIMA, Prophet, XGBoost
│   │   │   ├── decision/     # Weighted scoring engine
│   │   │   ├── news/         # RSS + AI classification
│   │   │   ├── simulation/   # Purchasing power tool
│   │   │   └── notifications/# Telegram bot
│   │   └── workers/          # APScheduler daily job
│   ├── alembic/              # Database migrations
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/              # Next.js pages
│       └── components/       # Dashboard UI
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Disclaimer

This system provides informational analysis only. It is **not financial advice**. Exchange rate decisions involve significant risk. Always consult a qualified financial advisor.

## License

MIT
