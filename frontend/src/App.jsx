import { useState } from "react";
import axios from "axios";

import Compare from "./Compare";
import SearchBox from "./SearchBox";
import { resolveSymbol } from "./search";

import {
  BarChart,
  Bar,
  LineChart,
  Line,
  Brush,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const PERIODS = [
  { value: "1mo", label: "1M" },
  { value: "6mo", label: "6M" },
  { value: "1y", label: "1Y" },
  { value: "5y", label: "5Y" },
];

// Formats large numbers as $1.23T / $4.56B / $7.89M
const formatMoney = (n) => {
  if (n === null || n === undefined || Number.isNaN(Number(n))) return "N/A";
  const value = Number(n);
  const abs = Math.abs(value);
  const sign = value < 0 ? "-" : "";

  if (abs >= 1e12) return `${sign}$${(abs / 1e12).toFixed(2)}T`;
  if (abs >= 1e9) return `${sign}$${(abs / 1e9).toFixed(2)}B`;
  return `${sign}$${(abs / 1e6).toFixed(2)}M`;
};

const formatNumber = (n, prefix = "", suffix = "") =>
  n === null || n === undefined ? "N/A" : `${prefix}${Number(n).toFixed(2)}${suffix}`;

const SENTIMENT_STYLES = {
  Positive: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
  Negative: "bg-red-500/20 text-red-300 border-red-500/40",
  Neutral: "bg-slate-500/20 text-slate-300 border-slate-500/40",
};

const formatDate = (iso) => {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? ""
    : d.toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
      });
};

