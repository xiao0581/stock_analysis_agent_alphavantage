from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv

from .logger import log_tool_call
from .validation import validate_price_rows

load_dotenv()


@dataclass
class StockAnalysis:
    symbol: str
    days_used: int
    start_date: str
    end_date: str
    start_close: float
    end_close: float
    percentage_change: float
    average_close: float
    moving_average_7d: float
    volatility: float
    highest_close: float
    lowest_close: float

    def to_dict(self) -> Dict[str, Any]:
        return self.__dict__


class StockDataTool:


    def __init__(self):
        self.api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
        self.base_url = "https://www.alphavantage.co/query"
        self.cache_folder = "cache"

        if not os.path.exists(self.cache_folder):
            os.makedirs(self.cache_folder)

    def fetch(self, symbol: str, days: int = 30) -> List[Dict[str, Any]]:
        if not self.api_key:
            raise RuntimeError(
                "ALPHA_VANTAGE_API_KEY is missing. Add it to your .env file."
            )

        clean_symbol = symbol.replace(".US", "")
        cache_file = os.path.join(self.cache_folder, f"{clean_symbol}_{days}.json")

        # 1. Try to use local cache first
        if os.path.exists(cache_file):
            with open(cache_file, "r", encoding="utf-8") as file:
                cached_rows = json.load(file)

            log_tool_call(
                tool_name="StockDataTool.fetch",
                arguments={
                    "provider": "local cache",
                    "symbol": clean_symbol,
                    "days": days,
                },
                status="success",
                result_summary=f"Loaded {len(cached_rows)} rows from local cache.",
            )

            return cached_rows

      
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": clean_symbol,
            "apikey": self.api_key,
            "outputsize": "compact",
        }

        log_tool_call(
            tool_name="StockDataTool.fetch",
            arguments={
                "provider": "Alpha Vantage",
                "symbol": clean_symbol,
                "days": days,
            },
            status="started",
            result_summary="Fetching daily stock prices from Alpha Vantage.",
        )

        try:
            response = requests.get(self.base_url, params=params, timeout=20)
            data = response.json()

        except Exception as ex:
            error_message = f"Request to Alpha Vantage failed: {ex}"

            log_tool_call(
                tool_name="StockDataTool.fetch",
                arguments={
                    "provider": "Alpha Vantage",
                    "symbol": clean_symbol,
                    "days": days,
                },
                status="failed",
                result_summary=error_message,
            )

            raise RuntimeError(error_message)

        # 3. Handle Alpha Vantage error / rate limit responses
        if "Note" in data:
            error_message = f"Alpha Vantage rate limit reached: {data['Note']}"

            log_tool_call(
                tool_name="StockDataTool.fetch",
                arguments={
                    "provider": "Alpha Vantage",
                    "symbol": clean_symbol,
                    "days": days,
                },
                status="failed",
                result_summary=error_message,
            )

            raise RuntimeError(error_message)

        if "Information" in data:
            error_message = (
                f"Alpha Vantage information/rate limit response: {data['Information']}"
            )

            log_tool_call(
                tool_name="StockDataTool.fetch",
                arguments={
                    "provider": "Alpha Vantage",
                    "symbol": clean_symbol,
                    "days": days,
                },
                status="failed",
                result_summary=error_message,
            )

            raise RuntimeError(error_message)

        if "Error Message" in data:
            error_message = f"Alpha Vantage error: {data['Error Message']}"

            log_tool_call(
                tool_name="StockDataTool.fetch",
                arguments={
                    "provider": "Alpha Vantage",
                    "symbol": clean_symbol,
                    "days": days,
                },
                status="failed",
                result_summary=error_message,
            )

            raise RuntimeError(error_message)

        if "Time Series (Daily)" not in data:
            error_message = (
                f"No time series data found for symbol {clean_symbol}. "
                f"API response keys: {list(data.keys())}"
            )

            log_tool_call(
                tool_name="StockDataTool.fetch",
                arguments={
                    "provider": "Alpha Vantage",
                    "symbol": clean_symbol,
                    "days": days,
                },
                status="failed",
                result_summary=error_message,
            )

            raise RuntimeError(error_message)

        time_series = data["Time Series (Daily)"]

        rows: List[Dict[str, Any]] = []

        for date, values in time_series.items():
            rows.append(
                {
                    "date": date,
                    "close": float(values["4. close"]),
                }
            )

    
        rows = sorted(rows, key=lambda x: x["date"])

        selected_rows = rows[-days:]

        # 5. Save successful result to cache
        with open(cache_file, "w", encoding="utf-8") as file:
            json.dump(selected_rows, file, indent=2)

        log_tool_call(
            tool_name="StockDataTool.fetch",
            arguments={
                "provider": "Alpha Vantage",
                "symbol": clean_symbol,
                "days": days,
            },
            status="success",
            result_summary=(
                f"Fetched {len(selected_rows)} daily price rows and saved to cache."
            ),
        )

        return selected_rows


