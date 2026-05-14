# Stock Analysis Agent

This repository contains a simple AI agent for historical stock analysis.

The agent uses AutoGen with a Mistral LLM to understand the user's request and generate the final explanation. Real stock data is retrieved from the Alpha Vantage API. Financial calculations are performed deterministically in Python, not by the LLM.

## Dependencies

The project uses:

- Python 3.13 or compatible version
- AutoGen
- Mistral API
- Alpha Vantage API
- requests
- python-dotenv

## Setup

Create a virtual environment:


python -m venv .venv


Activate it on Windows PowerShell:


.venv\Scripts\activate


Install dependencies:


pip install -r requirements.txt


Copy the environment example file:


copy .env.example .env


Add your API keys to `.env`:


MISTRAL_API_KEY=your_mistral_api_key
MISTRAL_MODEL=mistral-small-latest
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key


## Run the agent


python main.py


Example prompt:


Analyze Tesla stock for the last 30 days


Another example:


Compare Apple and Microsoft stock performance


## Run evaluation


python run_evaluation.py


The evaluation uses fixed test cases from:


evaluation/test_cases.json


The result is saved to:


evaluation/evaluation_results.json


## Logging

Tool calls are logged in:


logs/tool_calls.jsonl


This shows which tools were called and whether each tool call succeeded, failed, or used fallback.

## Limitations

This project only performs historical stock analysis. It does not provide investment advice and does not predict future stock prices.

Alpha Vantage free API usage has request limits, so repeated evaluation runs may temporarily fail due to rate limiting.
