from __future__ import annotations

from typing import Any, Dict, List, Tuple

VALID_ACTIONS = {"analyze", "compare", "unsupported"}


def validate_intent(intent: Dict[str, Any]) -> Tuple[bool, str]:
  
    if not isinstance(intent, dict):
        return False, "Intent must be a dictionary."

    action = intent.get("action")
    if action not in VALID_ACTIONS:
        return False, "Invalid or missing action."

    if action == "unsupported":
        return False, intent.get("reason", "Unsupported request.")

    symbols = intent.get("symbols")
    if not isinstance(symbols, list) or len(symbols) == 0:
        return False, "At least one stock symbol is required."

    for symbol in symbols:
        if not isinstance(symbol, str) or not symbol.strip():
            return False, "Invalid stock symbol."

    if action == "compare" and len(symbols) < 2:
        return False, "Comparison requires at least two stock symbols."

    days = intent.get("days", 30)
    if not isinstance(days, int):
        return False, "Days must be an integer."

    if days < 5 or days > 100:
        return False, "Days must be between 5 and 100."

    return True, "Intent is valid."


def validate_price_rows(price_rows: List[Dict[str, Any]], symbol: str) -> Tuple[bool, str]:

    if not price_rows:
        return False, f"No price data found for {symbol}."

    if len(price_rows) < 2:
        return False, f"Not enough price rows for {symbol}."

    for row in price_rows:
        if "date" not in row or "close" not in row:
            return False, f"Invalid price row for {symbol}."

        if not isinstance(row["close"], (int, float)):
            return False, f"Invalid close price for {symbol}."

        if row["close"] <= 0:
            return False, f"Close price must be positive for {symbol}."

    return True, "Price rows are valid."
