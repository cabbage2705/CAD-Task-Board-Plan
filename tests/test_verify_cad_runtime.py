from __future__ import annotations

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from uuid import uuid4

from tools.verify_cad_runtime import (
    build_gear_train_runtime_spec,
    build_slider_crank_with_gear_train_runtime_spec,
)


class VerifyCadRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_dir = (
            Path(__file__).resolve().parent.parent
            / ".test_runs"
            / f"run-{uuid4().hex[:8]}"
        )
        self.output_dir = self.base_dir / "runtime_verification"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.script_path = (
            Path(__file__).resolve().parent.parent / "tools" / "verify_cad_runtime.py"
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.base_dir, ignore_errors=True)

    def test_verify_runtime_reports_missing_env_vars(self) -> None:
        env = os.environ.copy()
        env.pop("CAD_RUNNER_COMMAND", None)
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)

        completed = subprocess.run(
            [
                sys.executable,
                str(self.script_path),
                "--output-dir",
                str(self.output_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("CAD_RUNNER_COMMAND configured", completed.stdout)
        self.assertIn("SOLIDWORKS_PART_TEMPLATE configured", completed.stdout)
        self.assertIn("[FAIL]", completed.stdout)

    def test_verify_slider_crank_runtime_reports_missing_env_vars(self) -> None:
        env = os.environ.copy()
        env.pop("CAD_RUNNER_COMMAND", None)
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)

        completed = subprocess.run(
            [
                sys.executable,
                str(self.script_path),
                "--mechanism-type",
                "slider_crank",
                "--output-dir",
                str(self.output_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("CAD_RUNNER_COMMAND configured", completed.stdout)
        self.assertIn("SOLIDWORKS_PART_TEMPLATE configured", completed.stdout)
        self.assertIn("[FAIL]", completed.stdout)

    def test_app_main_verify_slider_crank_runtime_reports_missing_env_vars(self) -> None:
        env = os.environ.copy()
        env.pop("CAD_RUNNER_COMMAND", None)
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)

        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "app.main",
                "verify-slider-crank-runtime",
                "--output-dir",
                str(self.output_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("CAD_RUNNER_COMMAND configured", completed.stdout)
        self.assertIn("SOLIDWORKS_PART_TEMPLATE configured", completed.stdout)
        self.assertIn("[FAIL]", completed.stdout)

    def test_verify_gear_train_runtime_reports_missing_env_vars(self) -> None:
        env = os.environ.copy()
        env.pop("CAD_RUNNER_COMMAND", None)
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)

        completed = subprocess.run(
            [
                sys.executable,
                str(self.script_path),
                "--mechanism-type",
                "gear_train",
                "--output-dir",
                str(self.output_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("CAD_RUNNER_COMMAND configured", completed.stdout)
        self.assertIn("SOLIDWORKS_PART_TEMPLATE configured", completed.stdout)
        self.assertIn("[FAIL]", completed.stdout)

    def test_app_main_verify_gear_train_runtime_reports_missing_env_vars(self) -> None:
        env = os.environ.copy()
        env.pop("CAD_RUNNER_COMMAND", None)
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)

        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "app.main",
                "verify-gear-train-runtime",
                "--output-dir",
                str(self.output_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("CAD_RUNNER_COMMAND configured", completed.stdout)
        self.assertIn("SOLIDWORKS_PART_TEMPLATE configured", completed.stdout)
        self.assertIn("[FAIL]", completed.stdout)

    def test_verify_combined_runtime_reports_missing_env_vars(self) -> None:
        env = os.environ.copy()
        env.pop("CAD_RUNNER_COMMAND", None)
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)

        completed = subprocess.run(
            [
                sys.executable,
                str(self.script_path),
                "--mechanism-type",
                "slider_crank_with_gear_train",
                "--output-dir",
                str(self.output_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("CAD_RUNNER_COMMAND configured", completed.stdout)
        self.assertIn("SOLIDWORKS_PART_TEMPLATE configured", completed.stdout)
        self.assertIn("[FAIL]", completed.stdout)

    def test_app_main_verify_combined_runtime_reports_missing_env_vars(self) -> None:
        env = os.environ.copy()
        env.pop("CAD_RUNNER_COMMAND", None)
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)

        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "app.main",
                "verify-slider-crank-gear-runtime",
                "--output-dir",
                str(self.output_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("CAD_RUNNER_COMMAND configured", completed.stdout)
        self.assertIn("SOLIDWORKS_PART_TEMPLATE configured", completed.stdout)
        self.assertIn("[FAIL]", completed.stdout)

    def test_build_gear_train_runtime_spec_contains_expected_outputs(self) -> None:
        class Args:
            driver_pitch_diameter_mm = 90.0
            driver_thickness_mm = 12.0
            driver_bore_diameter_mm = 12.0
            driver_tooth_count = 30.0
            idler_pitch_diameter_mm = 60.0
            idler_thickness_mm = 12.0
            idler_bore_diameter_mm = 10.0
            idler_tooth_count = 20.0
            output_pitch_diameter_mm = 120.0
            output_thickness_mm = 14.0
            output_bore_diameter_mm = 14.0
            output_tooth_count = 40.0
            driver_to_idler_center_distance_mm = 75.0
            idler_to_output_center_distance_mm = 90.0

        spec = build_gear_train_runtime_spec(self.output_dir, Args())

        self.assertEqual(
            spec["generated_paths"]["shaft"].name,
            "driver_gear.sldprt",
        )
        self.assertEqual(
            spec["generated_paths"]["clamp"].name,
            "idler_gear.sldprt",
        )
        self.assertEqual(
            spec["generated_paths"]["output_gear"].name,
            "output_gear.sldprt",
        )
        self.assertEqual(
            spec["generated_paths"]["assembly"].name,
            "gear_train_assembly.sldasm",
        )
        self.assertEqual(
            spec["generated_paths"]["step"].name,
            "assembly.step",
        )
        self.assertIn("--driven-pitch-diameter-mm", spec["sample_command_args"])
        self.assertIn("--driver-idler-center-distance-mm", spec["sample_command_args"])
        self.assertNotIn("--output-pitch-diameter-mm", spec["sample_command_args"])
        self.assertIn("driver gear exists", [label for label, _ in spec["existence_checks"]])
        self.assertIn("output gear exists", [label for label, _ in spec["existence_checks"]])

    def test_build_combined_runtime_spec_contains_expected_outputs(self) -> None:
        class Args:
            crank_radius_mm = 40.0
            crank_thickness_mm = 12.0
            bore_diameter_mm = 8.0
            pin_diameter_mm = 12.0
            rod_length_mm = 140.0
            rod_width_mm = 24.0
            rod_thickness_mm = 12.0
            big_end_diameter_mm = 24.0
            small_end_diameter_mm = 18.0
            slider_length_mm = 70.0
            slider_width_mm = 45.0
            slider_thickness_mm = 24.0
            slider_hole_diameter_mm = 12.0
            driver_pitch_diameter_mm = 90.0
            driver_thickness_mm = 12.0
            driver_bore_diameter_mm = 12.0
            driver_tooth_count = 30.0
            idler_pitch_diameter_mm = 60.0
            idler_thickness_mm = 12.0
            idler_bore_diameter_mm = 10.0
            idler_tooth_count = 20.0
            output_pitch_diameter_mm = 120.0
            output_thickness_mm = 14.0
            output_bore_diameter_mm = 14.0
            output_tooth_count = 40.0
            driver_to_idler_center_distance_mm = 75.0
            idler_to_output_center_distance_mm = 90.0

        spec = build_slider_crank_with_gear_train_runtime_spec(self.output_dir, Args())

        self.assertEqual(spec["generated_paths"]["shaft"].name, "crank_disk.sldprt")
        self.assertEqual(spec["generated_paths"]["clamp"].name, "connecting_rod.sldprt")
        self.assertEqual(spec["generated_paths"]["slider"].name, "slider_block.sldprt")
        self.assertEqual(spec["generated_paths"]["driver_gear"].name, "driver_gear.sldprt")
        self.assertEqual(spec["generated_paths"]["idler_gear"].name, "idler_gear.sldprt")
        self.assertEqual(spec["generated_paths"]["output_gear"].name, "output_gear.sldprt")
        self.assertEqual(
            spec["generated_paths"]["assembly"].name,
            "slider_crank_gear_train_assembly.sldasm",
        )
        self.assertEqual(spec["generated_paths"]["step"].name, "assembly.step")
        self.assertIn("--driver-output", spec["sample_command_args"])
        self.assertIn("--slider-output", spec["sample_command_args"])
        self.assertIn("--driven-pitch-diameter-mm", spec["sample_command_args"])
        self.assertIn("--driver-idler-center-distance-mm", spec["sample_command_args"])
        self.assertEqual(len(spec["generated_paths"]["native_files"]), 7)
        existence_labels = [label for label, _ in spec["existence_checks"]]
        self.assertIn("crank part exists", existence_labels)
        self.assertIn("driver gear exists", existence_labels)
        self.assertIn("output gear exists", existence_labels)
