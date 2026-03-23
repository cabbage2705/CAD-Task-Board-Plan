from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from app.manager import BoardManager


class StateMachineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_dir = (
            Path(__file__).resolve().parent.parent
            / ".test_runs"
            / f"run-{uuid4().hex[:8]}"
        )
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.manager = BoardManager(self.base_dir)

    def tearDown(self) -> None:
        shutil.rmtree(self.base_dir, ignore_errors=True)

    def test_create_task_persists_json_state(self) -> None:
        task = self.manager.create_task(
            title="Parametric bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        task_path = self.base_dir / "board" / "tasks" / f"{task.task_id}.json"
        self.assertTrue(task_path.exists())

        payload = json.loads(task_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["status"], "inbox")
        self.assertEqual(payload["owner_agent"], "manager")
        self.assertEqual(payload["current_step"], "manager_triage")

    def test_manager_routes_task_to_waiting_approval(self) -> None:
        task = self.manager.create_task(
            title="Gear housing",
            user_goal="Build a printable housing for a small gear train.",
            approval_required=True,
        )

        routed_task, handoffs = self.manager.route_task(
            task.task_id,
            until_blocked=True,
        )

        self.assertEqual(routed_task.status, "waiting_approval")
        self.assertEqual(routed_task.owner_agent, "manager")
        self.assertEqual(routed_task.current_step, "awaiting_approval")
        self.assertEqual(len(handoffs), 5)

        board = self.manager.list_board()
        self.assertEqual(board[0]["owner_agent"], "manager")
        self.assertEqual(board[0]["current_step"], "awaiting_approval")

    def test_invalid_transition_is_rejected_and_handoff_is_logged(self) -> None:
        task = self.manager.create_task(
            title="Motor plate",
            user_goal="Create a motor plate for a NEMA17 mount.",
        )

        with self.assertRaises(ValueError):
            self.manager.router.validate_transition(task.status, "qa_review")

        self.manager.route_task(task.task_id)

        events_path = self.base_dir / "board" / "logs" / "events.log"
        entries = [
            json.loads(line)
            for line in events_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["task_id"], task.task_id)
        self.assertEqual(entries[0]["from_status"], "inbox")
        self.assertEqual(entries[0]["to_status"], "planning")

    def test_failed_is_a_terminal_status(self) -> None:
        with self.assertRaises(ValueError):
            self.manager.router.validate_transition("failed", "planning")
