from __future__ import annotations

import re
from typing import Any, Dict, List

COMPANY_SYMBOLS = {
    "apple": "AAPL",
    "tesla": "TSLA",
    "microsoft": "MSFT",
    "nvidia": "NVDA",
    "amazon": "AMZN",
    "google": "GOOGL",
    "alphabet": "GOOGL",
    "meta": "META",
    "facebook": "META",
}


def fallback_parse_intent(user_prompt: str) -> Dict[str, Any]:

    text = user_prompt.lower()

    if any(word in text for word in ["buy", "sell", "predict", "forecast", "future", "investment advice"]):
        return {
            "action": "unsupported",
            "symbols": [],
            "days": 30,
            "requested_metric": "general",
            "reason": "The agent does not provide investment advice or future price prediction.",
        }

    symbols: List[str] = []

    for company, symbol in COMPANY_SYMBOLS.items():
        if company in text and symbol not in symbols:
            symbols.append(symbol)

    # Also support direct ticker symbols in the user prompt.
    ticker_matches = re.findall(r"\b[A-Z]{2,5}\b", user_prompt)
    for ticker in ticker_matches:
        if ticker not in symbols:
            symbols.append(ticker)

    if not symbols:
        return {
            "action": "unsupported",
            "symbols": [],
            "days": 30,
            "requested_metric": "general",
            "reason": "No known stock symbol or company name was found.",
        }

    action = "compare" if len(symbols) >= 2 or "compare" in text else "analyze"

    days = 30
    match = re.search(r"last\s+(\d+)\s+days", text)
    if match:
        days = int(match.group(1))

    if "volatility" in text or "volatile" in text:
        metric = "volatility"
    elif "moving average" in text:
        metric = "moving_average"
    elif "trend" in text or "performance" in text:
        metric = "trend"
    else:
        metric = "general"

    return {
        "action": action,
        "symbols": symbols,
        "days": days,
        "requested_metric": metric,
        "reason": "Parsed by fallback parser.",
    }
