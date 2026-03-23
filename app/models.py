from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

TASK_STATUSES = (
    "inbox",
    "need_clarification",
    "planning",
    "engineering_check",
    "cad_execution",
    "qa_review",
    "waiting_approval",
    "failed",
    "done",
)


@dataclass
class Task:
    task_id: str
    title: str
    user_goal: str
    status: str = "inbox"
    owner_agent: str = "manager"
    current_step: str = "manager_triage"
    required_inputs: list[str] = field(default_factory=list)
    missing_inputs: list[str] = field(default_factory=list)
    artifacts: list[str] = field(default_factory=list)
    handoff_history: list[dict[str, Any]] = field(default_factory=list)
    approval_required: bool = False
    last_error: str = ""
    retry_count: int = 0

    def __post_init__(self) -> None:
        if self.status not in TASK_STATUSES:
            raise ValueError(f"Unsupported status: {self.status}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "title": self.title,
            "user_goal": self.user_goal,
            "status": self.status,
            "owner_agent": self.owner_agent,
            "current_step": self.current_step,
            "required_inputs": list(self.required_inputs),
            "missing_inputs": list(self.missing_inputs),
            "artifacts": list(self.artifacts),
            "handoff_history": list(self.handoff_history),
            "approval_required": self.approval_required,
            "last_error": self.last_error,
            "retry_count": self.retry_count,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Task":
        return cls(
            task_id=payload["task_id"],
            title=payload["title"],
            user_goal=payload["user_goal"],
            status=payload.get("status", "inbox"),
            owner_agent=payload.get("owner_agent", "manager"),
            current_step=payload.get("current_step", "manager_triage"),
            required_inputs=payload.get("required_inputs", []),
            missing_inputs=payload.get("missing_inputs", []),
            artifacts=payload.get("artifacts", []),
            handoff_history=payload.get("handoff_history", []),
            approval_required=payload.get("approval_required", False),
            last_error=payload.get("last_error", ""),
            retry_count=payload.get("retry_count", 0),
        )
