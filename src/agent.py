from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Dict

from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv

from .logger import log_tool_call
from .parser import fallback_parse_intent
from .tools import StockAnalysisTool, StockComparisonTool, StockDataTool
from .validation import validate_intent

load_dotenv()


class StockAnalysisAgent:
 
   # Initialize the agent and create the tools used by the workflow.
    def __init__(self):
        self.api_key = os.getenv("MISTRAL_API_KEY")
        self.model = os.getenv("MISTRAL_MODEL", "mistral-small-latest")

        self.stock_data_tool = StockDataTool()
        self.analysis_tool = StockAnalysisTool()
        self.comparison_tool = StockComparisonTool()



 # Main entry point of the agent. It controls the full workflow from user input to final answer.
    def run(self, user_prompt: str) -> str:
        intent = self._get_intent(user_prompt)

        is_valid, validation_message = validate_intent(intent)
        if not is_valid:
            return self._fallback_answer(validation_message)

        action = intent["action"]
        symbols = intent["symbols"]
        days = intent.get("days", 30)

        analyses = []

        for symbol in symbols:
            try:
                price_rows = self.stock_data_tool.fetch(symbol=symbol, days=days)
                analysis = self.analysis_tool.analyze(symbol=symbol, price_rows=price_rows)
                analyses.append(analysis)
            except Exception as ex:
                analyses.append({"symbol": symbol, "error": str(ex)})

        if action == "analyze":
            computed_result: Dict[str, Any] = {
                "action": "analyze",
                "intent": intent,
                "analysis": analyses[0],
            }
        elif action == "compare":
            comparison = self.comparison_tool.compare(analyses)
            computed_result = {
                "action": "compare",
                "intent": intent,
                "comparison": comparison,
            }
        else:
            return self._fallback_answer("Unsupported request.")

        return self._format_final_answer(user_prompt, computed_result)
    


 # Use AutoGen to extract the user's intent as JSON. If it fails, use the fallback parser.

    def _get_intent(self, user_prompt: str) -> Dict[str, Any]:
   
        system_message = """
You are a stock analysis intent extraction agent.

Return ONLY valid JSON. Do not include markdown.

The JSON schema is:
{
  "action": "analyze" | "compare" | "unsupported",
  "symbols": ["AAPL"],
  "days": 30,
  "requested_metric": "trend" | "volatility" | "moving_average" | "general",
  "reason": "short explanation"
}

Rules:
- Convert common company names to Alpha Vantage stock symbols:
  Apple -> AAPL
  Tesla -> TSLA
  Microsoft -> MSFT
  Nvidia -> NVDA
  Amazon -> AMZN
  Google or Alphabet -> GOOGL
  Meta or Facebook -> META
- If the user asks to predict the future, buy/sell, or asks for investment advice, use action "unsupported".
- If no period is specified, use 30 days.
- If the user asks for comparison, use action "compare".
"""

        try:
            raw = self._call_autogen(system_message, user_prompt)
            intent = json.loads(raw)

            log_tool_call(
                tool_name="AutoGen.AssistantAgent.extract_intent",
                arguments={"user_prompt": user_prompt},
                status="success",
                result_summary=json.dumps(intent),
            )

            return intent
        except Exception as ex:
            log_tool_call(
                tool_name="AutoGen.AssistantAgent.extract_intent",
                arguments={"user_prompt": user_prompt},
                status="fallback",
                result_summary=f"AutoGen failed. Fallback parser used. Error: {ex}",
            )

            return fallback_parse_intent(user_prompt)






  # Use AutoGen to turn the computed Python result into a clear final answer.
    def _format_final_answer(self, user_prompt: str, computed_result: Dict[str, Any]) -> str:
    
        system_message = """
You are a stock analysis assistant.

Use ONLY the computed result provided by the Python tools.
Do not invent stock prices, dates, or percentages.
Do not give investment advice.
Do not predict future prices.

Write a clear answer with:
1. short direct answer
2. key numbers
3. short explanation
4. limitation
"""

        user_message = f"""
Original user prompt:
{user_prompt}

Computed tool result:
{json.dumps(computed_result, indent=2)}
"""

        try:
            answer = self._call_autogen(system_message, user_message)

            log_tool_call(
                tool_name="AutoGen.AssistantAgent.format_answer",
                arguments={"user_prompt": user_prompt},
                status="success",
                result_summary="Final answer generated by AutoGen.",
            )

            return answer
        except Exception as ex:
            log_tool_call(
                tool_name="AutoGen.AssistantAgent.format_answer",
                arguments={"user_prompt": user_prompt},
                status="fallback",
                result_summary=f"AutoGen formatting failed. Error: {ex}",
            )

            return self._deterministic_summary(computed_result)





 # Wrapper method that lets the normal synchronous code call the async AutoGen function.
    def _call_autogen(self, system_message: str, user_message: str) -> str:
    
        return asyncio.run(self._call_autogen_async(system_message, user_message))




 # Actually calls the AutoGen AssistantAgent through the Mistral API.
    async def _call_autogen_async(self, system_message: str, user_message: str) -> str:
       
        if not self.api_key:
            raise RuntimeError("MISTRAL_API_KEY is missing. Add it to your .env file.")

        model_client = OpenAIChatCompletionClient(
            model=self.model,
            api_key=self.api_key,
            base_url="https://api.mistral.ai/v1",
            model_info={
                "vision": False,
                "function_calling": False,
                "json_output": True,
                "family": "unknown",
                "structured_output": False,
            },
        )

        agent = AssistantAgent(
            name="stock_analysis_agent",
            model_client=model_client,
            system_message=system_message,
        )

        response = await agent.run(task=user_message)
        content = response.messages[-1].content

        await model_client.close()

        if not content or not str(content).strip():
            raise RuntimeError("AutoGen returned an empty response.")

        return str(content).strip()

   # Return a safe fallback message when the request is invalid or unsupported.
    def _fallback_answer(self, message: str) -> str:
        return (
            f"Fallback response: {message}\n\n"
            "The agent did not continue because the request could not be validated safely."
        )




   # Create a simple deterministic answer if AutoGen fails when formatting the final response.
    def _deterministic_summary(self, computed_result: Dict[str, Any]) -> str:
        if computed_result["action"] == "analyze":
            analysis = computed_result["analysis"]

            if "error" in analysis:
                return f"No valid stock analysis could be produced: {analysis['error']}"

            return (
                f"Historical analysis for {analysis['symbol']}:\n"
                f"- Period: {analysis['start_date']} to {analysis['end_date']}\n"
                f"- Start close: {analysis['start_close']}\n"
                f"- End close: {analysis['end_close']}\n"
                f"- Percentage change: {analysis['percentage_change']}%\n"
                f"- 7-day moving average: {analysis['moving_average_7d']}\n"
                f"- Volatility: {analysis['volatility']}%\n\n"
                "Limitation: This is historical analysis only, not investment advice."
            )

        if computed_result["action"] == "compare":
            comparison = computed_result["comparison"]

            if "error" in comparison:
                return f"No valid comparison could be produced: {comparison['error']}"

            lines = [
                "Historical stock comparison:",
                f"- Best performer: {comparison['best_performer']}",
                f"- Worst performer: {comparison['worst_performer']}",
                f"- Most volatile: {comparison['most_volatile']}",
                "",
                "Details:",
            ]

            for stock in comparison["stocks"]:
                lines.append(
                    f"- {stock['symbol']}: change {stock['percentage_change']}%, "
                    f"volatility {stock['volatility']}%"
                )

            lines.append("\nLimitation: This is historical analysis only, not investment advice.")
            return "\n".join(lines)

        return "Unable to produce a deterministic summary."
