from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
import re

import pandas as pd
import yfinance as yf


MARKET_QUERY_PATTERN = re.compile(
    r"\b(price|quote|stock|ticker|share|market cap|market data|"
    r"trading|value|worth|cost|buy|sell|invest|investment|analysis|"
    r"analy[sz]e|earnings|fundamental|valuation|outlook|think)\b|\$[A-Za-z]",
    re.IGNORECASE,
)
PRICE_QUERY_PATTERN = re.compile(
    r"\b(price|quote|trading|value|worth|cost)\b", re.IGNORECASE
)
NON_PRICE_ANALYSIS_PATTERN = re.compile(
    r"\b(why|how|should|buy|sell|compare|analysis|analy[sz]e|explain|"
    r"forecast(?:s|ed|ing)?|"
    r"predict(?:ion|ions|ed|ing)?|target|change|history|historical|return|"
    r"performance|outlook|valuation|recommend|trend|market cap|"
    r"high|low|open|close|volume|dividend|earnings|also)\b",
    re.IGNORECASE,
)
TIME_HORIZON_PATTERN = re.compile(
    r"\b(?:(?:in|over|for|within|after|next)\s+)?"
    r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|"
    r"eleven|twelve|a|an)\s*-?\s*(?:days?|weeks?|months?|years?)\b",
    re.IGNORECASE,
)
MAX_QUOTE_AGE = timedelta(days=7)
_QUERY_STOP_WORDS = {
    "a", "about", "analysis", "analyze", "analyzing", "an", "and", "at",
    "buy", "buying", "by", "can", "could", "current", "do", "doing",
    "earnings", "for", "from", "fundamental", "get", "give", "has",
    "have", "how", "i", "in", "invest", "investment", "is", "it",
    "latest", "live", "market", "me", "much", "of", "on", "outlook",
    "please", "price", "prediction", "predictions", "predict", "predicted",
    "predicting", "forecast", "forecasts", "forecasting", "quote",
    "recommend", "right", "sell", "selling",
    "share", "shares", "should", "show", "stock", "tell", "the", "think",
    "this", "ticker", "today", "trading", "up", "next", "valuation", "value",
    "over", "within", "after", "want", "what", "whats", "when", "where",
    "which", "who", "with",
    "would", "worth", "you", "yesterday", "now",
}


@dataclass(frozen=True)
class MarketQuote:
    symbol: str
    price: float
    currency: str
    market_time: datetime
    fetched_at: datetime


@dataclass(frozen=True)
class MarketDataResult:
    quote: MarketQuote | None = None
    error: str | None = None


def is_market_data_query(query: str) -> bool:
    return bool(MARKET_QUERY_PATTERN.search(query))


def is_direct_price_query(query: str) -> bool:
    return bool(PRICE_QUERY_PATTERN.search(query)) and not bool(
        NON_PRICE_ANALYSIS_PATTERN.search(query)
    )


def _search_phrase(query: str) -> str:
    normalized_query = re.sub(r"\bwhat's\b", "what is", query, flags=re.IGNORECASE)
    normalized_query = re.sub(
        r"\b([A-Za-z0-9]+)'s\b", r"\1", normalized_query, flags=re.IGNORECASE
    )
    normalized_query = TIME_HORIZON_PATTERN.sub(" ", normalized_query)
    normalized = re.sub(r"[^A-Za-z0-9.$-]+", " ", normalized_query).strip()
    words = [
        word for word in normalized.split()
        if word.casefold().strip("$") not in _QUERY_STOP_WORDS
    ]
    return " ".join(words)