class StockAnalysisTool:
 

    def analyze(self, symbol: str, price_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        log_tool_call(
            tool_name="StockAnalysisTool.analyze",
            arguments={
                "symbol": symbol,
                "rows": len(price_rows),
            },
            status="started",
            result_summary="Calculating deterministic stock metrics.",
        )

        valid, message = validate_price_rows(price_rows, symbol)

        if not valid:
            log_tool_call(
                tool_name="StockAnalysisTool.analyze",
                arguments={
                    "symbol": symbol,
                    "rows": len(price_rows),
                },
                status="failed",
                result_summary=message,
            )

            return {
                "symbol": symbol,
                "error": message,
            }

        closes = [row["close"] for row in price_rows]
        dates = [row["date"] for row in price_rows]

        start_close = closes[0]
        end_close = closes[-1]

        percentage_change = ((end_close - start_close) / start_close) * 100
        average_close = sum(closes) / len(closes)

        last_7 = closes[-7:] if len(closes) >= 7 else closes
        moving_average_7d = sum(last_7) / len(last_7)

        daily_returns = self._calculate_daily_returns(closes)
        volatility = self._calculate_volatility(daily_returns)

        analysis = StockAnalysis(
            symbol=symbol,
            days_used=len(price_rows),
            start_date=dates[0],
            end_date=dates[-1],
            start_close=round(start_close, 2),
            end_close=round(end_close, 2),
            percentage_change=round(percentage_change, 2),
            average_close=round(average_close, 2),
            moving_average_7d=round(moving_average_7d, 2),
            volatility=round(volatility, 2),
            highest_close=round(max(closes), 2),
            lowest_close=round(min(closes), 2),
        )

        result = analysis.to_dict()

        log_tool_call(
            tool_name="StockAnalysisTool.analyze",
            arguments={
                "symbol": symbol,
                "rows": len(price_rows),
            },
            status="success",
            result_summary=(
                f"Change={result['percentage_change']}%, "
                f"volatility={result['volatility']}%"
            ),
        )

        return result

    def _calculate_daily_returns(self, closes: List[float]) -> List[float]:
        daily_returns = []

        for i in range(1, len(closes)):
            previous_close = closes[i - 1]
            current_close = closes[i]

            daily_return = (current_close - previous_close) / previous_close
            daily_returns.append(daily_return)

        return daily_returns

    def _calculate_volatility(self, daily_returns: List[float]) -> float:
        

        if len(daily_returns) == 0:
            return 0.0

        average_return = sum(daily_returns) / len(daily_returns)

        squared_differences = []

        for daily_return in daily_returns:
            difference = daily_return - average_return
            squared_differences.append(difference ** 2)

        variance = sum(squared_differences) / len(squared_differences)
        volatility = math.sqrt(variance) * 100

        return volatility


class StockComparisonTool:


    def compare(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        log_tool_call(
            tool_name="StockComparisonTool.compare",
            arguments={
                "count": len(analyses),
            },
            status="started",
            result_summary="Comparing stock analysis results.",
        )

        clean = [analysis for analysis in analyses if "error" not in analysis]

        if len(clean) < 2:
            failed = [analysis for analysis in analyses if "error" in analysis]

            result = {
                "error": "Not enough valid stocks to compare.",
                "valid_count": len(clean),
                "failed_stocks": failed,
            }

            log_tool_call(
                tool_name="StockComparisonTool.compare",
                arguments={
                    "count": len(analyses),
                },
                status="failed",
                result_summary=result["error"],
            )

            return result

        best_performer = max(clean, key=lambda x: x["percentage_change"])
        worst_performer = min(clean, key=lambda x: x["percentage_change"])
        most_volatile = max(clean, key=lambda x: x["volatility"])

        result = {
            "stocks": clean,
            "best_performer": best_performer["symbol"],
            "worst_performer": worst_performer["symbol"],
            "most_volatile": most_volatile["symbol"],
        }

        log_tool_call(
            tool_name="StockComparisonTool.compare",
            arguments={
                "count": len(analyses),
            },
            status="success",
            result_summary=(
                f"Best={result['best_performer']}, "
                f"Worst={result['worst_performer']}, "
                f"Most volatile={result['most_volatile']}"
            ),
        )

        return result