from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from app.models import TASK_STATUSES, Task
from app.state_store import JSONStateStore

DEFAULT_WARNING_SUMMARY = {
    "info_count": 0,
    "warning_count": 0,
    "blocking_warning_count": 0,
    "has_blocking_warning": False,
}


class DashboardRepository:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = Path(base_dir or Path(__file__).resolve().parent.parent)
        self.store = JSONStateStore(self.base_dir)

    def available_status_filters(self) -> list[str]:
        return list(TASK_STATUSES)

    def list_board_rows(self, status_filter: str | None = None) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for task in self.store.list_tasks():
            if status_filter and task.status != status_filter:
                continue
            rows.append(self._build_board_row(task))
        rows.sort(
            key=lambda item: (
                item.get("updated_at_sort") or "",
                item["task_id"],
            ),
            reverse=True,
        )
        return rows

    def load_task_context(self, task_id: str) -> dict[str, Any]:
        task = self.store.load_task(task_id)
        artifact_dir = self.store.artifacts_dir / task_id
        package_summary = self._load_json_if_exists(artifact_dir / "package_summary.json")
        approval_packet = self._load_json_if_exists(artifact_dir / "approval_packet.json")
        release_packet = self._load_json_if_exists(artifact_dir / "release_packet.json")
        manifest = self._load_json_if_exists(artifact_dir / "cad_manifest.json")
        summary_markdown = self._load_text_if_exists(artifact_dir / "summary.md")
        bom_rows = self._load_bom_rows(artifact_dir / "bom.csv")

        release_readiness = self._first_non_empty(
            package_summary.get("release_readiness"),
            approval_packet.get("release_readiness"),
            manifest.get("release_readiness"),
            "unavailable",
        )
        warning_severity_summary = self._warning_summary_from(
            package_summary.get("warning_severity_summary"),
            approval_packet.get("warning_severity_summary"),
            manifest.get("warning_severity_summary"),
        )
        release_blockers = self._normalize_string_list(
            self._first_non_empty(
                package_summary.get("release_blockers"),
                approval_packet.get("release_blockers"),
                manifest.get("release_blockers"),
                [],
            )
        )
        known_limitations = self._merge_string_lists(
            package_summary.get("known_limitations", []),
            package_summary.get("pdf_limitations", []),
            package_summary.get("bom_quality_notes", []),
        )

        native_files = self._artifact_name_list(
            package_summary.get("native_cad_files"),
            package_summary.get("generated_native_files"),
            self._files_by_suffix(artifact_dir, {".sldprt", ".sldasm"}),
        )
        review_files = self._artifact_name_list(
            package_summary.get("neutral_review_files"),
            package_summary.get("exported_neutral_files"),
            self._files_by_suffix(artifact_dir, {".step"}),
        )
        pdf_files = self._artifact_name_list(
            package_summary.get("pdf_review_files"),
            package_summary.get("pdf_files"),
            self._files_by_suffix(artifact_dir, {".pdf"}),
        )
        packet_files = self._packet_file_names(
            package_summary=package_summary,
            release_readiness=release_readiness,
        )
        additional_files = self._additional_artifact_names(
            artifact_dir=artifact_dir,
            known_names=set(native_files + review_files + pdf_files + packet_files),
        )

        artifacts = {
            "native_files": self._artifact_entries(task.task_id, artifact_dir, native_files),
            "review_files": self._artifact_entries(task.task_id, artifact_dir, review_files),
            "pdf_files": self._artifact_entries(task.task_id, artifact_dir, pdf_files),
            "packet_files": self._artifact_entries(task.task_id, artifact_dir, packet_files),
            "additional_files": self._artifact_entries(task.task_id, artifact_dir, additional_files),
        }

        return {
            "task": task,
            "task_path": self.store.tasks_dir / f"{task.task_id}.json",
            "artifact_dir": artifact_dir,
            "package_summary": package_summary,
            "approval_packet": approval_packet,
            "release_packet": release_packet,
            "manifest": manifest,
            "summary_markdown": summary_markdown,
            "bom_rows": bom_rows,
            "release_readiness": release_readiness,
            "warning_severity_summary": warning_severity_summary,
            "warning_severity_text": self.format_warning_summary(warning_severity_summary),
            "release_blockers": release_blockers,
            "known_limitations": known_limitations,
            "updated_at": self._updated_at(task, self.store.tasks_dir / f"{task.task_id}.json"),
            "artifacts": artifacts,
            "approval": self._build_approval_state(task, release_readiness, release_blockers),
        }

    def load_artifact_view(self, task_id: str, artifact_name: str) -> dict[str, Any]:
        context = self.load_task_context(task_id)
        safe_name = Path(artifact_name).name
        if safe_name != artifact_name:
            raise FileNotFoundError(f"Artifact not found: {artifact_name}")

        artifact_dir: Path = context["artifact_dir"]
        artifact_path = artifact_dir / safe_name
        exists = artifact_path.exists()
        expected_name = self._is_expected_artifact_name(context, safe_name)
        if not exists and not expected_name:
            raise FileNotFoundError(f"Artifact not found: {artifact_name}")

        detail: dict[str, Any] = {
            "artifact_name": safe_name,
            "path": artifact_path,
            "exists": exists,
            "kind": "missing",
            "download_url": f"/tasks/{task_id}/download/{safe_name}",
            "missing_reason": self._missing_reason(context, safe_name),
        }
        if not exists:
            return detail

        suffix = artifact_path.suffix.lower()
        if suffix == ".json":
            detail["kind"] = "json"
            detail["json_payload"] = self._load_json_if_exists(artifact_path)
            detail["text"] = json.dumps(
                detail["json_payload"],
                indent=2,
                ensure_ascii=False,
            )
        elif suffix == ".md":
            detail["kind"] = "markdown"
            detail["text"] = self._load_text_if_exists(artifact_path)
        elif suffix == ".csv":
            detail["kind"] = "csv"
            detail["rows"] = self._load_bom_rows(artifact_path)
        else:
            detail["kind"] = "binary"
            detail["size_bytes"] = artifact_path.stat().st_size
        return detail

    def format_warning_summary(self, summary: dict[str, Any]) -> str:
        return "I:{info_count} W:{warning_count} B:{blocking_warning_count}".format(
            info_count=summary.get("info_count", 0),
            warning_count=summary.get("warning_count", 0),
            blocking_warning_count=summary.get("blocking_warning_count", 0),
        )

    def _build_board_row(self, task: Task) -> dict[str, Any]:
        context = self.load_task_context(task.task_id)
        blockers = context["release_blockers"]
        return {
            "task_id": task.task_id,
            "title": task.title,
            "status": task.status,
            "owner_agent": task.owner_agent,
            "current_step": task.current_step,
            "release_readiness": context["release_readiness"],
            "warning_severity_summary": context["warning_severity_summary"],
            "warning_severity_text": context["warning_severity_text"],
            "blockers_count": len(blockers),
            "updated_at": context["updated_at"],
            "updated_at_sort": self._sortable_updated_at(context["updated_at"]),
        }

    def _load_json_if_exists(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def _load_text_if_exists(self, path: Path) -> str:
        if not path.exists():
            return ""
        try:
            return path.read_text(encoding="utf-8")
        except OSError:
            return ""

    def _load_bom_rows(self, path: Path) -> list[dict[str, str]]:
        if not path.exists():
            return []
        try:
            with path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                return [
                    {
                        str(key): str(value)
                        for key, value in row.items()
                    }
                    for row in reader
                ]
        except OSError:
            return []

    def _files_by_suffix(self, artifact_dir: Path, suffixes: set[str]) -> list[str]:
        if not artifact_dir.exists():
            return []
        return sorted(
            path.name
            for path in artifact_dir.iterdir()
            if path.is_file() and path.suffix.lower() in suffixes
        )

    def _artifact_name_list(self, *sources: Any) -> list[str]:
        for source in sources:
            if isinstance(source, list):
                names = [str(item).strip() for item in source if str(item).strip()]
                if names:
                    return names
        return []

    def _packet_file_names(
        self,
        package_summary: dict[str, Any],
        release_readiness: str,
    ) -> list[str]:
        packet_files = package_summary.get("packet_files")
        names: list[str] = []
        if isinstance(packet_files, dict):
            for key in (
                "summary",
                "package_summary",
                "approval_packet",
                "release_packet",
            ):
                value = str(packet_files.get(key, "")).strip()
                if value:
                    names.append(value)
        for fallback in (
            "summary.md",
            "package_summary.json",
            "approval_packet.json",
            "release_packet.json",
        ):
            if fallback not in names:
                names.append(fallback)
        return names

    def _additional_artifact_names(
        self,
        artifact_dir: Path,
        known_names: set[str],
    ) -> list[str]:
        if not artifact_dir.exists():
            return []
        extra = []
        for path in sorted(artifact_dir.iterdir(), key=lambda item: item.name):
            if not path.is_file():
                continue
            if path.name in known_names:
                continue
            extra.append(path.name)
        return extra

    def _artifact_entries(
        self,
        task_id: str,
        artifact_dir: Path,
        artifact_names: list[str],
    ) -> list[dict[str, Any]]:
        entries = []
        for name in artifact_names:
            path = artifact_dir / name
            entries.append(
                {
                    "name": name,
                    "exists": path.exists(),
                    "detail_url": f"/tasks/{task_id}/artifacts/{name}",
                    "download_url": f"/tasks/{task_id}/download/{name}",
                    "size_bytes": path.stat().st_size if path.exists() else None,
                }
            )
        return entries

    def _build_approval_state(
        self,
        task: Task,
        release_readiness: str,
        release_blockers: list[str],
    ) -> dict[str, Any]:
        if task.status != "waiting_approval":
            return {
                "can_approve": False,
                "kind": "unavailable",
                "label": "Approval unavailable",
                "reason": "Task is not currently waiting for approval.",
            }
        if task.current_step == "awaiting_release_approval":
            return {
                "can_approve": True,
                "kind": "release",
                "label": "Approve release package",
                "reason": (
                    "Package is waiting for release approval."
                    if release_readiness == "release_ready"
                    else "Release approval is shown because the task is in the release approval state."
                ),
            }
        return {
            "can_approve": True,
            "kind": "review",
            "label": "Approve review package",
            "reason": (
                "Package is waiting for review approval."
                if release_readiness != "release_ready"
                else "Package has blockers even though it is waiting for review approval."
            ),
            "release_blockers": list(release_blockers),
        }

    def _updated_at(self, task: Task, task_path: Path) -> str:
        if task.handoff_history:
            timestamp = str(task.handoff_history[-1].get("timestamp", "")).strip()
            if timestamp:
                return timestamp
        try:
            return datetime.fromtimestamp(task_path.stat().st_mtime).isoformat()
        except OSError:
            return ""

    def _sortable_updated_at(self, value: str) -> str:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat()
        except ValueError:
            return value

    def _warning_summary_from(self, *sources: Any) -> dict[str, Any]:
        for source in sources:
            if isinstance(source, dict):
                return {
                    "info_count": int(source.get("info_count", 0)),
                    "warning_count": int(source.get("warning_count", 0)),
                    "blocking_warning_count": int(source.get("blocking_warning_count", 0)),
                    "has_blocking_warning": bool(source.get("has_blocking_warning", False)),
                }
        return dict(DEFAULT_WARNING_SUMMARY)

    def _first_non_empty(self, *values: Any) -> Any:
        for value in values:
            if value is None:
                continue
            if isinstance(value, str) and not value.strip():
                continue
            if isinstance(value, (list, dict)) and not value:
                continue
            return value
        return None

    def _normalize_string_list(self, payload: Any) -> list[str]:
        if not isinstance(payload, list):
            return []
        return [str(item).strip() for item in payload if str(item).strip()]

    def _merge_string_lists(self, *payloads: Any) -> list[str]:
        merged: list[str] = []
        for payload in payloads:
            for item in self._normalize_string_list(payload):
                if item not in merged:
                    merged.append(item)
        return merged

    def _is_expected_artifact_name(
        self,
        context: dict[str, Any],
        artifact_name: str,
    ) -> bool:
        for group_name in (
            "native_files",
            "review_files",
            "pdf_files",
            "packet_files",
            "additional_files",
        ):
            for entry in context["artifacts"][group_name]:
                if entry["name"] == artifact_name:
                    return True
        return artifact_name in {
            "summary.md",
            "package_summary.json",
            "approval_packet.json",
            "release_packet.json",
            "cad_manifest.json",
            "bom.csv",
        }

    def _missing_reason(self, context: dict[str, Any], artifact_name: str) -> str:
        release_readiness = context["release_readiness"]
        if artifact_name == "release_packet.json" and release_readiness != "release_ready":
            return (
                "release_packet.json is not generated unless the package is release_ready. "
                f"Current release classification: {release_readiness}."
            )
        if artifact_name.endswith(".pdf"):
            return "PDF review artifact was not generated in this package."
        if artifact_name == "bom.csv":
            return "BOM artifact is unavailable."
        return "Artifact is unavailable or was not generated for this task."
