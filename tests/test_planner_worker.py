from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from app.manager import BoardManager
from app.models import Task
from app.workers.cad_executor_worker import CadExecutorWorker
from app.workers.planner_worker import PlannerWorker
from tests.test_run_task import FakeCadRunner


class PlannerWorkerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_dir = (
            Path(__file__).resolve().parent.parent
            / ".test_runs"
            / f"planner-{uuid4().hex[:8]}"
        )
        self.artifact_dir = self.base_dir / "board" / "artifacts" / "task-planner"
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self.worker = PlannerWorker()

    def tearDown(self) -> None:
        shutil.rmtree(self.base_dir, ignore_errors=True)

    def test_planner_emits_canonical_fields_for_torsion_rig_tasks(self) -> None:
        task = Task(
            task_id="task-torsion",
            title="Torsion machine basic set",
            user_goal="Create a torsion shaft and clamp review package.",
        )

        result = self.worker.run(task, self.artifact_dir)

        self.assertTrue(result.success)
        self.assertIsNotNone(result.spec)
        spec = result.spec or {}
        self.assertEqual("torsion_rig", spec["design_family"])
        self.assertEqual("torsion_rig", spec["mechanism_type"])
        self.assertEqual("torsion_rig_native_v1", spec["generation_strategy"])
        self.assertEqual("1.5", spec["generator_version"])
        self.assertEqual(
            ["main_torsion_shaft", "clamp_jaw"],
            spec["parts_to_generate"],
        )
        self.assertEqual(
            ["torsion_machine_assembly"],
            spec["assemblies_to_generate"],
        )
        self.assertEqual(
            spec["required_inputs"],
            spec["required_inputs_by_family"]["torsion_rig"],
        )
        self.assertEqual([], spec["clarification_requirements"])
        self.assertEqual("cad_runner_input_v2", spec["runner_input_schema_version"])
        self.assertEqual("torsion_rig", spec["mate_plan"]["mechanism_type"])
        self.assertEqual(2, spec["mate_plan"]["planned_mate_count"])

    def test_planner_classifies_plate_bracket_with_placeholder_strategy(self) -> None:
        task = Task(
            task_id="task-bracket",
            title="Motor mounting bracket",
            user_goal="Create a plate bracket for a NEMA17 motor mount.",
            missing_inputs=["hole pattern"],
        )

        result = self.worker.run(task, self.artifact_dir)

        self.assertTrue(result.success)
        self.assertIsNotNone(result.spec)
        spec = result.spec or {}
        self.assertEqual("plate_bracket", spec["design_family"])
        self.assertEqual("plate_bracket", spec["mechanism_type"])
        self.assertEqual("plate_bracket_placeholder_v1", spec["generation_strategy"])
        self.assertEqual(
            "placeholder_execution_adapter",
            spec["topology"]["execution_mode"],
        )
        self.assertIn("plate_bracket", spec["geometry_parameters"])
        self.assertEqual(
            "hole pattern",
            spec["clarification_requirements"][0]["input_name"],
        )
        self.assertTrue(
            any("placeholder execution package" in item for item in spec["assumptions"])
        )

    def test_planner_classifies_slider_crank_with_native_strategy(self) -> None:
        task = Task(
            task_id="task-slider",
            title="Slider crank demo",
            user_goal="Create a tay quay con truot review package for mechanism layout review.",
        )

        result = self.worker.run(task, self.artifact_dir)

        self.assertTrue(result.success)
        spec = result.spec or {}
        self.assertEqual("slider_crank", spec["design_family"])
        self.assertEqual("slider_crank", spec["mechanism_type"])
        self.assertEqual("slider_crank_native_v1", spec["generation_strategy"])
        self.assertEqual("1.5b", spec["generator_version"])
        self.assertEqual(
            ["crank_disk", "connecting_rod", "slider_block"],
            spec["parts_to_generate"],
        )
        self.assertEqual(["slider_crank_assembly"], spec["assemblies_to_generate"])
        self.assertEqual("native_family", spec["topology"]["execution_mode"])
        self.assertIn("slider_crank", spec["geometry_parameters"])
        self.assertEqual("cad_runner_input_v2", spec["runner_input_schema_version"])
        self.assertEqual(
            "slider_crank_basic_alignment_plan",
            spec["mate_plan"]["plan_name"],
        )
        self.assertTrue(
            any("native slider-crank CAD generator path" in item for item in spec["assumptions"])
        )

    def test_planner_classifies_gear_train_with_native_strategy(self) -> None:
        task = Task(
            task_id="task-gears",
            title="Three gear train demo",
            user_goal="Create a 3 bánh răng review package for a gear train layout study.",
        )

        result = self.worker.run(task, self.artifact_dir)

        self.assertTrue(result.success)
        spec = result.spec or {}
        self.assertEqual("gear_train", spec["design_family"])
        self.assertEqual("gear_train", spec["mechanism_type"])
        self.assertEqual("gear_train_native_v1", spec["generation_strategy"])
        self.assertEqual("1.6", spec["generator_version"])
        self.assertEqual(
            ["driver_gear", "idler_gear", "output_gear"],
            spec["parts_to_generate"],
        )
        self.assertEqual(["gear_train_assembly"], spec["assemblies_to_generate"])
        self.assertEqual("native_family", spec["topology"]["execution_mode"])
        self.assertIn("gear_train", spec["geometry_parameters"])
        self.assertEqual("cad_runner_input_v2", spec["runner_input_schema_version"])
        self.assertEqual(2, spec["mate_plan"]["planned_mate_count"])
        self.assertTrue(
            any("native gear-train CAD generator path" in item for item in spec["assumptions"])
        )

    def test_planner_classifies_combined_mechanism_with_native_strategy(self) -> None:
        task = Task(
            task_id="task-combined",
            title="Slider crank with three gears demo",
            user_goal="Create a tay quay con truot 3 banh rang review package for combined layout study.",
        )

        result = self.worker.run(task, self.artifact_dir)

        self.assertTrue(result.success)
        spec = result.spec or {}
        self.assertEqual("slider_crank_with_gear_train", spec["design_family"])
        self.assertEqual("slider_crank_with_gear_train", spec["mechanism_type"])
        self.assertEqual(
            "slider_crank_with_gear_train_native_v1",
            spec["generation_strategy"],
        )
        self.assertEqual("1.7", spec["generator_version"])
        self.assertEqual(
            [
                "crank_disk",
                "connecting_rod",
                "slider_block",
                "driver_gear",
                "idler_gear",
                "output_gear",
            ],
            spec["parts_to_generate"],
        )
        self.assertEqual(
            ["slider_crank_gear_train_assembly"],
            spec["assemblies_to_generate"],
        )
        self.assertEqual("native_family", spec["topology"]["execution_mode"])
        self.assertIn("slider_crank", spec["geometry_parameters"])
        self.assertIn("gear_train", spec["geometry_parameters"])
        self.assertEqual("cad_runner_input_v2", spec["runner_input_schema_version"])
        self.assertEqual(6, spec["mate_plan"]["planned_mate_count"])
        self.assertTrue(
            any("native combined mechanism CAD generator path" in item for item in spec["assumptions"])
        )

    def test_cad_executor_resolves_plate_bracket_via_generator_registry(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Fixture mounting bracket",
            user_goal="Create a plate bracket review package for a fixture base.",
        )

        final_task, _events = manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        spec = json.loads((artifact_dir / "spec.json").read_text(encoding="utf-8"))
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )

        self.assertEqual("done", final_task.status)
        self.assertEqual("plate_bracket", spec["mechanism_type"])
        self.assertEqual("plate_bracket", package_summary["mechanism_type"])
        self.assertEqual(
            "plate_bracket_placeholder_v1",
            package_summary["generation_strategy"],
        )

    def test_cad_executor_resolves_slider_crank_via_generator_registry(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Slider crank demo",
            user_goal="Create a slider crank review package for layout validation.",
        )

        final_task, _events = manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        spec = json.loads((artifact_dir / "spec.json").read_text(encoding="utf-8"))
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )

        self.assertEqual("done", final_task.status)
        self.assertEqual("slider_crank", spec["mechanism_type"])
        self.assertEqual("slider_crank", package_summary["mechanism_type"])
        self.assertEqual(
            "slider_crank_native_v1",
            package_summary["generation_strategy"],
        )
        self.assertEqual(
            ["crank_disk", "connecting_rod", "slider_block"],
            package_summary["planned_parts_to_generate"],
        )
        self.assertFalse(
            any("placeholder execution adapter" in item for item in package_summary["known_limitations"])
        )

    def test_cad_executor_resolves_gear_train_via_generator_registry(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Three gear train demo",
            user_goal="Create a gear train review package for layout validation.",
        )

        final_task, _events = manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        spec = json.loads((artifact_dir / "spec.json").read_text(encoding="utf-8"))
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )

        self.assertEqual("done", final_task.status)
        self.assertEqual("gear_train", spec["mechanism_type"])
        self.assertEqual("gear_train", package_summary["mechanism_type"])
        self.assertEqual(
            "gear_train_native_v1",
            package_summary["generation_strategy"],
        )
        self.assertEqual(
            ["driver_gear", "idler_gear", "output_gear"],
            package_summary["planned_parts_to_generate"],
        )
        self.assertFalse(
            any("placeholder execution adapter" in item for item in package_summary["known_limitations"])
        )

    def test_cad_executor_resolves_combined_mechanism_via_generator_registry(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Slider crank with three gears demo",
            user_goal="Create a tay quay con truot 3 banh rang review package for layout validation.",
        )

        final_task, _events = manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        spec = json.loads((artifact_dir / "spec.json").read_text(encoding="utf-8"))
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )

        self.assertEqual("done", final_task.status)
        self.assertEqual("slider_crank_with_gear_train", spec["mechanism_type"])
        self.assertEqual(
            "slider_crank_with_gear_train",
            package_summary["mechanism_type"],
        )
        self.assertEqual(
            "slider_crank_with_gear_train_native_v1",
            package_summary["generation_strategy"],
        )
        self.assertEqual(
            [
                "crank_disk",
                "connecting_rod",
                "slider_block",
                "driver_gear",
                "idler_gear",
                "output_gear",
            ],
            package_summary["planned_parts_to_generate"],
        )
        self.assertFalse(
            any(
                "placeholder execution adapter" in item
                for item in package_summary["known_limitations"]
            )
        )

    def test_cad_executor_rejects_unsupported_mechanism_type(self) -> None:
        artifact_dir = self.base_dir / "board" / "artifacts" / "task-unsupported"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        spec = {
            "task_id": "task-unsupported",
            "title": "Unsupported mechanism",
            "user_goal": "Try an unsupported mechanism.",
            "mechanism_type": "planetary_train",
            "cad_parameters": {
                "mechanism": {"mechanism_type": "planetary_train"},
                "ring_gear": {
                    "part_name": "ring_gear",
                    "pitch_diameter_mm": 120.0,
                    "thickness_mm": 14.0,
                    "bore_diameter_mm": 14.0,
                    "tooth_count": 60.0,
                },
                "assembly": {
                    "assembly_name": "planetary_train_assembly",
                    "mate_strategy": "basic_alignment",
                },
            },
        }
        report = {
            "status": "SAFE",
            "reasons": [],
            "checked_at": "2026-01-01T00:00:00+00:00",
            "numeric_results": {"safety_factor": 3.0},
        }
        (artifact_dir / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
        (artifact_dir / "check_report.json").write_text(json.dumps(report), encoding="utf-8")

        worker = CadExecutorWorker(runner=FakeCadRunner())
        result = worker.run(artifact_dir)

        self.assertFalse(result.success)
        self.assertIn("does not support mechanism_type 'planetary_train'", result.error)
