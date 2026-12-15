import logging
import math
import re
from datetime import datetime, timezone

import pandas as pd
import yfinance as yf

from app.models.stock import Stock
from app.models.financials import Financials
from app.models.history import PricePoint, PriceHistory
from app.models.metrics import Metrics
from app.cache import ttl_cache

logger = logging.getLogger(__name__)

# Chart period -> data interval (weekly points keep the 5y chart light)
INTERVALS = {"1mo": "1d", "6mo": "1d", "1y": "1d", "5y": "1wk"}


def _num(value):
    """Convert numpy/pandas numbers to plain floats; NaN/inf/missing -> None.

    NaN can't be sent as valid JSON, so the frontend would fail to parse it.
    """
    if value is None:
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(value) or math.isinf(value) else value


REVENUE_ROWS = ["Total Revenue", "Operating Revenue"]


def _row_value(column, names):
    """Return the first non-missing value among several possible row names."""
    for name in names:
        value = _num(column.get(name))
        if value is not None:
            return value
    return None


def _safe(getter):
    """Run a getter and return a clean float, or None if anything goes wrong."""
    try:
        return _num(getter())
    except Exception:
        return None


def _info_from_fallbacks(symbol: str) -> dict:
    """Build an info-like dict without Yahoo's crumb-protected endpoint.

    Yahoo sometimes rate-limits Ticker.info for cloud servers (HTTP 429 /
    "Invalid Crumb"), which leaves it empty. Price, search and financial
    statement endpoints still work, so rebuild what we can from those.
    Every piece is optional: a failure just leaves that field out.
    """
    info = {}
    ticker = yf.Ticker(symbol)

    # Price, market cap and 52-week range
    try:
        fast = ticker.fast_info
    except Exception as exc:
        logger.warning("fast_info failed for %s: %s", symbol, exc)
        fast = None

    if fast is not None:
        info["currentPrice"] = _safe(lambda: fast.last_price)
        info["marketCap"] = _safe(lambda: fast.market_cap)
        info["fiftyTwoWeekHigh"] = _safe(lambda: fast.year_high)
        info["fiftyTwoWeekLow"] = _safe(lambda: fast.year_low)

    # Company name, sector and industry from the search endpoint
    try:
        quotes = yf.Search(symbol, max_results=5, news_count=0).quotes or []
        match = next(
            (q for q in quotes if (q.get("symbol") or "").upper() == symbol),
            None,
        )
        if match:
            info["longName"] = match.get("longname") or match.get("shortname")
            info["sector"] = match.get("sector") or match.get("sectorDisp")
            info["industry"] = match.get("industry") or match.get("industryDisp")
    except Exception as exc:
        logger.warning("Search lookup failed for %s: %s", symbol, exc)

    # EPS from the latest annual income statement, and P/E from price / EPS
    try:
        statement = ticker.financials
        if statement is not None and not statement.empty:
            for _, column in statement.items():
                eps = _row_value(column, ["Diluted EPS", "Basic EPS"])
                if eps is not None:
                    info["trailingEps"] = eps
                    price = info.get("currentPrice")
                    if price and eps > 0:
                        info["trailingPE"] = price / eps
                    break
    except Exception as exc:
        logger.warning("EPS lookup failed for %s: %s", symbol, exc)

    # Annual dividend = payments over the last 12 months
    try:
        dividends = ticker.dividends
        if dividends is not None and not dividends.empty:
            cutoff = dividends.index.max() - pd.Timedelta(days=365)
            total = _num(dividends[dividends.index >= cutoff].sum())
            if total:
                info["dividendRate"] = total
    except Exception as exc:
        logger.warning("Dividend lookup failed for %s: %s", symbol, exc)

    return info


def _price_from(info: dict):
    # currentPrice is missing for some instruments (ETFs, indices),
    # so fall back to other price fields.
    return (
        info.get("currentPrice")
        or info.get("regularMarketPrice")
        or info.get("previousClose")
    )


