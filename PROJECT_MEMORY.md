# PROJECT_MEMORY.md

> **Purpose of this file:** Persistent memory to resume *Argentina FX Intelligence* from the latest development state. Read this file first in any future session.

---

## 1. Project identity

| Field | Value |
|-------|-------|
| **Name** | Argentina FX Intelligence |
| **GitHub** | https://github.com/calma22/argentina-fx-intelligence |
| **Owner** | `calma22` (Mattia Calgaro) |
| **Local path** | `C:\Users\calgarom\Desktop\TOOLS\CODICI\Consulente - Cambio` |
| **Primary branch** | `main` |

### User profile (drives product decisions)

- European citizen living in **Argentina**
- Salary in **EUR**, funds on **N26**
- Withdraws ARS when needed, **no conversion costs** on withdrawals
- Goal: **maximize purchasing power** when exchanging EUR → ARS
- Wants **daily actionable recommendation**, not raw rate monitoring

---

## 2. What the system does

Every day (default **08:00 America/Argentina/Buenos_Aires**):

1. Collects exchange rates, inflation, BCRA data, markets, country risk, news
2. Classifies news sentiment (OpenAI if key present, else rule-based)
3. Runs forecasts (ARIMA + Prophet + XGBoost ensemble) for 7/30/90 days
4. Computes weighted score **0–100** and recommendation
5. Generates AI explanation + top 3 reasons
6. Sends **Telegram** notification (when configured)
7. Stores everything in PostgreSQL (growing historical dataset)

### Score → recommendation mapping

| Score | Recommendation |
|-------|----------------|
| 0–39 | `STRONGLY WAIT` |
| 40–59 | `WAIT` |
| 60–74 | `EXCHANGE PARTIALLY` |
| 75–89 | `BUY PESOS` |
| 90–100 | `EXCHANGE IMMEDIATELY` |

### Decision engine weights

| Component | Weight |
|-----------|--------|
| Exchange Rate Trend | 25% |
| Inflation Trend | 20% |
| Expected Inflation (REM) | 15% |
| Country Risk | 10% |
| Central Bank Reserves | 10% |
| Political Risk | 10% |
| Market Sentiment | 10% |

Implementation: `backend/app/services/decision/engine.py`

---

## 3. Architecture evolution (important context)

The project went through **three strategic phases**. Current state is **Phase 3**.

### Phase 1 — Full-stack cloud-ready app (initial build)

- FastAPI backend + Next.js dashboard + PostgreSQL + Docker Compose
- GitHub Actions CI (tests + Docker build)
- Collectors, forecast engine, news AI, simulation tool, Telegram integration
- **Delivered:** complete codebase, 9 passing unit tests

### Phase 2 — GitHub-centric (attempted, partially abandoned)

- User asked to run everything on GitHub
- Added `daily-pipeline.yml` GitHub Actions workflow + `DEPLOY.md`
- **Reality:** GitHub hosts code/CI, not 24/7 apps; VM/cloud needed for dashboard
- **Removed in Phase 3:** `DEPLOY.md`, `.github/workflows/daily-pipeline.yml`

### Phase 3 — 24/7 standalone agent (CURRENT)

- Install on **PC or VM always on**
- Runs as **Windows Service** (`ArgentinaFXAgent`) or **Linux systemd** (`argentina-fx-agent`)
- **Single user config file:** `config.json` (API keys + Telegram + schedule only)
- Embedded PostgreSQL on Windows (portable in `.tools/`), system PostgreSQL on Linux
- Optional local API at `http://localhost:8000` and optional Next.js dashboard at `:3000`
- User will test on VM; **Telegram config pending** (to do together)

---

## 4. Current architecture diagram

