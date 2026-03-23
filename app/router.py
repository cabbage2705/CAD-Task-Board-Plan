from __future__ import annotations

from dataclasses import dataclass

from app.models import Task

BLOCKING_STATUSES = {"need_clarification", "waiting_approval", "done", "failed"}

ALLOWED_TRANSITIONS = {
    "inbox": {"planning", "need_clarification", "failed"},
    "need_clarification": {"inbox", "planning", "failed"},
    "planning": {"engineering_check", "need_clarification", "failed"},
    "engineering_check": {"cad_execution", "planning", "need_clarification", "failed"},
    "cad_execution": {"qa_review", "need_clarification", "failed"},
    "qa_review": {"waiting_approval", "done", "need_clarification", "failed"},
    "waiting_approval": {"planning", "done", "failed"},
    "failed": set(),
    "done": set(),
}


@dataclass(frozen=True)
class RouteDecision:
    next_status: str
    owner_agent: str
    current_step: str
    note: str


class TaskRouter:
    def is_blocked(self, task: Task) -> bool:
        return task.status in BLOCKING_STATUSES and (
            task.status != "need_clarification" or bool(task.missing_inputs)
        )

    def validate_transition(self, current_status: str, next_status: str) -> None:
        allowed = ALLOWED_TRANSITIONS.get(current_status, set())
        if next_status not in allowed:
            raise ValueError(
                f"Invalid transition: {current_status} -> {next_status}. "
                f"Allowed: {sorted(allowed)}"
            )

    def route(self, task: Task) -> RouteDecision:
        if task.missing_inputs:
            return RouteDecision(
                next_status="need_clarification",
                owner_agent="manager",
                current_step="awaiting_user_input",
                note="Manager paused routing because required inputs are missing.",
            )

        if task.status == "inbox":
            return RouteDecision(
                next_status="planning",
                owner_agent="planner",
                current_step="planner_breakdown",
                note="Manager handed task to planner for decomposition.",
            )

        if task.status == "planning":
            return RouteDecision(
                next_status="engineering_check",
                owner_agent="checker",
                current_step="engineering_review",
                note="Planner completed the plan; checker is validating feasibility.",
            )

        if task.status == "engineering_check":
            return RouteDecision(
                next_status="cad_execution",
                owner_agent="cad_executor",
                current_step="cad_modeling",
                note="Checker approved the task; cad_executor can build the model.",
            )

        if task.status == "cad_execution":
            return RouteDecision(
                next_status="qa_review",
                owner_agent="qa_docs",
                current_step="qa_and_documentation",
                note="CAD execution finished; qa_docs is reviewing output and docs.",
            )

        if task.status == "qa_review":
            if task.approval_required:
                return RouteDecision(
                    next_status="waiting_approval",
                    owner_agent="manager",
                    current_step="awaiting_approval",
                    note="QA finished and the task is waiting for user approval.",
                )
            return RouteDecision(
                next_status="done",
                owner_agent="manager",
                current_step="completed",
                note="QA finished and the task is complete.",
            )

        raise ValueError(f"Task in status '{task.status}' cannot be auto-routed.")