def _load_info(symbol: str):
    """Fetch Yahoo info and raise ValueError for unknown tickers."""
    try:
        info = yf.Ticker(symbol).info or {}
    except Exception as exc:
        logger.warning("Ticker.info failed for %s: %s", symbol, exc)
        info = {}

    company_name = info.get("longName") or info.get("shortName")
    current_price = _price_from(info)

    # Unknown tickers, and rate-limited requests, come back empty or
    # near-empty. Try the fallback sources before giving up.
    if company_name is None and current_price is None:
        logger.warning("Ticker.info empty for %s; using fallback sources", symbol)
        info = _info_from_fallbacks(symbol)
        company_name = info.get("longName") or info.get("shortName")
        current_price = _price_from(info)

    if company_name is None and current_price is None:
        raise ValueError(f"No data found for '{symbol}'")

    return info, company_name, current_price


_NAME_SUFFIXES = {
    "inc", "incorporated", "corp", "corporation", "co", "company", "ltd",
    "limited", "plc", "holdings", "holding", "group", "the", "class", "adr",
    "nv", "sa", "ag",
}


def _name_key(company_name):
    """First meaningful word of a company name, e.g. 'Meta Platforms, Inc.' -> 'meta'."""
    for word in re.findall(r"[A-Za-z0-9]+", company_name or ""):
        if word.lower() not in _NAME_SUFFIXES and len(word) >= 3:
            return word.lower()
    return None


def _is_relevant(text, symbol, name_key):
    """True if the text mentions the company name or the ticker symbol."""
    if name_key and re.search(rf"\b{re.escape(name_key)}\b", text, re.IGNORECASE):
        return True
    # Very short tickers (A, ON, F) match ordinary words, so skip them.
    if len(symbol) >= 3 and re.search(rf"\b{re.escape(symbol)}\b", text):
        return True
    return False


