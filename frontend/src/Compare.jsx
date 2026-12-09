import { useState } from "react";
import axios from "axios";

import SearchBox from "./SearchBox";
import { resolveSymbol } from "./search";

import {
  BarChart,
  Bar,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

const PERIODS = [
  { value: "1mo", label: "1M" },
  { value: "6mo", label: "6M" },
  { value: "1y", label: "1Y" },
  { value: "5y", label: "5Y" },
];

const COLOR_A = "#22d3ee"; // cyan
const COLOR_B = "#f472b6"; // pink

const tooltipStyle = {
  background: "#0f172a",
  border: "1px solid #334155",
  borderRadius: 12,
  color: "#fff",
};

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
  n === null || n === undefined
    ? "N/A"
    : `${prefix}${Number(n).toFixed(2)}${suffix}`;

// "a" or "b" for the higher value; null if either is missing or they tie
const winnerOf = (va, vb) => {
  if (va === null || va === undefined || vb === null || vb === undefined) {
    return null;
  }
  if (va === vb) return null;
  return va > vb ? "a" : "b";
};

// Percent change since the first shared date, so two prices can share a chart
const buildPerformance = (historyA, historyB) => {
  if (!historyA?.prices?.length || !historyB?.prices?.length) return [];

  const closeB = new Map(historyB.prices.map((p) => [p.date, p.close]));
  const shared = historyA.prices.filter((p) => closeB.has(p.date));
  if (!shared.length) return [];

  const baseA = shared[0].close;
  const baseB = closeB.get(shared[0].date);

  return shared.map((p) => ({
    date: p.date,
    a: Number(((p.close / baseA - 1) * 100).toFixed(2)),
    b: Number(((closeB.get(p.date) / baseB - 1) * 100).toFixed(2)),
  }));
};

const dataOf = (result) =>
  result.status === "fulfilled" ? result.value.data : null;

function Compare({ apiUrl }) {
  const [inputA, setInputA] = useState("");
  const [inputB, setInputB] = useState("");
  const [selA, setSelA] = useState(null); // symbols picked from the dropdowns
  const [selB, setSelB] = useState(null);
  const [result, setResult] = useState(null);
  const [histories, setHistories] = useState({ a: null, b: null });
  const [period, setPeriod] = useState("1y");
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");

  const loadRequired = (sym) =>
    Promise.all([
      axios.get(`${apiUrl}/stocks/${sym}`),
      axios.get(`${apiUrl}/stocks/${sym}/financials`),
    ]);

  const loadOptional = (sym, p) =>
    Promise.allSettled([
      axios.get(`${apiUrl}/stocks/${sym}/metrics`),
      axios.get(`${apiUrl}/stocks/${sym}/history`, { params: { period: p } }),
    ]);

  const compare = async () => {
    const rawA = inputA.trim();
    const rawB = inputB.trim();

    if (!rawA || !rawB) {
      setError("Enter two companies to compare.");
      return;
    }

    setLoading(true);
    setError("");

    let a = rawA.toUpperCase();
    let b = rawB.toUpperCase();

    try {
      // Turn company names into tickers (skipped if picked from the list)
      const [symA, symB] = await Promise.all([
        selA ?? resolveSymbol(apiUrl, rawA),
        selB ?? resolveSymbol(apiUrl, rawB),
      ]);
      a = symA.toUpperCase();
      b = symB.toUpperCase();

      if (a === b) {
        setError("Pick two different companies.");
        return;
      }

      const [[stockA, finA], [stockB, finB]] = await Promise.all([
        loadRequired(a),
        loadRequired(b),
      ]);

      // Optional data: a failure just leaves that part blank
      const [[metA, histA], [metB, histB]] = await Promise.all([
        loadOptional(a, period),
        loadOptional(b, period),
      ]);

      setResult({
        a: { symbol: a, stock: stockA.data, financials: finA.data, metrics: dataOf(metA) },
        b: { symbol: b, stock: stockB.data, financials: finB.data, metrics: dataOf(metB) },
      });
      setHistories({ a: dataOf(histA), b: dataOf(histB) });
    } catch (err) {
      setResult(null);
      setHistories({ a: null, b: null });

      // Work out which ticker failed from the request URL
      const url = err.config?.url ?? "";
      const failed = url.split("/stocks/")[1]?.split(/[/?]/)[0];

      if (err.response?.status === 404) {
        setError(
          `No stock found for "${failed ?? "one of the tickers"}". Check the ticker symbol.`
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

  const changePeriod = async (p) => {
    setPeriod(p);
    if (!result) return;

    setHistoryLoading(true);
    const [ra, rb] = await Promise.allSettled([
      axios.get(`${apiUrl}/stocks/${result.a.symbol}/history`, { params: { period: p } }),
      axios.get(`${apiUrl}/stocks/${result.b.symbol}/history`, { params: { period: p } }),
    ]);
    setHistories({ a: dataOf(ra), b: dataOf(rb) });
    setHistoryLoading(false);
  };

  // Table rows. "winner" rows mark the higher value.
  const text = (v) => v ?? "N/A";
  const rows = result
    ? [
        { label: "Company", va: result.a.stock.company_name, vb: result.b.stock.company_name, fmt: text },
        { label: "Sector", va: result.a.stock.sector, vb: result.b.stock.sector, fmt: text },
        { label: "Current Price", va: result.a.stock.current_price, vb: result.b.stock.current_price, fmt: (n) => formatNumber(n, "$") },
        { label: "Market Cap", va: result.a.stock.market_cap, vb: result.b.stock.market_cap, fmt: formatMoney, winner: true },
        { label: "Revenue", va: result.a.financials.revenue, vb: result.b.financials.revenue, fmt: formatMoney, winner: true },
        { label: "Net Income", va: result.a.financials.net_income, vb: result.b.financials.net_income, fmt: formatMoney, winner: true },
        { label: "P/E Ratio", va: result.a.metrics?.pe_ratio, vb: result.b.metrics?.pe_ratio, fmt: (n) => formatNumber(n) },
        { label: "EPS", va: result.a.metrics?.eps, vb: result.b.metrics?.eps, fmt: (n) => formatNumber(n, "$") },
        { label: "Dividend Yield", va: result.a.metrics?.dividend_yield, vb: result.b.metrics?.dividend_yield, fmt: (n) => formatNumber(n, "", "%") },
        { label: "52W High", va: result.a.metrics?.fifty_two_week_high, vb: result.b.metrics?.fifty_two_week_high, fmt: (n) => formatNumber(n, "$") },
        { label: "52W Low", va: result.a.metrics?.fifty_two_week_low, vb: result.b.metrics?.fifty_two_week_low, fmt: (n) => formatNumber(n, "$") },
      ]
    : [];

  const winners = rows
    .filter((r) => r.winner)
    .map((r) => winnerOf(r.va, r.vb))
    .filter(Boolean);
  const winsA = winners.filter((w) => w === "a").length;
  const winsB = winners.filter((w) => w === "b").length;

  let summary = "";
  if (result && winners.length) {
    if (winsA === winsB) {
      summary = `${result.a.symbol} and ${result.b.symbol} are even: ${winsA} win each.`;
    } else {
      const lead = winsA > winsB ? result.a.symbol : result.b.symbol;
      summary = `${lead} leads on ${Math.max(winsA, winsB)} of ${winners.length} measures (market cap, revenue, net income).`;
    }
  }

  const barData = result
    ? [
        {
          name: "Revenue",
          a: (result.a.financials.revenue ?? 0) / 1e9,
          b: (result.b.financials.revenue ?? 0) / 1e9,
        },
        {
          name: "Net Income",
          a: (result.a.financials.net_income ?? 0) / 1e9,
          b: (result.b.financials.net_income ?? 0) / 1e9,
        },
      ]
    : [];

  const performance = buildPerformance(histories.a, histories.b);

  return (
    <div className="max-w-6xl mx-auto mt-10 px-6 pb-20">
      {/* Inputs */}
      <div className="bg-white/10 backdrop-blur-xl rounded-3xl border border-white/10 p-8">
        <h2 className="text-2xl font-bold mb-6">Compare Stocks</h2>

        <div className="flex flex-col md:flex-row gap-4">
          <SearchBox
            apiUrl={apiUrl}
            value={inputA}
            placeholder="First company (e.g. Apple)"
            inputClassName="focus:border-cyan-400"
            onChange={(text) => {
              setInputA(text);
              setSelA(null);
            }}
            onSelect={(item) => {
              setInputA(item.name);
              setSelA(item.symbol);
            }}
            onSubmit={compare}
          />

          <SearchBox
            apiUrl={apiUrl}
            value={inputB}
            placeholder="Second company (e.g. Microsoft)"
            inputClassName="focus:border-pink-400"
            onChange={(text) => {
              setInputB(text);
              setSelB(null);
            }}
            onSelect={(item) => {
              setInputB(item.name);
              setSelB(item.symbol);
            }}
            onSubmit={compare}
          />

          <button
            onClick={compare}
            disabled={loading}
            className="px-8 py-4 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-black font-bold disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {loading ? "Comparing..." : "Compare"}
          </button>
        </div>

        {error && (
          <p className="mt-4 text-red-400" role="alert">
            {error}
          </p>
        )}
      </div>

      {result && (
        <>
          {/* Header cards */}
          <div className="grid md:grid-cols-2 gap-6 mt-12">
            {[
              ["a", COLOR_A],
              ["b", COLOR_B],
            ].map(([key, color]) => {
              const d = result[key];
              return (
                <div
                  key={key}
                  className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border"
                  style={{ borderColor: `${color}55` }}
                >
                  <p className="text-slate-400 uppercase tracking-widest text-sm">
                    {d.stock.sector ?? "Stock"}
                  </p>
                  <h3 className="text-3xl font-bold mt-1" style={{ color }}>
                    {d.symbol}
                  </h3>
                  <p className="text-slate-300">
                    {d.stock.company_name ?? d.symbol}
                  </p>
                  <p className="text-4xl font-bold mt-4">
                    {formatNumber(d.stock.current_price, "$")}
                  </p>
                </div>
              );
            })}
          </div>

          {/* Summary */}
          {summary && (
            <div className="mt-6 text-center">
              <p className="text-lg text-slate-200 font-semibold">{summary}</p>
              <p className="text-xs text-slate-500 mt-1">
                Winner = higher value, using the latest annual financials. Not
                financial advice.
              </p>
            </div>
          )}

          {/* Side-by-side table */}
          <div className="mt-8 bg-white/10 backdrop-blur-xl rounded-3xl border border-white/10 overflow-hidden">
            <div className="grid grid-cols-3 gap-2 px-6 py-4 border-b border-white/10 text-sm uppercase tracking-widest text-slate-400">
              <span>Metric</span>
              <span style={{ color: COLOR_A }}>{result.a.symbol}</span>
              <span style={{ color: COLOR_B }}>{result.b.symbol}</span>
            </div>

            {rows.map((row) => {
              const w = row.winner ? winnerOf(row.va, row.vb) : null;

              return (
                <div
                  key={row.label}
                  className="grid grid-cols-3 gap-2 items-center px-6 py-4 border-b border-white/5 last:border-0"
                >
                  <span className="text-slate-400">{row.label}</span>

                  {["a", "b"].map((k) => (
                    <span
                      key={k}
                      className={`font-semibold break-words ${
                        w === k ? "text-emerald-400" : ""
                      }`}
                    >
                      {row.fmt(row[`v${k}`])}
                      {w === k && (
                        <span className="ml-2 text-xs px-2 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 align-middle">
                          Winner
                        </span>
                      )}
                    </span>
                  ))}
                </div>
              );
            })}
          </div>

          {/* Revenue / Net income chart */}
          <h2 className="text-3xl font-bold mt-12 mb-6">Financial Comparison</h2>

          <div className="bg-white/10 backdrop-blur-xl rounded-3xl p-6 border border-white/10">
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={barData}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" unit="B" />
                <Tooltip
                  formatter={(value) => `$${Number(value).toFixed(2)}B`}
                  contentStyle={tooltipStyle}
                  cursor={{ fill: "rgba(255,255,255,0.05)" }}
                />
                <Legend />
                <Bar dataKey="a" name={result.a.symbol} fill={COLOR_A} radius={[8, 8, 0, 0]} />
                <Bar dataKey="b" name={result.b.symbol} fill={COLOR_B} radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Performance chart */}
          {performance.length > 0 && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-4 mt-12 mb-6">
                <h2 className="text-3xl font-bold">Price Performance</h2>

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
                <p className="text-sm text-slate-400 mb-4">
                  % change since the start of the period
                </p>

                <ResponsiveContainer width="100%" height={380}>
                  <LineChart key={period} data={performance}>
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
                      tickFormatter={(v) => `${v}%`}
                      width={70}
                    />
                    <Tooltip
                      formatter={(value, name) => [`${value}%`, name]}
                      contentStyle={tooltipStyle}
                    />
                    <Legend />
                    <Line type="monotone" dataKey="a" name={result.a.symbol} stroke={COLOR_A} strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="b" name={result.b.symbol} stroke={COLOR_B} strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}

export default Compare;
