# Argentina FX Intelligence

Agente autonomo per decidere quando cambiare **EUR → ARS**.
Si installa su un PC o VM sempre accesa e ogni mattina alle **08:00 (ora Argentina)**:

1. Raccoglie dati economici e finanziari
2. Calcola un punteggio 0–100
3. Ti invia la raccomandazione su **Telegram**

Funziona in background come **servizio Windows** o **daemon Linux** — nessun cloud richiesto.

## Raccomandazioni

| Punteggio | Azione |
|-----------|--------|
| 0–39 | **STRONGLY WAIT** |
| 40–59 | **WAIT** |
| 60–74 | **EXCHANGE PARTIALLY** |
| 75–89 | **BUY PESOS** |
| 90–100 | **EXCHANGE IMMEDIATELY** |

## Requisiti

- **Windows 10/11** o **Linux** (VM consigliata per 24/7)
- **Python 3.12+** installato
- Connessione internet
- Account Telegram (per le notifiche)

## Installazione Windows (PC o VM)

### 1. Clona il repository

```powershell
git clone https://github.com/calma22/argentina-fx-intelligence.git
cd argentina-fx-intelligence
```

### 2. Configura API e Telegram

```powershell
copy config.example.json config.json
notepad config.json
```

Compila solo questi campi:

```json
{
  "wise_api_token": "opzionale",
  "exchangerate_api_key": "opzionale",
  "openai_api_key": "opzionale",
  "telegram_bot_token": "OBBLIGATORIO per notifiche",
  "telegram_chat_id": "OBBLIGATORIO per notifiche",
  "schedule": {
    "hour": 8,
    "minute": 0,
    "timezone": "America/Argentina/Buenos_Aires"
  }
}
```

### 3. Installa come servizio Windows

Apri **PowerShell come Amministratore**:

```powershell
cd argentina-fx-intelligence
.\install-agent.ps1
```

Il servizio `ArgentinaFXAgent`:
- Si avvia automaticamente ad ogni boot
- Gira in background senza finestra
- Include PostgreSQL integrato (nessuna installazione separata)

### 4. Verifica

```powershell
Get-Service ArgentinaFXAgent
curl http://localhost:8000/health
```

Log in `logs\agent.log`

## Installazione Linux (VM 24/7)

```bash
git clone https://github.com/calma22/argentina-fx-intelligence.git
cd argentina-fx-intelligence
cp config.example.json config.json
nano config.json   # inserisci API e Telegram

chmod +x install-agent.sh
sudo ./install-agent.sh
```

Comandi utili:

```bash
sudo systemctl status argentina-fx-agent
sudo systemctl restart argentina-fx-agent
sudo journalctl -u argentina-fx-agent -f
```

## Configurazione Telegram

1. Crea un bot con [@BotFather](https://t.me/BotFather) → copia il **token**
2. Ottieni il tuo **chat ID** con [@userinfobot](https://t.me/userinfobot)
3. Inseriscili in `config.json`
4. Riavvia il servizio:

```powershell
# Windows
.\.tools\nssm\nssm.exe restart ArgentinaFXAgent

# Linux
sudo systemctl restart argentina-fx-agent
```

## Cosa ricevi ogni mattina su Telegram

```
🇦🇷 Argentina FX Intelligence

Score: 78/100
Recommendation: BUY PESOS
Confidence: 82%

Top 3 Reasons:
1. Exchange Rate Trend is favorable...
2. Inflation Trend is favorable...
3. ...

Forecasts:
  7d EUR/ARS: 1,450
  30d EUR/ARS: 1,495
```

## API locale (opzionale)

Il servizio espone un'API locale per consultare dati e storico:

- http://localhost:8000/docs
- http://localhost:8000/api/v1/dashboard

## Disinstallazione

```powershell
# Windows (come Amministratore)
.\uninstall-agent.ps1
```

```bash
# Linux
sudo ./uninstall-agent.sh
```

## Struttura

```
├── config.json          ← unica configurazione utente (API + Telegram)
├── agent/
│   ├── runner.py        ← processo principale 24/7
│   └── postgres_manager.py
├── backend/             ← motore analisi, scheduler, Telegram
├── install-agent.ps1    ← installer Windows
├── install-agent.sh     ← installer Linux
└── logs/                ← log dell'agente
```

## Dashboard web (opzionale)

Per il dashboard grafico su http://localhost:3000, usa `setup-local.ps1` e `start-local.ps1` (richiede Node.js). L'agente funziona anche senza.

## Disclaimer

Solo a scopo informativo. Non è consulenza finanziaria.
