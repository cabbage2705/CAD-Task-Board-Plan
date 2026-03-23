from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from app.logger import EventLogger
from app.models import Task
from app.router import TaskRouter
from app.state_store import JSONStateStore
from app.workers.cad_executor_worker import CadExecutorWorker
from app.workers.checker_worker import CheckerWorker
from app.workers.planner_worker import PlannerWorker
from app.workers.qa_docs_worker import QaDocsWorker


class BoardManager:
    def __init__(
        self,
        base_dir: Path | None = None,
        cad_executor_worker: CadExecutorWorker | None = None,
        qa_docs_worker: QaDocsWorker | None = None,
    ) -> None:
        self.base_dir = Path(base_dir or Path(__file__).resolve().parent.parent)
        self.store = JSONStateStore(self.base_dir)
        self.logger = EventLogger(self.base_dir)
        self.router = TaskRouter()
        self.planner_worker = PlannerWorker()
        self.checker_worker = CheckerWorker()
        self.cad_executor_worker = cad_executor_worker or CadExecutorWorker()
        self.qa_docs_worker = qa_docs_worker or QaDocsWorker()

    def create_task(
        self,
        title: str,
        user_goal: str,
        required_inputs: list[str] | None = None,
        missing_inputs: list[str] | None = None,
        approval_required: bool = False,
    ) -> Task:
        task_id = f"task-{uuid4().hex[:8]}"
        task = Task(
            task_id=task_id,
            title=title,
            user_goal=user_goal,
            status="inbox",
            owner_agent="manager",
            current_step="manager_triage",
            required_inputs=required_inputs or [],
            missing_inputs=missing_inputs or [],
            approval_required=approval_required,
        )
        self.store.create_artifact_dir(task_id)
        self.store.save_task(task)
        return task

    def get_task(self, task_id: str) -> Task:
        return self.store.load_task(task_id)

    def list_board(self) -> list[dict[str, str]]:
        rows = []
        for task in self.store.list_tasks():
            rows.append(
                {
                    "task_id": task.task_id,
                    "title": task.title,
                    "status": task.status,
                    "owner_agent": task.owner_agent,
                    "current_step": task.current_step,
                }
            )
        return rows

    def route_task(
        self,
        task_id: str,
        until_blocked: bool = False,
    ) -> tuple[Task, list[dict[str, str]]]:
        task = self.get_task(task_id)
        events: list[dict[str, str]] = []

        while True:
            if task.status in {"done", "waiting_approval", "failed"}:
                break

            if task.status == "need_clarification" and task.missing_inputs:
                break

            if task.status == "need_clarification" and not task.missing_inputs:
                task = self._transition(
                    task=task,
                    next_status="planning",
                    owner_agent="planner",
                    current_step="planner_breakdown",
                    note="Clarification received; manager handed the task back to planner.",
                    last_error="",
                )
                events.append(task.handoff_history[-1])
                if not until_blocked:
                    break
                continue

            decision = self.router.route(task)
            task = self._transition(
                task=task,
                next_status=decision.next_status,
                owner_agent=decision.owner_agent,
                current_step=decision.current_step,
                note=decision.note,
                last_error="",
            )
            events.append(task.handoff_history[-1])

            if not until_blocked or task.status in {
                "need_clarification",
                "waiting_approval",
                "failed",
                "done",
            }:
                break

        return task, events

    def run_task(self, task_id: str) -> tuple[Task, list[dict[str, str]]]:
        task = self.get_task(task_id)
        events: list[dict[str, str]] = []

        while True:
            if self.router.is_blocked(task):
                break

            if task.status == "need_clarification" and not task.missing_inputs:
                task = self._transition(
                    task=task,
                    next_status="planning",
                    owner_agent="planner",
                    current_step="planner_breakdown",
                    note="Clarification was resolved; manager resumed planning.",
                    last_error="",
                )
                events.append(task.handoff_history[-1])
                continue

            if task.status == "inbox":
                task = self._transition(
                    task=task,
                    next_status="planning",
                    owner_agent="planner",
                    current_step="planner_breakdown",
                    note="Manager started the automated run loop and handed the task to planner.",
                    last_error="",
                )
                events.append(task.handoff_history[-1])
                continue

            if task.status == "planning":
                task, step_events = self._run_planner(task)
            elif task.status == "engineering_check":
                task, step_events = self._run_checker(task)
            elif task.status == "cad_execution":
                task, step_events = self._run_cad_execution(task)
            elif task.status == "qa_review":
                task, step_events = self._run_qa_docs(task)
            else:
                break

            events.extend(step_events)

        return task, events

    def clarify_task(self, task_id: str, provided_inputs: list[str]) -> Task:
        task = self.get_task(task_id)
        provided = {item.strip() for item in provided_inputs if item.strip()}
        task.missing_inputs = [
            item for item in task.missing_inputs if item not in provided
        ]
        for item in provided:
            if item not in task.required_inputs:
                task.required_inputs.append(item)
        task.last_error = ""
        self.store.save_task(task)
        return task

    def approve_task(self, task_id: str) -> Task:
        task = self.get_task(task_id)
        if task.status != "waiting_approval":
            raise ValueError("Only tasks waiting for approval can be approved.")
        return self._transition(
            task=task,
            next_status="done",
            owner_agent="manager",
            current_step="approved",
            note="User approved the task.",
            last_error="",
        )

    def _run_planner(self, task: Task) -> tuple[Task, list[dict[str, str]]]:
        artifact_dir = self.store.create_artifact_dir(task.task_id)
        result = self.planner_worker.run(task, artifact_dir)

        if not result.success or result.spec is None or result.spec_path is None:
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="planner_failed",
                note="Planner could not create a valid spec.json artifact.",
                last_error=result.error or "Planner could not create a valid spec.json artifact.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        self._register_artifact(task, result.spec_path)
        if not self._validate_stage_artifacts("planning", artifact_dir):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="planner_failed",
                note="Planner did not produce the required planning artifacts.",
                last_error="Planning artifact validation failed.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        if result.spec["required_inputs"]:
            task.required_inputs = list(result.spec["required_inputs"])
        task.missing_inputs = list(result.spec["missing_inputs"])

        if task.missing_inputs:
            updated_task = self._transition(
                task=task,
                next_status="need_clarification",
                owner_agent="manager",
                current_step="awaiting_user_input",
                note="Planner created spec.json but found missing required inputs.",
                last_error="",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        updated_task = self._transition(
            task=task,
            next_status="engineering_check",
            owner_agent="checker",
            current_step="engineering_review",
            note="Planner created spec.json and handed the task to checker.",
            last_error="",
        )
        return updated_task, [updated_task.handoff_history[-1]]

    def _run_checker(self, task: Task) -> tuple[Task, list[dict[str, str]]]:
        artifact_dir = self.store.create_artifact_dir(task.task_id)
        if not self._validate_stage_artifacts("planning", artifact_dir):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="checker_failed",
                note="Checker could not start because planning artifacts are incomplete.",
                last_error="Planning artifacts missing before engineering_check.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        result = self.checker_worker.run(artifact_dir)

        if result.report_path is None:
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="checker_failed",
                note="Checker could not create check_report.json.",
                last_error=result.error or "Checker could not create check_report.json.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        self._register_artifact(task, result.report_path)
        if not self._validate_stage_artifacts("engineering_check", artifact_dir):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="checker_failed",
                note="Checker did not produce the required engineering artifacts.",
                last_error="Engineering artifact validation failed.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        failure_reason = "; ".join(result.reasons)

        if result.status == "FAILED" and result.requires_clarification:
            updated_task = self._transition(
                task=task,
                next_status="need_clarification",
                owner_agent="manager",
                current_step="awaiting_user_input",
                note="Checker found missing required inputs and requested clarification.",
                last_error="",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        if result.status == "FAILED":
            if task.retry_count < 1:
                updated_task = self._transition(
                    task=task,
                    next_status="planning",
                    owner_agent="planner",
                    current_step="planner_rework",
                    note="Checker returned FAILED; sending the task back to planner for one retry.",
                    last_error=failure_reason,
                    retry_count=task.retry_count + 1,
                )
                return updated_task, [updated_task.handoff_history[-1]]

            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="checker_failed",
                note="Checker returned FAILED again after the retry budget was used.",
                last_error=failure_reason,
            )
            return updated_task, [updated_task.handoff_history[-1]]

        updated_task = self._transition(
            task=task,
            next_status="cad_execution",
            owner_agent="cad_executor",
            current_step="cad_modeling",
            note="Checker marked the task SAFE and handed it to cad_executor.",
            last_error="",
        )
        return updated_task, [updated_task.handoff_history[-1]]

    def _run_cad_execution(self, task: Task) -> tuple[Task, list[dict[str, str]]]:
        artifact_dir = self.store.create_artifact_dir(task.task_id)
        if not self._validate_stage_artifacts("engineering_check", artifact_dir):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="cad_failed",
                note="cad_executor could not start because engineering artifacts are incomplete.",
                last_error="Engineering artifacts missing before cad_execution.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        result = self.cad_executor_worker.run(artifact_dir)
        if (
            not result.success
            or result.shaft_path is None
            or result.clamp_path is None
            or result.assembly_path is None
            or result.step_path is None
            or result.manifest_path is None
            or result.bom_path is None
            or result.package_summary_path is None
            or not result.native_file_paths
        ):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="cad_failed",
                note="cad_executor could not produce the required execution artifacts.",
                last_error=result.error or "cad_executor failed to create outputs.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        for native_path in result.native_file_paths:
            self._register_artifact(task, native_path)
        self._register_artifact(task, result.step_path)
        self._register_artifact(task, result.manifest_path)
        self._register_artifact(task, result.bom_path)
        self._register_artifact(task, result.package_summary_path)
        if not self._validate_stage_artifacts("cad_execution", artifact_dir):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="cad_failed",
                note="cad_executor outputs failed artifact validation.",
                last_error="CAD artifact validation failed.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        updated_task = self._transition(
            task=task,
            next_status="qa_review",
            owner_agent="qa_docs",
            current_step="qa_and_documentation",
            note="cad_executor produced execution artifacts and handed the task to qa_docs.",
            last_error="",
        )
        return updated_task, [updated_task.handoff_history[-1]]

    def _run_qa_docs(self, task: Task) -> tuple[Task, list[dict[str, str]]]:
        artifact_dir = self.store.create_artifact_dir(task.task_id)
        if not self._validate_stage_artifacts("cad_execution", artifact_dir):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="qa_failed",
                note="qa_docs could not start because CAD execution artifacts are incomplete.",
                last_error="CAD artifacts missing before qa_review.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        result = self.qa_docs_worker.run(task, artifact_dir)

        if (
            not result.success
            or result.summary_path is None
            or result.approval_packet_path is None
        ):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="qa_failed",
                note="qa_docs could not create the required approval packet or summary.",
                last_error=result.error
                or "qa_docs could not create approval_packet.json and summary.md.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        self._register_artifact(task, result.summary_path)
        self._register_artifact(task, result.approval_packet_path)
        if result.release_packet_path is not None:
            self._register_artifact(task, result.release_packet_path)
        if not self.qa_docs_worker.validate_output_contracts(
            task=task,
            artifact_dir=artifact_dir,
            release_readiness=result.release_readiness,
        ):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="qa_failed",
                note="qa_docs produced packets that failed contract validation.",
                last_error="QA packet validation failed.",
            )
            return updated_task, [updated_task.handoff_history[-1]]
        if not self._validate_stage_artifacts(
            "qa_review",
            artifact_dir,
            release_readiness=result.release_readiness,
        ):
            updated_task = self._transition(
                task=task,
                next_status="failed",
                owner_agent="manager",
                current_step="qa_failed",
                note="qa_docs did not produce the required review artifacts.",
                last_error="QA artifact validation failed.",
            )
            return updated_task, [updated_task.handoff_history[-1]]

        release_ready = result.release_readiness == "release_ready"
        review_only = result.release_readiness == "review_only"
        if task.approval_required:
            next_status = "waiting_approval"
            next_step = (
                "awaiting_release_approval"
                if release_ready
                else "awaiting_review_approval"
            )
            if release_ready:
                note = (
                    "qa_docs created a release-ready package and is waiting for release approval."
                )
            elif review_only:
                note = (
                    "qa_docs created a review-only package and is waiting for review approval."
                )
            else:
                note = (
                    "qa_docs created a not-release-ready package and is waiting for review approval with blockers."
                )
        else:
            next_status = "done"
            next_step = (
                "completed_release_package"
                if release_ready
                else "completed_review_package"
            )
            if release_ready:
                note = (
                    "qa_docs created a release-ready package and completed the task."
                )
            elif review_only:
                note = (
                    "qa_docs created a review-only package and completed the task."
                )
            else:
                note = (
                    "qa_docs created a not-release-ready package and completed the task in review mode."
                )
        updated_task = self._transition(
            task=task,
            next_status=next_status,
            owner_agent="manager",
            current_step=next_step,
            note=note,
            last_error="",
        )
        return updated_task, [updated_task.handoff_history[-1]]

    def _register_artifact(self, task: Task, artifact_path: Path) -> None:
        relative_path = artifact_path.relative_to(self.base_dir).as_posix()
        if relative_path not in task.artifacts:
            task.artifacts.append(relative_path)

    def _validate_stage_artifacts(
        self,
        stage: str,
        artifact_dir: Path,
        release_readiness: str | None = None,
    ) -> bool:
        if stage in {"planning", "engineering_check"}:
            required_artifacts = {
                "planning": ("spec.json",),
                "engineering_check": ("spec.json", "check_report.json"),
            }
            return all((artifact_dir / name).exists() for name in required_artifacts[stage])

        manifest_path = artifact_dir / "cad_manifest.json"
        if not manifest_path.exists():
            return False
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return False
        generated_files = manifest.get("generated_files", [])
        exported_files = manifest.get("exported_files", [])
        if not isinstance(generated_files, list) or not isinstance(exported_files, list):
            return False
        required_artifacts = [
            "spec.json",
            "check_report.json",
            *[str(name) for name in generated_files],
            "cad_manifest.json",
            "bom.csv",
            "package_summary.json",
        ]
        step_name = self._resolve_step_artifact_name(manifest, exported_files)
        if step_name:
            required_artifacts.append(step_name)
        if stage == "qa_review":
            required_artifacts.extend(["summary.md", "approval_packet.json"])
        if not all((artifact_dir / name).exists() for name in required_artifacts):
            return False
        if stage != "qa_review":
            return True
        release_packet_path = artifact_dir / "release_packet.json"
        if release_readiness == "release_ready":
            return release_packet_path.exists()
        return not release_packet_path.exists()

    def _resolve_step_artifact_name(
        self,
        manifest: dict[str, object],
        exported_files: list[object],
    ) -> str:
        for item in exported_files:
            name = str(item).strip()
            if name.lower().endswith(".step"):
                return name
        assembly_name = str(manifest.get("assembly_file", "")).strip()
        if assembly_name:
            return "assembly.step"
        return ""

    def _transition(
        self,
        task: Task,
        next_status: str,
        owner_agent: str,
        current_step: str,
        note: str,
        last_error: str,
        retry_count: int | None = None,
    ) -> Task:
        self.router.validate_transition(task.status, next_status)
        event = self.logger.log_handoff(
            task_id=task.task_id,
            from_agent=task.owner_agent,
            to_agent=owner_agent,
            from_status=task.status,
            to_status=next_status,
            current_step=current_step,
            note=note,
        )
        task.status = next_status
        task.owner_agent = owner_agent
        task.current_step = current_step
        task.last_error = last_error
        if retry_count is not None:
            task.retry_count = retry_count
        task.handoff_history.append(event)
        self.store.save_task(task)
        return task
