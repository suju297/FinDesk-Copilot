# FinDesk Copilot

FinDesk Copilot is a hackathon prototype that combines **LLM-driven financial agents** (via FinRobot/AutoGen), a **Flask API**, and a **Next.js UI** to explore workflows like:
- Market/news driven analysis (“what changed and why?”)
- Stateful risk-analysis Q&A (follow-up questions on the same session)
- Interactive “trading desk” style UI with charts/widgets
- Data experiments: Quant StackExchange scraping + knowledge/RAG prototypes, Kafka/MSK option-stream producer, AWS Timestream ingestion

> Disclaimer: This project is for demos/education only and is **not** investment advice.

## What’s in this repo
- `api/`: Flask backend that wraps FinRobot-style agent flows and utility scrapers
- `FinRobot/`: upstream FinRobot code + demo agent scripts (included in-tree)
- `stockbot/`: Next.js UI (StockBot fork) with interactive charts + panels
- `options_data_streaming/`: Kafka/MSK producer sample for options pricing data
- `modules/db/`: AWS Timestream write example
- `datasets/`: notebooks / data prep
- `FINROBOT_OVERVIEW.md`: a concise explainer of FinRobot + what was built here

## Architecture (Bird's-Eye + C4-Style Views)

### Color legend
- Green = core product/runtime containers
- Blue = UI/client surfaces
- Amber = data stores / files
- Purple = external APIs / platforms
- Red = batch / streaming pipelines

### 1) Bird's-eye repo view
![Bird's-eye repository architecture](docs/architecture/01-birds-eye.png)

### 2) C4-style system context view
![C4-style system context view](docs/architecture/02-system-context.png)

### 3) C4-style container view
![C4-style container view](docs/architecture/03-container-view.png)

### 4) C4-style component view (backend API)
![C4-style backend API component view](docs/architecture/04-backend-components.png)

## Quickstart (local demo)

### 1) Backend API (Flask + FinRobot agents)
**Prereqs:** Python 3.10+ and `pip`.

```bash
python -m venv .venv
source .venv/bin/activate

# Install FinRobot (includes AutoGen + finance data tooling)
pip install -e FinRobot

# API server + HTML parsing for scrapers
pip install flask flask-cors beautifulsoup4
```

#### Configure API keys
The backend reads keys from JSON files **in `api/`** (because the API is typically started from that folder).

```bash
cp api/OAI_CONFIG_LIST.sample api/OAI_CONFIG_LIST
cp api/config_api_keys.sample api/config_api_keys
```

Edit those two files and add your keys (do **not** commit them).

#### Run
```bash
cd api
python app.py
```

Backend should be on `http://127.0.0.1:5000`.

### 2) Frontend UI (Next.js)
**Prereqs:** Node.js 18+ and `pnpm`.

```bash
cd stockbot
cp .env.example .env.local
pnpm install
pnpm dev
```

Add `GROQ_API_KEY` to `stockbot/.env.local` (see `stockbot/.env.example`).

The UI runs on `http://localhost:3000` and calls the backend at `http://127.0.0.1:5000` (hard-coded in `stockbot/components/trading-platform.tsx`).

## Backend endpoints (current)
- `POST /api/market-analysis` → `{ "company": "TSLA" }`
- `POST /api/start-risk-analysis` → `{ "company": "TSLA", "session_id": "any-string" }`
- `POST /api/follow-up-question` → `{ "session_id": "same-string", "question": "..." }`
- `GET /events` → economic calendar scrape
- `GET /healthcheck`

## Notes on experiments
These are prototype scripts; some require AWS credentials or additional libs:
- Quant StackExchange scraping: `api/quant_stackexchange_scraper.py`
- Knowledge/RAG prototype: `api/build_knowledge_graph.py` (requires `llama-index` + an OpenAI key)
- Options Kafka/MSK producer: `options_data_streaming/options_data_producer.py` (AWS + MSK access)
- AWS Timestream writer: `modules/db/send_data_to_timestream.py` (AWS access)