```
┌─────────────────────────────────────────────────────────────┐
│  PC / VM 24h                                                │
│                                                             │
│  install-agent.ps1 / install-agent.sh                       │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────────┐    config.json (API + Telegram)      │
│  │  agent/runner.py │◄───────────────────────────────────  │
│  │  (Windows Svc /  │                                       │
│  │   systemd)       │                                       │
│  └────────┬─────────┘                                       │
│           │                                                 │
│     ┌─────┴─────┬──────────────┬─────────────┐              │
│     ▼           ▼              ▼             ▼              │
│  PostgreSQL  FastAPI      APScheduler    Telegram          │
│  (.tools/    (uvicorn)    (08:00 ART)    notifier          │
│   pgdata)         │                                         │
│                   ▼                                         │
│            DailyPipeline                                    │
│     collect → news → forecast → score → notify              │
└─────────────────────────────────────────────────────────────┘

Optional: frontend/ (Next.js dashboard) via start-local.ps1
```

---

## 5. Technology stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, APScheduler |
| Forecasting | statsmodels (ARIMA), Prophet, XGBoost, scikit-learn |
| Database | PostgreSQL 16 |
| Frontend (optional) | Next.js 15, React 19, TypeScript, Tailwind, Recharts |
| Notifications | Telegram Bot API (`python-telegram-bot` / httpx) |
| News | RSS (feedparser) + OpenAI gpt-4o-mini or rule-based fallback |
| Windows service | NSSM 2.24 (downloaded to `.tools/nssm/`) |
| Linux service | systemd unit |
| CI | GitHub Actions (`.github/workflows/ci.yml`) |
| Containerization | Docker Compose (optional, user machine had no Docker) |

---

## 6. Repository structure

```
argentina-fx-intelligence/
├── PROJECT_MEMORY.md          ← THIS FILE
├── README.md                  ← User-facing install guide (agent-focused)
├── config.example.json        ← Template for user config (committed)
├── config.json                ← User secrets (GITIGNORED — not in repo)
│
├── agent/                     ← 24/7 agent entry point
│   ├── runner.py              ← Main process: PG + migrations + uvicorn
│   ├── config_loader.py       ← Loads config.json → env vars
│   └── postgres_manager.py    ← Start embedded/system PostgreSQL
│
├── install-agent.ps1          ← Windows installer (requires Admin)
├── uninstall-agent.ps1
├── install-agent.sh           ← Linux/VM installer
├── uninstall-agent.sh
├── setup-agent.ps1            ← Deps only: PG portable + Python venv
├── setup-local.ps1            ← Full local dev deps (+ Node.js)
├── start-local.ps1            ← Manual dev start (no service)
├── publish-to-github.ps1      ← Legacy helper
│
├── backend/
│   ├── app/
│   │   ├── main.py            ← FastAPI app + scheduler lifespan
│   │   ├── config.py          ← Settings; bootstraps config.json
│   │   ├── api/routes/        ← dashboard, simulation, pipeline, health
│   │   ├── models/            ← SQLAlchemy models (12 tables)
│   │   ├── schemas/           ← Pydantic response models
│   │   ├── services/
│   │   │   ├── collectors/    ← ECB, Wise, ExchangeRate, INDEC, BCRA, markets
│   │   │   ├── forecast/      ← ARIMA, Prophet, XGBoost, ensemble
│   │   │   ├── decision/      ← Weighted scoring engine
│   │   │   ├── news/          ← RSS collector + AI/rule analyzer
│   │   │   ├── simulation/    ← Purchasing power simulator
│   │   │   ├── notifications/ ← TelegramNotifier
│   │   │   └── pipeline.py    ← DailyPipeline orchestrator
│   │   └── workers/scheduler.py
│   ├── alembic/versions/001_initial_schema.py
│   ├── scripts/
│   │   ├── run_daily_pipeline.py
│   │   └── seed_data.py
│   ├── tests/                 ← 9 tests, all passing (pytest + sqlite)
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                  ← Optional dashboard
│   └── src/components/        ← ScoreCard, IndicatorGrid, ForecastPanel, etc.
│
├── docker-compose.yml         ← Optional; user did not have Docker installed
├── .github/workflows/ci.yml
└── logs/                      ← agent.log, service logs (GITIGNORED)
```

