from __future__ import annotations

import io
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from app.manager import BoardManager
from app.workers.cad_executor_worker import CadExecutorWorker
from tests.test_run_task import FakeCadRunner, ReleaseReadyCadRunner
from ui.app import create_dashboard_app


def call_wsgi_app(
    app,
    path: str,
    *,
    method: str = "GET",
    query_string: str = "",
    body: bytes = b"",
) -> tuple[str, dict[str, str], str]:
    captured: dict[str, object] = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = {key: value for key, value in headers}

    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": query_string,
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
        "wsgi.errors": io.StringIO(),
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
        "SERVER_NAME": "localhost",
        "SERVER_PORT": "8787",
    }
    payload = b"".join(app(environ, start_response))
    text = payload.decode("utf-8", errors="replace")
    return (
        str(captured.get("status", "")),
        dict(captured.get("headers", {})),
        text,
    )


class DashboardUiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_dir = (
            Path(__file__).resolve().parent.parent
            / ".test_runs"
            / f"ui-{uuid4().hex[:8]}"
        )
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.manager = BoardManager(self.base_dir)
        self.app = create_dashboard_app(self.base_dir)

    def tearDown(self) -> None:
        shutil.rmtree(self.base_dir, ignore_errors=True)

    def test_board_view_loads_with_existing_tasks(self) -> None:
        task = self.manager.create_task(
            title="Dashboard board test",
            user_goal="Render a board row in the operator dashboard.",
        )

        status, _headers, text = call_wsgi_app(self.app, "/board")

        self.assertEqual("200 OK", status)
        self.assertIn(task.task_id, text)
        self.assertIn("CAD Operator Dashboard", text)

    def test_task_detail_renders_when_task_has_packets(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Review bundle task",
            user_goal="Create a review package for task detail rendering.",
        )
        manager.run_task(task.task_id)

        status, _headers, text = call_wsgi_app(self.app, f"/tasks/{task.task_id}")

        self.assertEqual("200 OK", status)
        self.assertIn("summary.md", text)
        self.assertIn("approval_packet.json", text)
        self.assertIn("review_only", text)

    def test_task_detail_still_renders_when_release_packet_is_missing(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Review only task",
            user_goal="Stay review only without a release packet.",
        )
        manager.run_task(task.task_id)

        status, _headers, text = call_wsgi_app(self.app, f"/tasks/{task.task_id}")

        self.assertEqual("200 OK", status)
        self.assertIn("release_packet.json", text)
        self.assertIn("review_only", text)

    def test_packet_json_pretty_view_does_not_crash(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Packet detail task",
            user_goal="Create a package summary view.",
        )
        manager.run_task(task.task_id)

        status, _headers, text = call_wsgi_app(
            self.app,
            f"/tasks/{task.task_id}/artifacts/package_summary.json",
        )

        self.assertEqual("200 OK", status)
        self.assertIn("JSON payload", text)
        self.assertIn("review_bundle_version", text)

    def test_approval_action_is_only_available_in_waiting_state(self) -> None:
        review_manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        waiting_task = review_manager.create_task(
            title="Waiting review task",
            user_goal="Wait for review approval.",
            approval_required=True,
        )
        review_manager.run_task(waiting_task.task_id)

        done_task = review_manager.create_task(
            title="Done task",
            user_goal="Complete without waiting for approval.",
        )
        review_manager.run_task(done_task.task_id)

        waiting_status, _headers, waiting_text = call_wsgi_app(
            self.app,
            f"/tasks/{waiting_task.task_id}/approval",
        )
        done_status, _headers, done_text = call_wsgi_app(
            self.app,
            f"/tasks/{done_task.task_id}/approval",
        )

        self.assertEqual("200 OK", waiting_status)
        self.assertIn("Approve review package", waiting_text)
        self.assertEqual("200 OK", done_status)
        self.assertIn("Approval unavailable", done_text)

    def test_approve_review_package_updates_state(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Approve review package task",
            user_goal="Move through review approval in the dashboard.",
            approval_required=True,
        )
        manager.run_task(task.task_id)

        status, headers, _text = call_wsgi_app(
            self.app,
            f"/tasks/{task.task_id}/approval",
            method="POST",
        )
        updated_task = self.manager.get_task(task.task_id)

        self.assertEqual("303 See Other", status)
        self.assertIn("/tasks/", headers.get("Location", ""))
        self.assertEqual("done", updated_task.status)
        self.assertEqual("approved", updated_task.current_step)

    def test_approve_release_package_updates_state(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=ReleaseReadyCadRunner()),
        )
        task = manager.create_task(
            title="Approve release package task",
            user_goal="Move through release approval in the dashboard.",
            approval_required=True,
        )
        manager.run_task(task.task_id)

        page_status, _headers, page_text = call_wsgi_app(
            self.app,
            f"/tasks/{task.task_id}/approval",
        )
        post_status, headers, _text = call_wsgi_app(
            self.app,
            f"/tasks/{task.task_id}/approval",
            method="POST",
        )
        updated_task = self.manager.get_task(task.task_id)

        self.assertEqual("200 OK", page_status)
        self.assertIn("Approve release package", page_text)
        self.assertEqual("303 See Other", post_status)
        self.assertIn("/tasks/", headers.get("Location", ""))
        self.assertEqual("done", updated_task.status)
        self.assertEqual("approved", updated_task.current_step)

    def test_missing_artifact_does_not_crash_ui(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Missing release packet detail task",
            user_goal="Show missing release packet without crashing.",
        )
        manager.run_task(task.task_id)

        status, _headers, text = call_wsgi_app(
            self.app,
            f"/tasks/{task.task_id}/artifacts/release_packet.json",
        )

        self.assertEqual("200 OK", status)
        self.assertIn("Artifact unavailable", text)
        self.assertIn("release_packet.json is not generated", text)
