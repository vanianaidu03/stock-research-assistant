# Stock Research Assistant
 
A full-stack web app for researching stocks: search any company by name, see its key numbers and price history, read the latest news with sentiment labels, and compare two companies side by side.
 
**Live demo:** https://stock-research-assistant-tau.vercel.app
 
> The backend runs on a free hosting plan and goes to sleep when idle, so the **first search can take up to a minute** while the server wakes up. After that it is fast.
 
## Screenshots
 
| Search and key metrics | Price history |
|---|---|
| ![Search results](docs/search.png) | ![Price history chart](docs/price-chart.png) |
 
| News with sentiment | Compare two stocks |
|---|---|
| ![News cards](docs/news.png) | ![Compare page](docs/compare.png) |
 
## Features
 
- **Search by company name**, not just ticker, with autocomplete suggestions (type "apple" and pick Apple Inc.)
- **Stock overview:** current price, market cap, sector and company name
- **Key metrics:** P/E ratio, EPS, dividend yield and 52-week high and low
- **Interactive price chart** with 1M / 6M / 1Y / 5Y ranges, hover tooltips and a zoom slider
- **Financial overview:** revenue and net income with a bar chart
- **Latest news** as cards with links and **Positive / Negative / Neutral** sentiment badges
- **Compare two companies:** side-by-side table with winner indicators for market cap, revenue and net income, a financial bar chart and a price performance chart (% change)
- **Fast and resilient backend:** results are cached, and the app falls back to alternate data sources when the primary Yahoo Finance call is rate-limited
- **Automated tests** for the API, caching, news filtering, sentiment and the fallback logic
 
## Tech stack
 
| Layer | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS, Recharts, Axios |
| Backend | Python, FastAPI, Pydantic, pandas, yfinance |
| Testing | pytest |
| Hosting | Vercel (frontend), Render (backend) |
 
## How it works
 
```
Browser (React on Vercel)  ->  FastAPI (Render)  ->  Yahoo Finance data (yfinance)
                                   |
                                   +-- in-memory cache (5 to 60 minutes, depending on the data)
```
 
The frontend only talks to the FastAPI backend. The backend fetches and cleans the data, caches it, and returns simple JSON.
 
## API endpoints
 
| Endpoint | Description |
|---|---|
| `GET /search?q=apple` | Find companies by name or ticker |
| `GET /stocks/{ticker}` | Price, market cap, sector, company details |
| `GET /stocks/{ticker}/financials` | Latest annual revenue, gross profit and net income |
| `GET /stocks/{ticker}/metrics` | P/E, EPS, dividend yield, 52-week range |
| `GET /stocks/{ticker}/history?period=1y` | Closing prices (`1mo`, `6mo`, `1y`, `5y`) |
| `GET /stocks/{ticker}/news` | Recent articles with sentiment labels |
| `GET /stocks/compare/{ticker1}/{ticker2}` | Basic details for two stocks |
| `GET /health` | Health check |
 
Interactive API docs are available at `/docs` when the backend is running.
 
## Run it locally
 
You need Python 3.11+ and Node.js 18+.
 
**Backend**
 
```bash
cd backend
python -m venv venv
venv\Scripts\activate          # on macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
 
The API runs at http://127.0.0.1:8000.
 
**Frontend** (in a second terminal)
 
```bash
cd frontend
npm install
npm run dev
```
 
The app runs at http://localhost:5173. It talks to `http://127.0.0.1:8000` by default.
 
**Configuration (optional)**
 
| Variable | Where | Purpose |
|---|---|---|
| `VITE_API_URL` | frontend | Backend address (defaults to `http://127.0.0.1:8000`) |
| `CORS_ORIGINS` | backend | Comma-separated list of allowed frontend addresses |
 
## Run the tests
 
```bash
cd backend
pytest
```
 
The tests use fake Yahoo data, so they run quickly and need no internet connection.
 
## Deployment
 
- **Backend:** Render web service. Root directory `backend`, build command `pip install -r requirements.txt`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- **Frontend:** Vercel project. Root directory `frontend`, with `VITE_API_URL` set to the Render address.
- Both redeploy automatically on every push to GitHub.
 
## Limitations
 
- **Data source:** stock data comes from Yahoo Finance through the unofficial `yfinance` library, so it can occasionally be slow, incomplete or rate-limited. When Yahoo's detailed company call is blocked, some fields (country, website, employee count) are left blank and P/E and EPS are calculated from annual figures, so they can differ slightly from other sites.
- **Sentiment:** news sentiment is a simple keyword-based rule, so it is a rough indicator and sometimes wrong.
- **Free hosting:** the backend sleeps when idle, so the first request after a quiet period is slow.
- **Not financial advice.** This project is for learning and demonstration.
 
## Ideas for improvement
 
- Replace keyword sentiment with a finance-trained model such as FinBERT
- Use an official market-data API for more reliable data
- Watchlist and recent searches
- Docker setup and a CI pipeline
- Dark/light theme toggle and mobile layout polish
 