function App() {
  const [view, setView] = useState("search"); // "search" | "compare"
  const [ticker, setTicker] = useState("");
  const [selected, setSelected] = useState(null); // symbol picked from the dropdown
  const [symbol, setSymbol] = useState(""); // last successfully searched ticker
  const [stock, setStock] = useState(null);
  const [financials, setFinancials] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [history, setHistory] = useState(null);
  const [news, setNews] = useState([]);
  const [period, setPeriod] = useState("1y");
  const [historyLoading, setHistoryLoading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const fetchHistory = async (sym, p) => {
    setHistoryLoading(true);
    try {
      const res = await axios.get(`${API_URL}/stocks/${sym}/history`, {
        params: { period: p },
      });
      setHistory(res.data);
    } catch (err) {
      setHistory(null);
    } finally {
      setHistoryLoading(false);
    }
  };

  const fetchStock = async (override) => {
    const raw = ticker.trim();
    // A symbol passed in (or picked from the dropdown) skips the name lookup
    const given = typeof override === "string" ? override : selected;
    if (!raw && !given) return;

    setLoading(true);
    setError("");

    let sym = (given ?? raw).toUpperCase();

    try {
      // Turn a company name into a ticker symbol
      if (!given) sym = await resolveSymbol(API_URL, raw);

      // Required data: if either fails, show an error
      const [stockResponse, financialsResponse] = await Promise.all([
        axios.get(`${API_URL}/stocks/${sym}`),
        axios.get(`${API_URL}/stocks/${sym}/financials`),
      ]);

      setStock(stockResponse.data);
      setFinancials(financialsResponse.data);
      setSymbol(sym);

      // Optional data: a failure here just hides that section
      const [metricsResult, historyResult, newsResult] =
        await Promise.allSettled([
          axios.get(`${API_URL}/stocks/${sym}/metrics`),
          axios.get(`${API_URL}/stocks/${sym}/history`, { params: { period } }),
          axios.get(`${API_URL}/stocks/${sym}/news`),
        ]);

      setMetrics(
        metricsResult.status === "fulfilled" ? metricsResult.value.data : null
      );
      setHistory(
        historyResult.status === "fulfilled" ? historyResult.value.data : null
      );
      setNews(
        newsResult.status === "fulfilled" ? newsResult.value.data : []
      );
    } catch (err) {
      // Clear old results so a previous company doesn't stay on screen
      setStock(null);
      setFinancials(null);
      setMetrics(null);
      setHistory(null);
      setNews([]);
      setSymbol("");

      if (err.response?.status === 404) {
        setError(
          `No stock found for "${given ? sym : raw || sym}". Try the full company name or its ticker.`
        );
      } else if (err.response) {
        setError("The server had a problem. Please try again in a moment.");
      } else {
        setError("Can't reach the backend. Make sure it's running on port 8000.");
      }
    } finally {
      setLoading(false);
    }
  };

  const changePeriod = (p) => {
    setPeriod(p);
    if (symbol) fetchHistory(symbol, p);
  };

  const chartData = financials
    ? [
        { name: "Revenue", value: (financials.revenue ?? 0) / 1e9 },
        { name: "Net Income", value: (financials.net_income ?? 0) / 1e9 },
      ]
    : [];

  const prices = history?.prices ?? [];
  const priceUp =
    prices.length > 1 ? prices[prices.length - 1].close >= prices[0].close : true;
  const lineColor = priceUp ? "#34d399" : "#f87171";

  const metricCards = metrics
    ? [
        { label: "P/E Ratio", value: formatNumber(metrics.pe_ratio), color: "text-cyan-400", border: "border-cyan-500/20" },
        { label: "EPS", value: formatNumber(metrics.eps, "$"), color: "text-green-400", border: "border-green-500/20" },
        { label: "Dividend Yield", value: formatNumber(metrics.dividend_yield, "", "%"), color: "text-purple-400", border: "border-purple-500/20" },
        { label: "52W High", value: formatNumber(metrics.fifty_two_week_high, "$"), color: "text-emerald-400", border: "border-emerald-500/20" },
        { label: "52W Low", value: formatNumber(metrics.fifty_two_week_low, "$"), color: "text-pink-400", border: "border-pink-500/20" },
      ]
    : [];

  return (
    <div className="min-h-screen bg-gradient-to-br from-black via-slate-950 to-blue-950 text-white">
      {/* Hero */}
      <div className="text-center pt-24">
        <h1 className="text-7xl font-black">
          <span className="bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-500 bg-clip-text text-transparent">
            Stock Research
          </span>

          <br />

          <span className="bg-gradient-to-r from-cyan-400 via-pink-500 to-purple-500 bg-clip-text text-transparent animate-pulse">
            Assistant
          </span>
        </h1>

        <p className="mt-5 text-lg text-slate-300 tracking-widest uppercase">
          Research. Compare. Grow.
        </p>
      </div>

      {/* Navigation */}
      <div className="flex justify-center gap-3 mt-10 px-6">
        {[
          { id: "search", label: "Stock Search" },
          { id: "compare", label: "Compare" },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setView(tab.id)}
            className={`px-6 py-3 rounded-xl font-bold border transition-colors ${
              view === tab.id
                ? "bg-cyan-500 text-black border-cyan-500"
                : "bg-white/10 text-slate-300 border-white/20 hover:bg-white/20"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {view === "compare" ? (
        <Compare apiUrl={API_URL} />
      ) : (
      <>
      {/* Search */}
      <div className="max-w-5xl mx-auto mt-16 px-6">
        <div className="bg-white/10 backdrop-blur-xl rounded-3xl border border-white/10 p-8">
          <h2 className="text-2xl font-bold mb-6">Search Stocks</h2>

          <div className="flex gap-4">
            <SearchBox
              apiUrl={API_URL}
              value={ticker}
              placeholder="Search a company, e.g. Apple, Tesla, Microsoft..."
              inputClassName="focus:border-cyan-400"
              onChange={(text) => {
                setTicker(text);
                setSelected(null);
              }}
              onSelect={(item) => {
                setTicker(item.name);
                setSelected(item.symbol);
                fetchStock(item.symbol);
              }}
              onSubmit={() => fetchStock()}
            />

            <button
              onClick={() => fetchStock()}
              disabled={loading}
              className="px-8 py-4 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-black font-bold disabled:opacity-60 disabled:cursor-not-allowed"
            >
              {loading ? "Searching..." : "Search"}
            </button>
          </div>

          {error && (
            <p className="mt-4 text-red-400" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>

      {/* Stock Cards */}
      {stock && (
        <div className="max-w-6xl mx-auto mt-12 px-6">
          <div className="grid md:grid-cols-4 gap-6">
            <div className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-cyan-500/20 hover:scale-110 hover:-translate-y-3 transition-all duration-500 shadow-lg shadow-cyan-500/20 hover:shadow-cyan-400/60">
              <p className="text-slate-400 uppercase tracking-widest text-sm">
                Current Price
              </p>
              <h2 className="text-4xl font-bold text-cyan-400 mt-3">
                {formatNumber(stock.current_price, "$")}
              </h2>
            </div>

            <div className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-green-500/20 hover:scale-110 hover:-translate-y-3 transition-all duration-500 shadow-lg shadow-green-500/20 hover:shadow-green-400/60">
              <p className="text-slate-400 uppercase tracking-widest text-sm">
                Market Cap
              </p>
              <h2 className="text-3xl font-bold text-green-400 mt-3">
                {formatMoney(stock.market_cap)}
              </h2>
            </div>

            <div className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-purple-500/20 hover:scale-110 hover:-translate-y-3 transition-all duration-500 shadow-lg shadow-purple-500/20 hover:shadow-purple-400/60">
              <p className="text-slate-400 uppercase tracking-widest text-sm">
                Sector
              </p>
              <h2 className="text-2xl font-bold text-purple-400 mt-3">
                {stock.sector ?? "N/A"}
              </h2>
            </div>

            <div className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-pink-500/20 hover:scale-110 hover:-translate-y-3 transition-all duration-500 shadow-lg shadow-pink-500/20 hover:shadow-pink-400/60">
              <p className="text-slate-400 uppercase tracking-widest text-sm">
                Company
              </p>
              <h2 className="text-xl font-bold text-pink-400 mt-3">
                {stock.company_name ?? stock.ticker}
              </h2>
            </div>
          </div>
        </div>
      )}

      {/* Key Metrics */}
      {metrics && (
        <div className="max-w-6xl mx-auto mt-12 px-6">
          <h2 className="text-3xl font-bold mb-6">Key Metrics</h2>

          <div className="grid grid-cols-2 md:grid-cols-5 gap-6">
            {metricCards.map((m) => (
              <div
                key={m.label}
                className={`bg-white/10 backdrop-blur-xl rounded-3xl p-6 border ${m.border}`}
              >
                <p className="text-slate-400 uppercase tracking-widest text-xs">
                  {m.label}
                </p>
                <h2 className={`text-2xl font-bold mt-3 ${m.color}`}>
                  {m.value}
                </h2>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Price History */}
      {stock && history && (
        <div className="max-w-6xl mx-auto mt-12 px-6">
          <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
            <h2 className="text-3xl font-bold">Price History</h2>

            <div className="flex gap-2">
              {PERIODS.map((p) => (
                <button
                  key={p.value}
                  onClick={() => changePeriod(p.value)}
                  className={`px-4 py-2 rounded-xl font-bold border transition-colors ${
                    period === p.value
                      ? "bg-cyan-500 text-black border-cyan-500"
                      : "bg-white/10 text-slate-300 border-white/20 hover:bg-white/20"
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          <div
            className={`bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-white/10 transition-opacity ${
              historyLoading ? "opacity-50" : "opacity-100"
            }`}
          >
            <ResponsiveContainer width="100%" height={380}>
              <LineChart key={period} data={prices}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis
                  dataKey="date"
                  stroke="#94a3b8"
                  minTickGap={40}
                  tickFormatter={(d) =>
                    period === "5y" ? d.slice(0, 7) : d.slice(5)
                  }
                />
                <YAxis
                  stroke="#94a3b8"
                  domain={["auto", "auto"]}
                  tickFormatter={(v) => `$${v}`}
                  width={70}
                />
                <Tooltip
                  formatter={(value) => [`$${Number(value).toFixed(2)}`, "Close"]}
                  contentStyle={{
                    background: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: 12,
                    color: "#fff",
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="close"
                  stroke={lineColor}
                  strokeWidth={2}
                  dot={false}
                />
                {/* Drag the handles to zoom into a date range */}
                <Brush
                  dataKey="date"
                  height={30}
                  stroke="#06b6d4"
                  fill="#0f172a"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Latest News */}
      {stock && news.some((n) => n.title) && (
        <div className="max-w-6xl mx-auto mt-12 px-6">
          <h2 className="text-3xl font-bold mb-6">Latest News</h2>

          <div className="grid md:grid-cols-2 gap-6">
            {news
              .filter((n) => n.title)
              .map((item, i) => {
                const sentiment = SENTIMENT_STYLES[item.sentiment]
                  ? item.sentiment
                  : "Neutral";
                const date = formatDate(item.published);

                return (
                  <a
                    key={item.link ?? i}
                    href={item.link ?? undefined}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="block bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-white/10 hover:bg-white/15 hover:-translate-y-1 transition-all duration-300"
                  >
                    <div className="flex items-start justify-between gap-4">
                      <h3 className="text-lg font-semibold leading-snug">
                        {item.title}
                      </h3>
                      <span
                        className={`shrink-0 px-3 py-1 rounded-full text-xs font-bold border ${SENTIMENT_STYLES[sentiment]}`}
                      >
                        {sentiment}
                      </span>
                    </div>

                    {item.summary && (
                      <p className="mt-3 text-slate-400 text-sm line-clamp-3">
                        {item.summary}
                      </p>
                    )}

                    <p className="mt-4 text-xs text-slate-500 uppercase tracking-widest">
                      {item.publisher ?? "Unknown source"}
                      {date && ` • ${date}`}
                    </p>
                  </a>
                );
              })}
          </div>
        </div>
      )}

      {/* Financial Overview */}
      {financials && (
        <div className="max-w-6xl mx-auto mt-12 px-6 pb-20">
          <h2 className="text-3xl font-bold mb-6">Financial Overview</h2>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-emerald-500/20 shadow-lg shadow-emerald-500/20">
              <p className="text-slate-400 uppercase tracking-widest text-sm">
                Revenue
              </p>
              <h2 className="text-3xl font-bold text-emerald-400 mt-3">
                {formatMoney(financials.revenue)}
              </h2>
            </div>

            <div className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-orange-500/20 shadow-lg shadow-orange-500/20">
              <p className="text-slate-400 uppercase tracking-widest text-sm">
                Net Income
              </p>
              <h2 className="text-3xl font-bold text-orange-400 mt-3">
                {formatMoney(financials.net_income)}
              </h2>
            </div>
          </div>

          {/* Financial Chart */}
          <h2 className="text-3xl font-bold mt-12 mb-6">Financial Analytics</h2>

          <div className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-white/10">
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={chartData}>
                <XAxis dataKey="name" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" unit="B" />
                <Tooltip
                  formatter={(value) => [`$${Number(value).toFixed(2)}B`, ""]}
                  contentStyle={{
                    background: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: 12,
                    color: "#fff",
                  }}
                  cursor={{ fill: "rgba(255,255,255,0.05)" }}
                />
                <Bar
                  dataKey="value"
                  fill="#06b6d4"
                  radius={[10, 10, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
      </>
      )}
    </div>
  );
}

export default App;
