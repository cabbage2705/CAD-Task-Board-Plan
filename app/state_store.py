from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.models import Task


class JSONStateStore:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)
        self.tasks_dir = self.base_dir / "board" / "tasks"
        self.states_dir = self.base_dir / "board" / "states"
        self.logs_dir = self.base_dir / "board" / "logs"
        self.artifacts_dir = self.base_dir / "board" / "artifacts"
        self.board_index_path = self.states_dir / "board_state.json"
        self.ensure_layout()

    def ensure_layout(self) -> None:
        for folder in (
            self.tasks_dir,
            self.states_dir,
            self.logs_dir,
            self.artifacts_dir,
        ):
            folder.mkdir(parents=True, exist_ok=True)

        if not self.board_index_path.exists():
            self._write_json(
                self.board_index_path,
                {"task_ids": [], "updated_at": None},
            )

    def save_task(self, task: Task) -> None:
        self._write_json(self.tasks_dir / f"{task.task_id}.json", task.to_dict())
        self._upsert_board_index(task.task_id)

    def load_task(self, task_id: str) -> Task:
        task_path = self.tasks_dir / f"{task_id}.json"
        if not task_path.exists():
            raise FileNotFoundError(f"Task not found: {task_id}")
        return Task.from_dict(self._read_json(task_path))

    def list_tasks(self) -> list[Task]:
        index = self._read_json(self.board_index_path)
        tasks: list[Task] = []
        for task_id in index.get("task_ids", []):
            task_path = self.tasks_dir / f"{task_id}.json"
            if task_path.exists():
                tasks.append(Task.from_dict(self._read_json(task_path)))
        return tasks

    def create_artifact_dir(self, task_id: str) -> Path:
        artifact_dir = self.artifacts_dir / task_id
        artifact_dir.mkdir(parents=True, exist_ok=True)
        return artifact_dir

    def _upsert_board_index(self, task_id: str) -> None:
        index = self._read_json(self.board_index_path)
        task_ids = index.get("task_ids", [])
        if task_id not in task_ids:
            task_ids.append(task_id)
        payload = {
            "task_ids": task_ids,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self._write_json(self.board_index_path, payload)

    def _read_json(self, path: Path) -> dict:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _write_json(self, path: Path, payload: dict) -> None:
        temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=True)
        for attempt in range(5):
            try:
                os.replace(temp_path, path)
                return
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.05)