---

## 7. Configuration model

### User-facing: `config.json` (only file user should edit)

```json
{
  "wise_api_token": "",
  "exchangerate_api_key": "",
  "openai_api_key": "",
  "telegram_bot_token": "",
  "telegram_chat_id": "",
  "schedule": {
    "hour": 8,
    "minute": 0,
    "timezone": "America/Argentina/Buenos_Aires"
  }
}
```

**Search order for config.json:**
1. `$ARGFX_CONFIG` env var
2. `<project_root>/config.json`
3. Windows: `%PROGRAMDATA%/ArgentinaFX/config.json`
4. Linux: `/etc/argentina-fx/config.json`

Loaded by `agent/config_loader.py` → mapped to env vars → `app/config.py` Settings.

### Internal defaults (not user-configurable)

| Setting | Default |
|---------|---------|
| `DATABASE_URL` | `postgresql://argfx@localhost:5432/argentina_fx` |
| `API_PORT` | `8000` |
| `LOG_LEVEL` | `INFO` |

### Legacy `.env` / `.env.example`

Still present for Docker/dev manual runs. Agent mode uses `config.json` instead.

---

## 8. Data sources and fallbacks

| Collector | File | Sources | Fallback if API/key missing |
|-----------|------|---------|-------------------------------|
| ECB | `collectors/ecb.py` | ECB data API | Skips silently |
| ExchangeRate API | `collectors/exchangerate_api.py` | exchangerate-api.com | Uses `demo` key |
| Wise | `collectors/wise.py` | Wise API | Skipped if no token |
| INDEC | `collectors/indec.py` | datos.gob.ar series | Hardcoded fallback values |
| BCRA | `collectors/bcra.py` | BCRA API v2.0 | Hardcoded REM + reserves |
| Markets | `collectors/markets.py` | Yahoo Merval, riesgopais | Hardcoded bond/risk values |
| News | `news/collector.py` | 7 RSS feeds | Continues on feed failure |
| News AI | `news/analyzer.py` | OpenAI gpt-4o-mini | Rule-based keyword scoring |

**News RSS sources:** Reuters AR, Financial Times, Bloomberg, Buenos Aires Times, Ambito, La Nación Economía, Infobae Economía.

---

## 9. Database schema (PostgreSQL)

Migration: `backend/alembic/versions/001_initial_schema.py`

| Table | Purpose |
|-------|---------|
| `exchange_rates` | Daily EUR/USD, EUR/ARS, USD/ARS by source |
| `inflation_data` | monthly, yearly, core from INDEC |
| `inflation_expectations` | BCRA REM 1/3/6/12 months |
| `merval_index` | S&P Merval daily |
| `sovereign_bonds` | AL30, GD30, AL35 prices |
| `country_risk` | EMBI + country risk points |
| `central_bank_reserves` | Gross/net reserves, monthly variation |
| `news_articles` | Collected articles + classification |
| `news_sentiment_daily` | Daily aggregated sentiment + political risk |
| `forecasts` | Per model/metric/horizon predictions |
| `daily_scores` | Score components + recommendation + explanation |
| `daily_reports` | Full JSON report per day |

Upserts use `index_elements=[...]` (not named constraints) for SQLite test compatibility.

---

## 10. API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/v1/dashboard` | Today's score, indicators, forecasts, explanation |
| GET | `/api/v1/dashboard/history?days=30` | Score history |
| POST | `/api/v1/simulation` | Purchasing power simulation (`monthly_salary_eur`, `months`) |
| POST | `/api/v1/pipeline/run` | Trigger pipeline (`async_run=true` default) |
| GET | `/docs` | OpenAPI Swagger UI |

---