def _resolve_symbol(query: str) -> tuple[str | None, str | None]:
    explicit_symbol = re.search(r"\$([A-Za-z][A-Za-z0-9.-]{0,9})\b", query)
    if explicit_symbol:
        return explicit_symbol.group(1).upper(), None

    search_phrase = _search_phrase(query)
    if not search_phrase:
        return None, "No company name or ticker could be identified in the question."

    try:
        matches = yf.Search(
            search_phrase,
            max_results=8,
            news_count=0,
            lists_count=0,
            include_cb=False,
            recommended=0,
            timeout=8,
        ).quotes
    except Exception as exc:
        return None, f"Yahoo Finance symbol search failed ({type(exc).__name__})."

    query_words = set(re.findall(r"[a-z0-9]+", search_phrase.casefold()))
    for match in matches:
        symbol = match.get("symbol")
        if not symbol:
            continue
        if symbol.casefold() == search_phrase.casefold():
            return symbol.upper(), None

        company_name = " ".join(
            str(match.get(field, ""))
            for field in ("shortname", "longname")
        ).casefold()
        company_words = set(re.findall(r"[a-z0-9]+", company_name))
        if query_words and query_words.issubset(company_words):
            return symbol.upper(), None

    return None, f"Yahoo Finance did not find a matching ticker for '{search_phrase}'."


def get_market_quote(query: str) -> MarketDataResult:
    symbol, error = _resolve_symbol(query)
    if error:
        return MarketDataResult(error=error)

    try:
        ticker = yf.Ticker(symbol)
        history = ticker.history(
            period="5d",
            interval="1m",
            prepost=True,
            auto_adjust=False,
            timeout=8,
        )
    except Exception as exc:
        return MarketDataResult(
            error=f"Yahoo Finance could not retrieve a quote ({type(exc).__name__})."
        )

    if history.empty or "Close" not in history:
        return MarketDataResult(
            error=f"Yahoo Finance returned no recent price data for {symbol}."
        )

    price = float(history["Close"].iloc[-1])
    if not math.isfinite(price) or price <= 0:
        return MarketDataResult(
            error=f"Yahoo Finance returned an invalid price for {symbol}."
        )

    market_time = pd.Timestamp(history.index[-1]).to_pydatetime()
    if market_time.tzinfo is None:
        market_time = market_time.replace(tzinfo=timezone.utc)
    fetched_at = datetime.now(timezone.utc)
    age = fetched_at - market_time.astimezone(timezone.utc)
    if age < timedelta(minutes=-5):
        return MarketDataResult(
            error=f"Yahoo Finance returned a future-dated price for {symbol}."
        )
    if age > MAX_QUOTE_AGE:
        return MarketDataResult(
            error=f"Yahoo Finance returned stale price data for {symbol}."
        )

    try:
        currency = ticker.fast_info.get("currency")
    except Exception as exc:
        return MarketDataResult(
            error=f"Yahoo Finance could not verify the quote currency ({type(exc).__name__})."
        )
    if not currency:
        return MarketDataResult(
            error=f"Yahoo Finance did not report a currency for {symbol}."
        )

    return MarketDataResult(
        quote=MarketQuote(
            symbol=symbol,
            price=price,
            currency=str(currency),
            market_time=market_time,
            fetched_at=fetched_at,
        )
    )


def format_market_context(result: MarketDataResult) -> str:
    if result.error:
        return (
            "CURRENT MARKET DATA UNAVAILABLE: "
            f"{result.error} Do not provide a current price from memory or "
            "estimate one. Say that the price could not be verified."
        )

    quote = result.quote
    if quote is None:
        return "CURRENT MARKET DATA UNAVAILABLE. Do not guess current prices."

    return (
        "VERIFIED MARKET QUOTE (Yahoo Finance via yfinance; use these exact "
        "values for current-price claims):\n"
        f"Symbol: {quote.symbol}\n"
        f"Latest available price: {quote.price:.4f} {quote.currency}\n"
        f"Market data timestamp: {quote.market_time.isoformat()}\n"
        f"Retrieved at: {quote.fetched_at.isoformat()}\n"
        "The feed may be delayed; do not describe this as guaranteed real-time."
    )


def format_price_answer(result: MarketDataResult) -> str:
    quote = result.quote
    if quote is None:
        reason = result.error or "No verified quote was returned."
        return (
            f"I couldn't verify a current price: {reason} I won't guess. "
            "Please try a ticker symbol or retry shortly."
        )

    price = f"{quote.price:,.4f}".rstrip("0").rstrip(".")
    market_time = quote.market_time.strftime("%b %d, %Y %I:%M %p %Z").strip()
    return (
        f"Yahoo Finance's latest available price for {quote.symbol} is "
        f"{quote.currency} {price}, as of {market_time}. "
        "Market data can be delayed and is not guaranteed real-time."
    )