class YahooFinanceProvider:

    @ttl_cache(900)
    def get_stock_info(self, ticker: str):
        symbol = ticker.strip().upper()

        info, company_name, current_price = _load_info(symbol)

        return Stock(
            ticker=symbol,
            company_name=company_name,
            current_price=current_price,
            sector=info.get("sector"),
            industry=info.get("industry"),
            market_cap=info.get("marketCap"),
            country=info.get("country"),
            website=info.get("website"),
            employee_count=info.get("fullTimeEmployees"),
        )

    @ttl_cache(300)
    def get_financials(self, ticker: str):
        symbol = ticker.strip().upper()

        financials = yf.Ticker(symbol).financials

        # No statements (e.g. ETFs): return empty values, not an error,
        # so the stock card can still show.
        if financials is None or financials.empty:
            return Financials(ticker=symbol)

        # Use the most recent annual column that actually has revenue.
        # The newest column is sometimes only partly filled in, and all
        # three figures must come from the same year.
        latest = financials.iloc[:, 0]
        for _, column in financials.items():
            if _row_value(column, REVENUE_ROWS) is not None:
                latest = column
                break

        return Financials(
            ticker=symbol,
            revenue=_row_value(latest, REVENUE_ROWS),
            gross_profit=_num(latest.get("Gross Profit")),
            net_income=_num(latest.get("Net Income")),
        )

    @ttl_cache(600)
    def get_price_history(self, ticker: str, period: str = "1y"):
        symbol = ticker.strip().upper()

        interval = INTERVALS.get(period)
        if interval is None:
            raise ValueError(f"Unsupported period '{period}'")

        df = yf.Ticker(symbol).history(period=period, interval=interval)

        if df is None or df.empty:
            raise ValueError(f"No price history found for '{symbol}'")

        prices = []
        for timestamp, close in df["Close"].items():
            value = _num(close)
            if value is None:
                continue
            prices.append(
                PricePoint(
                    date=timestamp.strftime("%Y-%m-%d"),
                    close=round(value, 2),
                )
            )

        if not prices:
            raise ValueError(f"No price history found for '{symbol}'")

        return PriceHistory(ticker=symbol, period=period, prices=prices)

    @ttl_cache(900)
    def get_metrics(self, ticker: str):
        symbol = ticker.strip().upper()

        info, _, current_price = _load_info(symbol)

        # Computed from the annual dividend and price, because Yahoo's own
        # dividendYield field changed units (fraction vs percent) across versions.
        dividend_rate = _num(info.get("dividendRate"))
        dividend_yield = None
        if dividend_rate and current_price:
            dividend_yield = round(dividend_rate / current_price * 100, 2)

        pe_ratio = _num(info.get("trailingPE"))
        eps = _num(info.get("trailingEps"))

        return Metrics(
            ticker=symbol,
            pe_ratio=round(pe_ratio, 2) if pe_ratio is not None else None,
            eps=round(eps, 2) if eps is not None else None,
            dividend_yield=dividend_yield,
            fifty_two_week_high=_num(info.get("fiftyTwoWeekHigh")),
            fifty_two_week_low=_num(info.get("fiftyTwoWeekLow")),
        )

    @ttl_cache(3600, skip_empty=True)
    def search_companies(self, query: str, limit: int = 6):
        """Search Yahoo for companies by name or ticker (for autocomplete).

        Never raises: a failed search just returns an empty list.
        """
        q = (query or "").strip()
        if len(q) < 2:
            return []

        try:
            quotes = yf.Search(q, max_results=limit, news_count=0).quotes or []
        except Exception as exc:
            logger.warning("Company search failed for %r: %s", q, exc)
            return []

        results = []
        for item in quotes:
            symbol = item.get("symbol")
            if not symbol:
                continue
            # Only stocks and ETFs, not currencies, futures, etc.
            if item.get("quoteType") not in ("EQUITY", "ETF"):
                continue

            results.append({
                "symbol": symbol,
                "name": item.get("longname") or item.get("shortname") or symbol,
                "exchange": item.get("exchDisp") or item.get("exchange"),
                "type": item.get("quoteType"),
            })

        return results[:limit]

    def _fetch_news(self, symbol: str):
        """Fetch raw news items as (items, from_search). Never raises.

        Items from Ticker.news are tagged to the ticker by Yahoo. Items from
        the Search fallback are loosely matched, so callers should filter them.
        """
        try:
            return (yf.Ticker(symbol).news or []), False
        except Exception as exc:
            logger.warning("Ticker.news failed for %s: %s", symbol, exc)

        try:
            return (yf.Search(symbol, news_count=10).news or []), True
        except Exception as exc:
            logger.warning("Search news failed for %s: %s", symbol, exc)

        return [], False

    @ttl_cache(600, skip_empty=True)
    def get_news(self, ticker: str, company_name: str | None = None):
        symbol = ticker.strip().upper()

        news, from_search = self._fetch_news(symbol)
        name_key = _name_key(company_name)

        results = []

        for article in news:
            if len(results) >= 5:
                break

            # Newer yfinance nests the data under "content"; older versions
            # return a flat dict, so fall back to the article itself.
            content = article.get("content") or article
            provider = content.get("provider") or {}
            canonical_url = content.get("canonicalUrl") or {}
            click_url = content.get("clickThroughUrl") or {}

            title = content.get("title")
            if not title:
                continue

            summary = content.get("summary") or content.get("description")

            # Search-fallback results are loosely matched: keep only stories
            # that actually mention the company or its ticker.
            if from_search and not _is_relevant(
                f"{title} {summary or ''}", symbol, name_key
            ):
                continue

            published = content.get("pubDate")
            timestamp = article.get("providerPublishTime")
            if not published and timestamp:
                published = datetime.fromtimestamp(
                    timestamp, tz=timezone.utc
                ).isoformat()

            results.append({
                "title": title,
                "publisher": provider.get("displayName") or content.get("publisher"),
                "link": (
                    canonical_url.get("url")
                    or click_url.get("url")
                    or content.get("link")
                ),
                "summary": summary,
                "published": published,
            })

        return results