## 11. Daily pipeline flow

`backend/app/services/pipeline.py` → `DailyPipeline.run()`:

1. `DataCollectionOrchestrator.run_all()` — all collectors
2. `NewsCollector.collect()` — RSS articles
3. `NewsAnalyzer.analyze_pending()` + `compute_daily_sentiment()`
4. `ForecastEngine.run_all()` — ARIMA/Prophet/XGBoost + ensemble; bootstraps synthetic series if < 10 data points
5. `DecisionEngine.compute_score()` — weighted score + save to `daily_scores`
6. Save `daily_reports` JSON
7. `TelegramNotifier.send_daily_report_sync()` — if tokens configured

Scheduler: `backend/app/workers/scheduler.py` — APScheduler cron in FastAPI lifespan.
Disable in tests: `DISABLE_SCHEDULER=1`.

---

## 12. Installation modes

### A. Production agent — Windows (recommended for user)

```powershell
# Prerequisites: Python 3.12+, PowerShell as Administrator
git clone https://github.com/calma22/argentina-fx-intelligence.git
cd argentina-fx-intelligence
copy config.example.json config.json
# Edit config.json (Telegram + optional APIs)
.\install-agent.ps1
```

Creates Windows Service **`ArgentinaFXAgent`** via NSSM, auto-start on boot.
Logs: `logs/agent.log`, `logs/service-stdout.log`, `logs/service-stderr.log`

Service commands:
```powershell
.\.tools\nssm\nssm.exe restart ArgentinaFXAgent
Get-Service ArgentinaFXAgent
```

### B. Production agent — Linux VM

```bash
git clone https://github.com/calma22/argentina-fx-intelligence.git
cd argentina-fx-intelligence
cp config.example.json config.json
nano config.json
chmod +x install-agent.sh && sudo ./install-agent.sh
```

Service: `argentina-fx-agent` (systemd)

### C. Development / manual (tested on user Windows machine)

```powershell
.\setup-local.ps1      # Downloads PG portable + Node + Python venv
.\start-local.ps1      # Starts PG, backend, frontend, runs pipeline
```

User successfully ran this mode locally:
- Backend: http://localhost:8000 (healthy)
- Frontend: http://localhost:3000 (HTTP 200)
- First score: **46/100 → WAIT**

### D. Docker (available but not used on user machine)

```bash
docker compose up --build -d
```

User's PC did **not** have Docker in PATH.

---

## 13. Testing

```bash
cd backend
pytest -v --cov=app
```

**9 tests, all passing:**
- `tests/test_api.py` — health, root, simulation
- `tests/test_decision_engine.py` — weights, score range, recommendation thresholds
- `tests/test_forecast.py` — ARIMA, Prophet, XGBoost

Test DB: SQLite in-memory (`tests/conftest.py`), scheduler disabled.

---

## 14. Git commit history

```
d291776 Update frontend TypeScript config from local Next.js build.
2e73f3a Refactor as 24/7 standalone agent with Windows/Linux service installers.
dafd5d3 Add PowerShell script to publish repository to GitHub.
94cf82b Initial commit: Argentina FX Intelligence full-stack application.
```

---

## 15. User environment notes (session-specific)

| Item | Status |
|------|--------|
| OS | Windows 10/11 (`win32 10.0.26200`) |
| Python | 3.12.10 installed |
| Node.js | Not system-installed; portable in `.tools/node/` |
| Docker | Not installed |
| Git/GitHub CLI | Not in PATH; portable in `.tools/git/`, `.tools/bin/gh.exe` |
| GitHub auth | Worked via device login; repo pushed successfully |
| PostgreSQL | Portable 16.6 in `.tools/postgres/`, data in `.tools/pgdata/` |
| NSSM | Downloaded to `.tools/nssm/` on install-agent.ps1 run |

Portable tools live in `.tools/` (gitignored).

---

## 16. Rejected / deferred approaches

