from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class QueryLogger:
    def __init__(self, log_file_path: Path | None) -> None:
        self.log_file_path = log_file_path
        if self.log_file_path is not None:
            self.log_file_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, record: dict[str, Any]) -> None:
        if self.log_file_path is None:
            return

        payload = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            **record,
        }
        with self.log_file_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
