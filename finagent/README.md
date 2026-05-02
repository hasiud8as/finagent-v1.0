# FinAgent — AI-Powered Financial Data Agent

> IT Application in Banking and Finance — Midterm Hackathon Project  
> Deadline: 27 May 2026

An end-to-end autonomous financial data pipeline that collects live market data,
cleans and engineers features, produces publication-quality visualisations, and
generates grounded natural-language analysis via the Anthropic Claude API.

---

## Project Structure

```
finagent/
├── .env.example          ← API key template (copy to .env)
├── config.py             ← All settings & constants
├── main.py               ← Pipeline orchestrator (run this)
├── requirements.txt      ← Python dependencies
├── modules/
│   ├── collection.py     ← Phase 1: data collection
│   ├── cleaning.py       ← Phase 2: cleaning + feature engineering
│   ├── visualization.py  ← Phase 3: chart generation
│   └── ai_analysis.py    ← Phase 4: Claude AI analysis
├── data/
│   ├── raw/              ← Raw CSVs saved by collection module
│   └── processed/        ← Cleaned CSVs saved by cleaning module
├── outputs/
│   ├── charts/           ← Generated PNG charts
│   └── reports/          ← AI analysis Markdown reports
└── logs/                 ← Pipeline run logs
```

---

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/<your-team>/finagent.git
cd finagent
pip install -r requirements.txt
```

### 2. Configure API Keys

```bash
cp .env.example .env
# Open .env and add your Anthropic API key
```

### 3. Run the Pipeline

```bash
python main.py
```

All outputs (charts, reports, logs) are written automatically to their
respective directories.

---

## Data Sources

| Source Type | Provider | What We Collect |
|---|---|---|
| **Stock Prices** | Yahoo Finance (`yfinance`) | Daily OHLCV for AAPL, MSFT, NVDA, GOOGL |
| **Macro Indicators** | Yahoo Finance (`yfinance`) | Gold (GC=F), WTI Oil (CL=F), USD/EUR (EURUSD=X) |
| **News Headlines** | Yahoo Finance (built-in) | Recent headlines per ticker |

---

## Pipeline Modules

### Phase 1 — Data Collection (`modules/collection.py`)
- Fetches 1 year of daily OHLCV from Yahoo Finance
- Retrieves commodity & forex macro data
- Collects recent news headlines per ticker
- All raw data saved to `data/raw/`

### Phase 2 — Cleaning & Feature Engineering (`modules/cleaning.py`)
- **Missing values**: forward-fill → back-fill → row drop
- **Duplicates**: detected, logged, removed
- **Type normalisation**: datetime index, numeric coercion
- **Outlier detection**: z-score flagging (|z| > 3.0) on daily returns
- **Feature engineering**:
  - `Daily_Return` — percentage close-to-close change
  - `MA_7`, `MA_30` — rolling mean close
  - `BB_Upper`, `BB_Lower`, `BB_Middle` — Bollinger Bands (20d, ±2σ)
  - `Volatility_30` — annualised 30-day rolling volatility
  - `Cumulative_Return` — buy-and-hold growth of $1

### Phase 3 — Visualisation (`modules/visualization.py`)
| Chart | File |
|---|---|
| Price Trend + Volume Overlay | `chart1_price_volume.png` |
| Correlation Heatmap (daily returns) | `chart2_correlation_heatmap.png` |
| Return Distribution (histogram + KDE) | `chart3_return_distribution.png` |
| Rolling Statistics & Bollinger Bands | `chart4_rolling_stats.png` |
| *(Bonus)* Cumulative Returns Comparison | `chart5_cumulative_returns.png` |

### Phase 4 — AI Analysis (`modules/ai_analysis.py`)
Uses the **Anthropic Claude API** to generate a structured Markdown report
covering:
1. Trend & performance summary per asset
2. Notable events and statistical anomalies
3. Risk commentary (volatility ranking & macro context)
4. Cross-asset comparison and correlation analysis

The LLM receives structured JSON context (prices, returns, volatility,
correlations, headlines) and is instructed to ground all claims in the data.

---

## Configuration (`config.py`)

| Setting | Default | Description |
|---|---|---|
| `STOCK_TICKERS` | `["AAPL","MSFT","NVDA","GOOGL"]` | Assets to track |
| `DATA_PERIOD` | `"1y"` | Historical data window |
| `AI_MODEL` | `claude-3-5-sonnet-20241022` | Claude model |
| `OUTLIER_Z_THRESH` | `3.0` | Z-score outlier threshold |
| `BB_WINDOW` | `20` | Bollinger Band lookback |

---

## API Key Management

- Keys are loaded from a `.env` file using `python-dotenv`
- The `.env` file is listed in `.gitignore` — **never commit it**
- A `.env.example` template is provided for collaborators
- All API calls include error handling for missing / invalid keys

---

## Suggested Git Commit History

```
feat: initialise project structure and config
feat: implement data collection module (collection.py)
test: validate stock and macro data fetching
feat: implement cleaning pipeline and feature engineering
test: verify outlier detection and rolling statistics
feat: implement all 4 required visualisation charts
feat: add bonus cumulative returns chart
feat: integrate Anthropic Claude AI analysis module
docs: add README and docstrings
refactor: clean up logging and error handling
```

---

## Common Evaluator Questions

**Q: Why Yahoo Finance over Alpha Vantage?**  
No API key required, covers stocks and commodities in one library, and provides
built-in news — ideal for a self-contained demo.

**Q: How does the pipeline handle stock splits?**  
`yfinance` is called with `auto_adjust=True`, which automatically adjusts
historical prices for splits and dividends. The cleaning module also flags
large outlier moves (|z| > 3) on daily returns.

**Q: How do you prevent LLM hallucinations?**  
Structured JSON context is injected into the prompt. The model is explicitly
instructed to reference specific numbers and not extrapolate beyond the data.

**Q: How would you scale to 500 assets?**  
Replace sequential fetching with `asyncio`/`httpx` concurrent requests,
store data in a time-series database (TimescaleDB or InfluxDB), and batch
LLM calls with the Anthropic Messages Batches API.

---

## Requirements

- Python 3.10+
- Internet connection (for data collection)
- Anthropic API key (for Phase 4 only)