| Approach | Why rejected |
|----------|--------------|
| **GitHub Actions daily pipeline** | User wanted local 24/7 agent, not cloud cron |
| **Cloud deploy (Neon + Render + Vercel)** | User preferred VM/PC install |
| **Apple Shortcuts alone** | Cannot run 24/7, no ML, no persistent DB; OK only as optional trigger calling local API |
| **Docker on user PC** | Docker not installed |

---

## 17. Pending work / next steps

### Immediate (user said "lo proverò")

- [ ] User tests `install-agent.ps1` on VM or dedicated PC
- [ ] **Configure Telegram together** — only missing user-facing setup
  - BotFather → `telegram_bot_token`
  - userinfobot → `telegram_chat_id`
  - Restart service after editing `config.json`

### Potential future enhancements

- [ ] macOS launchd installer (`install-agent-macos.sh`)
- [ ] Apple Shortcut as **remote trigger** calling `POST /api/v1/pipeline/run` on VM
- [ ] Installer bundles Python if not present (currently requires Python 3.12+)
- [ ] System tray icon / status GUI (user asked for background/service only)
- [ ] Push `config.json` changes to git remote after user testing (no secrets in repo)
- [ ] Improve EUR/ARS rate display on dashboard (was `null` in first run — ECB may not return ARS pair)
- [ ] `npm audit fix` for frontend vulnerabilities (1 moderate, 1 critical noted during install)

---

## 18. Telegram integration details

File: `backend/app/services/notifications/telegram.py`

- Sync send via httpx (used in pipeline)
- Async method also available
- Skips silently with log warning if `TELEGRAM_BOT_TOKEN` or `TELEGRAM_CHAT_ID` empty
- Message format: score, recommendation, confidence, top 3 reasons, 7/30/90d EUR/ARS forecasts
- HTML parse mode

---

## 19. Simulation tool

`POST /api/v1/simulation` with `{ "monthly_salary_eur": 3000, "months": 12 }`

Compares 4 strategies:
1. **Immediate** — exchange all at start
2. **Weekly** — exchange salary/4 per week
3. **Monthly** — exchange full salary monthly
4. **AI Recommendations** — exchange based on daily score thresholds (≥75 full, ≥60 50%, ≥40 20%)

Uses historical rates from DB or synthetic bootstrap if empty.

Frontend UI: `frontend/src/components/SimulationTool.tsx`

---

## 20. Key files to read when resuming development

| Task | Start here |
|------|------------|
| Change scoring logic | `backend/app/services/decision/engine.py` |
| Add data source | `backend/app/services/collectors/` + register in `orchestrator.py` |
| Change notification | `backend/app/services/notifications/telegram.py` |
| Change schedule | `config.json` → `schedule` block |
| Agent startup issues | `agent/runner.py`, `logs/agent.log` |
| Service install issues | `install-agent.ps1`, `.tools/nssm/` |
| DB schema change | New Alembic migration in `backend/alembic/versions/` |
| Dashboard UI | `frontend/src/app/page.tsx` + components |

---

## 21. Quick resume commands

```powershell
# Clone fresh
git clone https://github.com/calma22/argentina-fx-intelligence.git
cd argentina-fx-intelligence

# Dev mode (manual)
.\setup-local.ps1
.\start-local.ps1

# Production agent (Admin PowerShell)
copy config.example.json config.json
.\install-agent.ps1

# Run tests
cd backend
.\venv\Scripts\pytest -v

# Manual pipeline trigger
curl -X POST http://localhost:8000/api/v1/pipeline/run?async_run=false

# Check today's score
curl http://localhost:8000/api/v1/dashboard
```

---

## 22. Disclaimer (product)

System provides informational analysis only — **not financial advice**. Stated in README and frontend footer.

---

*Last updated: 2026-06-09 — after Phase 3 agent refactor pushed to GitHub (`d291776`).*
