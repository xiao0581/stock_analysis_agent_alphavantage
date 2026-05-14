from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "tool_calls.jsonl"


def log_tool_call(
    tool_name: str,
    arguments: Dict[str, Any],
    status: str,
    result_summary: str,
) -> None:

    LOG_DIR.mkdir(exist_ok=True)

    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "tool_name": tool_name,
        "arguments": arguments,
        "status": status,
        "result_summary": result_summary,
    }

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
