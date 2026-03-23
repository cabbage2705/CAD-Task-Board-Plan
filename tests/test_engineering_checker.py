from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from app.workers.checker_worker import CheckerWorker


class EngineeringCheckerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_dir = (
            Path(__file__).resolve().parent.parent
            / ".test_runs"
            / f"run-{uuid4().hex[:8]}"
        )
        self.artifact_dir = self.base_dir / "board" / "artifacts" / "task-checker"
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self.worker = CheckerWorker()

    def tearDown(self) -> None:
        shutil.rmtree(self.base_dir, ignore_errors=True)

    def test_engineering_checker_computes_safe_numeric_results(self) -> None:
        spec = {
            "task_id": "task-checker",
            "title": "Safe shaft",
            "user_goal": "Validate a safe shaft under torsion",
            "inferred_design_type": "general_part",
            "required_inputs": ["diameter", "torque", "material"],
            "missing_inputs": [],
            "engineering_inputs": {
                "outer_diameter_mm": 20.0,
                "inner_diameter_mm": 0.0,
                "applied_torque_nm": 10.0,
                "yield_shear_mpa": 145.0,
            },
            "assumptions": [],
        }
        (self.artifact_dir / "spec.json").write_text(
            json.dumps(spec, indent=2),
            encoding="utf-8",
        )

        result = self.worker.run(self.artifact_dir)

        self.assertEqual(result.status, "SAFE")
        self.assertIsNotNone(result.report_path)
        self.assertGreater(result.numeric_results["safety_factor"], 1.5)

    def test_engineering_checker_fails_when_safety_factor_is_too_low(self) -> None:
        spec = {
            "task_id": "task-checker",
            "title": "Unsafe shaft",
            "user_goal": "Validate an unsafe shaft under torsion",
            "inferred_design_type": "general_part",
            "required_inputs": ["diameter", "torque", "material"],
            "missing_inputs": [],
            "engineering_inputs": {
                "outer_diameter_mm": 8.0,
                "inner_diameter_mm": 0.0,
                "applied_torque_nm": 80.0,
                "yield_shear_mpa": 60.0,
            },
            "assumptions": [],
        }
        (self.artifact_dir / "spec.json").write_text(
            json.dumps(spec, indent=2),
            encoding="utf-8",
        )

        result = self.worker.run(self.artifact_dir)

        self.assertEqual(result.status, "FAILED")
        self.assertLess(result.numeric_results["safety_factor"], 1.5)
        self.assertTrue(any("Safety factor" in reason for reason in result.reasons))

    def test_engineering_checker_computes_safe_slider_crank_results(self) -> None:
        spec = {
            "task_id": "task-slider",
            "title": "Slider crank demo",
            "user_goal": "Validate a safe slider-crank layout.",
            "mechanism_type": "slider_crank",
            "required_inputs": [
                "crank radius",
                "connecting rod length",
                "slider block dimensions",
                "material",
            ],
            "missing_inputs": [],
            "engineering_inputs": {
                "crank_radius_mm": 40.0,
                "connecting_rod_length_mm": 140.0,
                "slider_stroke_mm": 80.0,
            },
            "assumptions": [],
        }
        (self.artifact_dir / "spec.json").write_text(
            json.dumps(spec, indent=2),
            encoding="utf-8",
        )

        result = self.worker.run(self.artifact_dir)

        self.assertEqual(result.status, "SAFE")
        self.assertEqual(result.numeric_results["sanity_ok"], 1.0)
        self.assertEqual(result.numeric_results["stroke_error_mm"], 0.0)
        self.assertGreater(result.numeric_results["rod_to_radius_ratio"], 1.0)

    def test_engineering_checker_rejects_invalid_slider_crank_geometry(self) -> None:
        spec = {
            "task_id": "task-slider",
            "title": "Invalid slider crank demo",
            "user_goal": "Validate an inconsistent slider-crank layout.",
            "mechanism_type": "slider_crank",
            "required_inputs": [
                "crank radius",
                "connecting rod length",
                "slider block dimensions",
                "material",
            ],
            "missing_inputs": [],
            "engineering_inputs": {
                "crank_radius_mm": 50.0,
                "connecting_rod_length_mm": 40.0,
                "slider_stroke_mm": 60.0,
            },
            "assumptions": [],
        }
        (self.artifact_dir / "spec.json").write_text(
            json.dumps(spec, indent=2),
            encoding="utf-8",
        )

        result = self.worker.run(self.artifact_dir)

        self.assertEqual(result.status, "FAILED")
        self.assertEqual(result.numeric_results["sanity_ok"], 0.0)
        self.assertTrue(any("Slider-crank geometry assumptions" in reason for reason in result.reasons))

    def test_engineering_checker_computes_safe_gear_train_results(self) -> None:
        spec = {
            "task_id": "task-gears",
            "title": "Gear train demo",
            "user_goal": "Validate a safe gear-train layout.",
            "mechanism_type": "gear_train",
            "required_inputs": [
                "gear tooth counts",
                "pitch diameters",
                "center distances",
                "material",
            ],
            "missing_inputs": [],
            "engineering_inputs": {
                "gear_count": 3.0,
                "driver_tooth_count": 30.0,
                "idler_tooth_count": 20.0,
                "output_tooth_count": 40.0,
                "driver_pitch_diameter_mm": 90.0,
                "idler_pitch_diameter_mm": 60.0,
                "output_pitch_diameter_mm": 120.0,
                "driver_to_idler_center_distance_mm": 75.0,
                "idler_to_output_center_distance_mm": 90.0,
            },
            "assumptions": [],
        }
        (self.artifact_dir / "spec.json").write_text(
            json.dumps(spec, indent=2),
            encoding="utf-8",
        )

        result = self.worker.run(self.artifact_dir)

        self.assertEqual(result.status, "SAFE")
        self.assertEqual(result.numeric_results["sanity_ok"], 1.0)
        self.assertEqual(
            result.numeric_results["driver_to_idler_center_error_mm"],
            0.0,
        )
        self.assertEqual(
            result.numeric_results["idler_to_output_center_error_mm"],
            0.0,
        )
        self.assertGreater(result.numeric_results["overall_ratio"], 1.0)

    def test_engineering_checker_computes_safe_combined_results(self) -> None:
        spec = {
            "task_id": "task-combined",
            "title": "Slider crank with gear train demo",
            "user_goal": "Validate a safe combined slider-crank and gear-train layout.",
            "mechanism_type": "slider_crank_with_gear_train",
            "required_inputs": [
                "crank radius",
                "connecting rod length",
                "slider stroke",
                "gear tooth counts",
                "pitch diameters",
                "center distances",
                "coupling assumptions",
                "material",
            ],
            "missing_inputs": [],
            "engineering_inputs": {
                "crank_radius_mm": 40.0,
                "connecting_rod_length_mm": 140.0,
                "slider_stroke_mm": 80.0,
                "gear_count": 3.0,
                "driver_tooth_count": 30.0,
                "idler_tooth_count": 20.0,
                "output_tooth_count": 40.0,
                "driver_pitch_diameter_mm": 90.0,
                "idler_pitch_diameter_mm": 60.0,
                "output_pitch_diameter_mm": 120.0,
                "driver_to_idler_center_distance_mm": 75.0,
                "idler_to_output_center_distance_mm": 90.0,
            },
            "assumptions": [],
        }
        (self.artifact_dir / "spec.json").write_text(
            json.dumps(spec, indent=2),
            encoding="utf-8",
        )

        result = self.worker.run(self.artifact_dir)

        self.assertEqual(result.status, "SAFE")
        self.assertEqual(result.numeric_results["slider_crank_sanity_ok"], 1.0)
        self.assertEqual(result.numeric_results["gear_train_sanity_ok"], 1.0)
        self.assertEqual(result.numeric_results["sanity_ok"], 1.0)

    def test_engineering_checker_rejects_invalid_gear_train_geometry(self) -> None:
        spec = {
            "task_id": "task-gears",
            "title": "Invalid gear train demo",
            "user_goal": "Validate an inconsistent gear-train layout.",
            "mechanism_type": "gear_train",
            "required_inputs": [
                "gear tooth counts",
                "pitch diameters",
                "center distances",
                "material",
            ],
            "missing_inputs": [],
            "engineering_inputs": {
                "gear_count": 3.0,
                "driver_tooth_count": 30.0,
                "idler_tooth_count": 20.0,
                "output_tooth_count": 40.0,
                "driver_pitch_diameter_mm": 90.0,
                "idler_pitch_diameter_mm": 60.0,
                "output_pitch_diameter_mm": 120.0,
                "driver_to_idler_center_distance_mm": 60.0,
                "idler_to_output_center_distance_mm": 70.0,
            },
            "assumptions": [],
        }
        (self.artifact_dir / "spec.json").write_text(
            json.dumps(spec, indent=2),
            encoding="utf-8",
        )

        result = self.worker.run(self.artifact_dir)

        self.assertEqual(result.status, "FAILED")
        self.assertEqual(result.numeric_results["sanity_ok"], 0.0)
        self.assertTrue(
            any("Gear-train geometry assumptions" in reason for reason in result.reasons)
        )

    def test_engineering_checker_rejects_invalid_combined_geometry(self) -> None:
        spec = {
            "task_id": "task-combined",
            "title": "Invalid combined demo",
            "user_goal": "Validate an inconsistent combined slider-crank and gear-train layout.",
            "mechanism_type": "slider_crank_with_gear_train",
            "required_inputs": [
                "crank radius",
                "connecting rod length",
                "slider stroke",
                "gear tooth counts",
                "pitch diameters",
                "center distances",
                "coupling assumptions",
                "material",
            ],
            "missing_inputs": [],
            "engineering_inputs": {
                "crank_radius_mm": 50.0,
                "connecting_rod_length_mm": 40.0,
                "slider_stroke_mm": 60.0,
                "gear_count": 3.0,
                "driver_tooth_count": 30.0,
                "idler_tooth_count": 20.0,
                "output_tooth_count": 40.0,
                "driver_pitch_diameter_mm": 90.0,
                "idler_pitch_diameter_mm": 60.0,
                "output_pitch_diameter_mm": 120.0,
                "driver_to_idler_center_distance_mm": 60.0,
                "idler_to_output_center_distance_mm": 70.0,
            },
            "assumptions": [],
        }
        (self.artifact_dir / "spec.json").write_text(
            json.dumps(spec, indent=2),
            encoding="utf-8",
        )

        result = self.worker.run(self.artifact_dir)

        self.assertEqual(result.status, "FAILED")
        self.assertEqual(result.numeric_results["sanity_ok"], 0.0)
        self.assertTrue(
            any("Combined slider-crank and gear-train geometry assumptions" in reason for reason in result.reasons)
        )
