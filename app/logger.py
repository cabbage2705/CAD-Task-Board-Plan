from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class EventLogger:
    def __init__(self, base_dir: Path) -> None:
        self.log_path = base_dir / "board" / "logs" / "events.log"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_handoff(
        self,
        task_id: str,
        from_agent: str,
        to_agent: str,
        from_status: str,
        to_status: str,
        current_step: str,
        note: str,
    ) -> dict[str, str]:
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": "handoff",
            "task_id": task_id,
            "from_agent": from_agent,
            "to_agent": to_agent,
            "from_status": from_status,
            "to_status": to_status,
            "current_step": current_step,
            "note": note,
        }
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=True) + "\n")
        return event
