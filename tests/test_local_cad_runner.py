from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import tools.local_cad_runner as local_cad_runner
from app.workers.cad_executor_worker import CadExecutorWorker, CommandCadRunner


def sample_cad_parameters() -> dict[str, dict[str, float | str]]:
    return {
        "shaft": {
            "part_name": "main_torsion_shaft",
            "shaft_length_mm": 120.0,
            "shaft_diameter_mm": 20.0,
        },
        "clamp_jaw": {
            "part_name": "clamp_jaw",
            "jaw_length_mm": 50.0,
            "jaw_width_mm": 40.0,
            "jaw_thickness_mm": 20.0,
            "jaw_hole_diameter_mm": 20.5,
        },
        "assembly": {
            "assembly_name": "torsion_machine_assembly",
            "mate_strategy": "basic_alignment",
        },
    }


def sample_slider_crank_cad_parameters() -> dict[str, dict[str, float | str]]:
    return {
        "mechanism": {
            "mechanism_type": "slider_crank",
        },
        "crank_disk": {
            "part_name": "crank_disk",
            "crank_radius_mm": 40.0,
            "crank_thickness_mm": 12.0,
            "bore_diameter_mm": 8.0,
            "pin_diameter_mm": 12.0,
        },
        "connecting_rod": {
            "part_name": "connecting_rod",
            "rod_length_mm": 140.0,
            "rod_width_mm": 24.0,
            "rod_thickness_mm": 12.0,
            "big_end_diameter_mm": 24.0,
            "small_end_diameter_mm": 18.0,
        },
        "slider_block": {
            "part_name": "slider_block",
            "slider_length_mm": 70.0,
            "slider_width_mm": 45.0,
            "slider_thickness_mm": 24.0,
            "pin_hole_diameter_mm": 12.0,
        },
        "assembly": {
            "assembly_name": "slider_crank_assembly",
            "mate_strategy": "basic_alignment",
        },
    }


def sample_gear_train_cad_parameters() -> dict[str, dict[str, float | str]]:
    return {
        "mechanism": {
            "mechanism_type": "gear_train",
        },
        "driver_gear": {
            "part_name": "driver_gear",
            "pitch_diameter_mm": 90.0,
            "thickness_mm": 12.0,
            "bore_diameter_mm": 12.0,
            "tooth_count": 30.0,
        },
        "idler_gear": {
            "part_name": "idler_gear",
            "pitch_diameter_mm": 60.0,
            "thickness_mm": 12.0,
            "bore_diameter_mm": 10.0,
            "tooth_count": 20.0,
        },
        "output_gear": {
            "part_name": "output_gear",
            "pitch_diameter_mm": 120.0,
            "thickness_mm": 14.0,
            "bore_diameter_mm": 14.0,
            "tooth_count": 40.0,
        },
        "assembly": {
            "assembly_name": "gear_train_assembly",
            "mate_strategy": "basic_alignment",
            "driver_to_idler_center_distance_mm": 75.0,
            "idler_to_output_center_distance_mm": 90.0,
        },
    }


def sample_slider_crank_with_gear_train_cad_parameters() -> dict[str, dict[str, float | str]]:
    return {
        "mechanism": {
            "mechanism_type": "slider_crank_with_gear_train",
        },
        "crank_disk": {
            "part_name": "crank_disk",
            "crank_radius_mm": 40.0,
            "crank_thickness_mm": 12.0,
            "bore_diameter_mm": 8.0,
            "pin_diameter_mm": 12.0,
        },
        "connecting_rod": {
            "part_name": "connecting_rod",
            "rod_length_mm": 140.0,
            "rod_width_mm": 24.0,
            "rod_thickness_mm": 12.0,
            "big_end_diameter_mm": 24.0,
            "small_end_diameter_mm": 18.0,
        },
        "slider_block": {
            "part_name": "slider_block",
            "slider_length_mm": 70.0,
            "slider_width_mm": 45.0,
            "slider_thickness_mm": 24.0,
            "pin_hole_diameter_mm": 12.0,
        },
        "driver_gear": {
            "part_name": "driver_gear",
            "pitch_diameter_mm": 90.0,
            "thickness_mm": 12.0,
            "bore_diameter_mm": 12.0,
            "tooth_count": 30.0,
        },
        "idler_gear": {
            "part_name": "idler_gear",
            "pitch_diameter_mm": 60.0,
            "thickness_mm": 12.0,
            "bore_diameter_mm": 10.0,
            "tooth_count": 20.0,
        },
        "output_gear": {
            "part_name": "output_gear",
            "pitch_diameter_mm": 120.0,
            "thickness_mm": 14.0,
            "bore_diameter_mm": 14.0,
            "tooth_count": 40.0,
        },
        "assembly": {
            "assembly_name": "slider_crank_gear_train_assembly",
            "mate_strategy": "basic_alignment",
            "driver_to_idler_center_distance_mm": 75.0,
            "idler_to_output_center_distance_mm": 90.0,
        },
    }


def make_test_warning(
    code: str,
    severity: str,
    message: str,
    related_artifact: str | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "code": code,
        "severity": severity,
        "message": message,
        "source": "test_runner",
    }
    if related_artifact:
        payload["related_artifact"] = related_artifact
    return payload


def build_warning_summary(
    warnings: list[dict[str, object]],
) -> dict[str, object]:
    info_count = sum(1 for item in warnings if item["severity"] == "info")
    warning_count = sum(1 for item in warnings if item["severity"] == "warning")
    blocking_warning_count = sum(
        1 for item in warnings if item["severity"] == "blocking_warning"
    )
    return {
        "info_count": info_count,
        "warning_count": warning_count,
        "blocking_warning_count": blocking_warning_count,
        "has_blocking_warning": blocking_warning_count > 0,
    }


class LocalCadRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_dir = (
            Path(__file__).resolve().parent.parent
            / ".test_runs"
            / f"run-{uuid4().hex[:8]}"
        )
        self.artifact_dir = self.base_dir / "board" / "artifacts" / "task-local-runner"
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self.script_path = (
            Path(__file__).resolve().parent.parent / "tools" / "local_cad_runner.py"
        )
        self.cad_parameters = sample_cad_parameters()
        self.generated_paths = {
            "shaft": self.artifact_dir / "main_torsion_shaft.sldprt",
            "clamp": self.artifact_dir / "clamp_jaw.sldprt",
            "assembly": self.artifact_dir / "torsion_machine_assembly.sldasm",
            "step": self.artifact_dir / "assembly.step",
            "manifest": self.artifact_dir / "cad_manifest.json",
        }

    def tearDown(self) -> None:
        shutil.rmtree(self.base_dir, ignore_errors=True)

    def test_create_reference_axis_uses_integer_signature_fallback(self) -> None:
        class FakeAxisFeature:
            def __init__(self) -> None:
                self.Name = ""

        class FakeFeatureManager:
            def __init__(self) -> None:
                self.axis_feature = FakeAxisFeature()
                self.calls: list[tuple[object, ...]] = []

            def InsertAxis2(self, *args):
                self.calls.append(args)
                if len(args) == 1 and type(args[0]) is int and args[0] == 1:
                    return self.axis_feature
                raise TypeError("Type mismatch.")

        class FakeExtension:
            def SelectByID2(self, *_args):
                return True

        class FakeModel:
            def __init__(self) -> None:
                self.Extension = FakeExtension()
                self.FeatureManager = FakeFeatureManager()

            def ClearSelection2(self, *_args):
                return None

        model = FakeModel()

        warnings = local_cad_runner.create_reference_axis(model, "ShaftMateAxis")

        self.assertEqual([], warnings)
        self.assertEqual("ShaftMateAxis", model.FeatureManager.axis_feature.Name)
        self.assertEqual([(1,)], model.FeatureManager.calls)

    def test_try_add_selected_mate_uses_byref_error_holder_when_available(self) -> None:
        class FakeHolder:
            def __init__(self, value: int) -> None:
                self.value = value

        class FakePythonCom:
            VT_BYREF = 0x4000
            VT_I4 = 3

        class FakeWin32Client:
            @staticmethod
            def VARIANT(_variant_type, initial_value):
                return FakeHolder(initial_value)

        class FakeModel:
            def __init__(self) -> None:
                self.calls: list[tuple[str, tuple[object, ...]]] = []

            def AddMate5(self, *args):
                self.calls.append(("AddMate5", args))
                holder = args[-1]
                if not hasattr(holder, "value"):
                    raise TypeError("Type mismatch.")
                holder.value = 0
                return object()

        model = FakeModel()

        with patch.object(
            local_cad_runner,
            "import_solidworks_modules",
            return_value=(FakePythonCom, FakeWin32Client, ""),
        ):
            succeeded, error_message = local_cad_runner.try_add_selected_mate(
                model, mate_type=1
            )

        self.assertTrue(succeeded)
        self.assertEqual("", error_message)
        self.assertEqual("AddMate5", model.calls[0][0])
        self.assertTrue(hasattr(model.calls[0][1][-1], "value"))

    def test_select_by_id2_uses_dispatch_null_instead_of_python_none(self) -> None:
        class FakePythonCom:
            Nothing = "dispatch-nothing"

        class FakeWin32Client:
            @staticmethod
            def VARIANT(_variant_type, initial_value):
                return initial_value

        class FakeExtension:
            def __init__(self) -> None:
                self.calls: list[tuple[object, ...]] = []

            def SelectByID2(self, *args):
                self.calls.append(args)
                return True

        extension = FakeExtension()

        with patch.object(
            local_cad_runner,
            "import_solidworks_modules",
            return_value=(FakePythonCom, FakeWin32Client, ""),
        ):
            result = local_cad_runner._select_by_id2(
                extension=extension,
                target="Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                entity_type="PLANE",
                append=False,
            )

        self.assertTrue(result)
        self.assertEqual("dispatch-nothing", extension.calls[0][7])

    def test_component_selection_id_prefers_select_string_when_available(self) -> None:
        class FakeComponent:
            Name2 = ""

            def GetSelectByIDString(self):
                return "main_torsion_shaft<1>@torsion_machine_assembly"

        selection_id = local_cad_runner._resolve_component_selection_id(
            component=FakeComponent(),
            fallback_component_name="main_torsion_shaft-1",
            assembly_name="torsion_machine_assembly",
        )

        self.assertEqual(
            "main_torsion_shaft<1>@torsion_machine_assembly",
            selection_id,
        )

    def test_component_selection_candidates_include_dash_and_angle_variants(self) -> None:
        candidates = local_cad_runner._build_component_selection_id_candidates(
            primary_selection_id="main_torsion_shaft-1@torsion_machine_assembly",
            fallback_component_name="main_torsion_shaft-1",
            assembly_name="torsion_machine_assembly",
        )

        self.assertIn("main_torsion_shaft-1", candidates)
        self.assertIn(
            "main_torsion_shaft-1@torsion_machine_assembly",
            candidates,
        )
        self.assertIn("main_torsion_shaft<1>", candidates)
        self.assertIn(
            "main_torsion_shaft<1>@torsion_machine_assembly",
            candidates,
        )

    def test_invalid_cad_runner_command_writes_logs(self) -> None:
        runner = CommandCadRunner(command="definitely_missing_command_xyz")

        result = runner.build_cad_package(
            artifact_dir=self.artifact_dir,
            cad_parameters=self.cad_parameters,
        )

        self.assertFalse(result.success)
        self.assertTrue((self.artifact_dir / "runner_stdout.log").exists())
        self.assertTrue((self.artifact_dir / "runner_stderr.log").exists())
        self.assertIn("stdout_log_path", result.metadata)
        self.assertIn("stderr_log_path", result.metadata)

    def test_command_runner_writes_runner_input_payload_v2(self) -> None:
        runner = CommandCadRunner(command="definitely_missing_command_xyz")

        runner.build_cad_package(
            artifact_dir=self.artifact_dir,
            cad_parameters=sample_slider_crank_with_gear_train_cad_parameters(),
        )

        runner_input_path = self.artifact_dir / "runner_input.json"
        self.assertTrue(runner_input_path.exists())
        payload = json.loads(runner_input_path.read_text(encoding="utf-8"))
        self.assertEqual("cad_runner_input_v2", payload["schema_version"])
        self.assertEqual(
            "slider_crank_with_gear_train",
            payload["mechanism_type"],
        )
        self.assertEqual(
            "combined_cross_anchor_basic_mate_plan",
            payload["mate_plan"]["plan_name"],
        )
        self.assertEqual(
            6,
            payload["mate_plan_summary"]["planned_mate_count"],
        )
        self.assertIn("output", payload["command_arguments"])
        self.assertIn("assembly_output", payload["command_arguments"])

    def test_local_runner_applies_runner_input_payload_v2(self) -> None:
        parser = local_cad_runner.build_run_parser()
        args = parser.parse_args(
            [
                "--output",
                str(self.generated_paths["shaft"]),
            ]
        )
        runner_input_path = self.artifact_dir / "runner_input.json"
        runner_input_path.write_text(
            json.dumps(
                {
                    "schema_version": "cad_runner_input_v2",
                    "mechanism_type": "gear_train",
                    "command_arguments": {
                        "mechanism_type": "gear_train",
                        "output": str(self.artifact_dir / "driver_gear.sldprt"),
                        "idler_output": str(self.artifact_dir / "idler_gear.sldprt"),
                        "driven_output": str(self.artifact_dir / "output_gear.sldprt"),
                        "assembly_output": str(
                            self.artifact_dir / "gear_train_assembly.sldasm"
                        ),
                        "step_output": str(self.artifact_dir / "assembly.step"),
                        "driver_pitch_diameter_mm": 90.0,
                        "driver_thickness_mm": 12.0,
                        "driver_bore_diameter_mm": 12.0,
                        "driver_tooth_count": 30.0,
                        "idler_pitch_diameter_mm": 60.0,
                        "idler_thickness_mm": 12.0,
                        "idler_bore_diameter_mm": 10.0,
                        "idler_tooth_count": 20.0,
                        "driven_pitch_diameter_mm": 120.0,
                        "driven_thickness_mm": 14.0,
                        "driven_bore_diameter_mm": 14.0,
                        "driven_tooth_count": 40.0,
                        "driver_idler_center_distance_mm": 75.0,
                        "idler_driven_center_distance_mm": 90.0,
                        "mate_strategy": "basic_alignment",
                    },
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        payload = local_cad_runner.load_runner_input_payload(runner_input_path)
        args = local_cad_runner.apply_runner_input_payload(args, payload)

        self.assertEqual("gear_train", args.mechanism_type)
        self.assertEqual(90.0, args.driver_pitch_diameter_mm)
        self.assertEqual(
            str(self.artifact_dir / "gear_train_assembly.sldasm"),
            args.assembly_output,
        )

    def test_relative_runner_command_works_from_project_root(self) -> None:
        relative_script = (
            Path(".test_runs")
            / self.base_dir.name
            / "fake_relative_runner.py"
        )
        absolute_script = Path(__file__).resolve().parent.parent / relative_script
        absolute_script.parent.mkdir(parents=True, exist_ok=True)
        absolute_script.write_text(
            textwrap.dedent(
                """
                import json
                import sys
                from pathlib import Path

                args = sys.argv[1:]
                data = {}
                index = 0
                while index < len(args):
                    key = args[index]
                    if key.startswith("--") and index + 1 < len(args):
                        data[key] = args[index + 1]
                        index += 2
                    else:
                        index += 1

                shaft = Path(data["--output"])
                clamp = Path(data["--clamp-output"])
                assembly = Path(data["--assembly-output"])
                step = Path(data["--step-output"])
                for path, payload in (
                    (shaft, b"shaft"),
                    (clamp, b"clamp"),
                    (assembly, b"assembly"),
                    (step, b"step"),
                ):
                    path.write_bytes(payload)
                manifest = shaft.parent / "cad_manifest.json"
                manifest.write_text(
                    json.dumps(
                        {
                            "runner_name": "relative_runner",
                            "backend_type": "test_backend",
                            "created_at": "2026-01-01T00:00:00+00:00",
                            "status": "SUCCESS",
                            "generated_files": [shaft.name, clamp.name, assembly.name],
                            "exported_files": [step.name],
                            "shaft_file": shaft.name,
                            "clamp_file": clamp.name,
                            "assembly_file": assembly.name,
                            "parameters_used": {
                                "shaft": {
                                    "part_name": shaft.stem,
                                    "shaft_length_mm": float(data["--length-mm"]),
                                    "shaft_diameter_mm": float(data["--diameter-mm"]),
                                },
                                "clamp_jaw": {
                                    "part_name": clamp.stem,
                                    "jaw_length_mm": float(data["--jaw-length-mm"]),
                                    "jaw_width_mm": float(data["--jaw-width-mm"]),
                                    "jaw_thickness_mm": float(data["--jaw-thickness-mm"]),
                                    "jaw_hole_diameter_mm": float(data["--jaw-hole-diameter-mm"]),
                                },
                                "assembly": {
                                    "assembly_name": assembly.stem,
                                    "mate_strategy": data["--mate-strategy"],
                                },
                            },
                            "mate_attempted": True,
                            "mate_succeeded": False,
                            "mate_count": 1,
                            "post_mate_verification_run": True,
                            "floating_components_detected": 1,
                            "floating_component_details": [
                                {
                                    "component_name": "clamp_jaw",
                                    "reason": "Only a subset of mates succeeded in the relative test runner.",
                                    "evidence": "Runner left the package in partial alignment.",
                                }
                            ],
                            "underconstrained_component_hints": [
                                "clamp_jaw may remain partially floating because only a subset of mates succeeded."
                            ],
                            "mate_attempt_summary": {"attempted": 2, "succeeded": 1, "failed": 1},
                            "mate_failure_summary": [
                                {
                                    "mate_type": "coincident_plane",
                                    "target_entities": [
                                        "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                                        "Front Plane@clamp_jaw-1@torsion_machine_assembly"
                                    ],
                                    "error_message": "Supplemental plane mate did not resolve.",
                                    "stage": "mate_creation",
                                    "retry_attempted": True,
                                    "retry_result": "failed:alternate_plane_selection",
                                    "repair_strategy_used": "alternate_plane_selection"
                                }
                            ],
                            "repair_attempted": True,
                            "repair_succeeded": False,
                            "post_mate_validation_status": "WARN_REVIEW_ONLY",
                            "release_readiness": "review_only",
                            "assembly_status": "partial_alignment_only",
                            "warnings": [
                                "PDF export is not implemented in milestone 0.8; review package currently includes native CAD and STEP only."
                            ],
                            "failed_mate_details": [
                                {
                                    "mate_type": "coincident_plane",
                                    "target_entities": [
                                        "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                                        "Front Plane@clamp_jaw-1@torsion_machine_assembly"
                                    ],
                                    "error_message": "Supplemental plane mate did not resolve.",
                                    "stage": "mate_creation",
                                    "retry_attempted": True,
                                    "retry_result": "failed:alternate_plane_selection",
                                    "repair_strategy_used": "alternate_plane_selection"
                                }
                            ],
                            "floating_component_hints": [
                                "clamp_jaw may remain partially floating because only a subset of mates succeeded."
                            ],
                            "pdf_export_attempted": False,
                            "pdf_export_succeeded": False,
                            "pdf_files": [],
                            "pdf_export_status": "pdf_export_not_available",
                            "pdf_export_warnings": [
                                {
                                    "code": "PDF_EXPORT_NOT_AVAILABLE",
                                    "severity": "info",
                                    "message": "PDF review export is optional in milestone 1.2 and was not available in the relative test runner.",
                                    "source": "relative_runner"
                                }
                            ],
                            "pdf_limitations": [
                                "PDF review export is optional in the current policy and was not available in the relative test runner."
                            ],
                            "pdf_runtime_notes": [
                                "Relative runner fixture did not attempt PDF export."
                            ],
                            "stdout_log": "runner_stdout.log",
                            "stderr_log": "runner_stderr.log",
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                """
            ).strip()
            + "\n",
            encoding="utf-8",
        )

        runner = CommandCadRunner(command=f"{sys.executable} {relative_script}")

        result = runner.build_cad_package(
            artifact_dir=self.artifact_dir,
            cad_parameters=self.cad_parameters,
        )

        self.assertTrue(result.success)
        self.assertIsNotNone(result.step_path)
        self.assertTrue(self.generated_paths["step"].exists())

    def test_command_runner_resolves_slider_crank_native_outputs(self) -> None:
        runner = CommandCadRunner(command="fake-runner")

        output_paths = runner._resolve_output_paths(
            self.artifact_dir,
            sample_slider_crank_cad_parameters(),
        )

        self.assertEqual("crank_disk.sldprt", output_paths["shaft"].name)
        self.assertEqual("connecting_rod.sldprt", output_paths["clamp"].name)
        self.assertEqual("slider_block.sldprt", output_paths["slider"].name)
        self.assertEqual("slider_crank_assembly.sldasm", output_paths["assembly"].name)
        self.assertEqual("assembly.step", output_paths["step"].name)
        self.assertEqual(4, len(output_paths["native_files"]))

    def test_command_runner_resolves_gear_train_native_outputs(self) -> None:
        runner = CommandCadRunner(command="fake-runner")

        output_paths = runner._resolve_output_paths(
            self.artifact_dir,
            sample_gear_train_cad_parameters(),
        )

        self.assertEqual("driver_gear.sldprt", output_paths["shaft"].name)
        self.assertEqual("idler_gear.sldprt", output_paths["clamp"].name)
        self.assertEqual("output_gear.sldprt", output_paths["output_gear"].name)
        self.assertEqual("gear_train_assembly.sldasm", output_paths["assembly"].name)
        self.assertEqual("assembly.step", output_paths["step"].name)
        self.assertEqual(4, len(output_paths["native_files"]))

    def test_command_runner_resolves_combined_native_outputs(self) -> None:
        runner = CommandCadRunner(command="fake-runner")

        output_paths = runner._resolve_output_paths(
            self.artifact_dir,
            sample_slider_crank_with_gear_train_cad_parameters(),
        )

        self.assertEqual("crank_disk.sldprt", output_paths["shaft"].name)
        self.assertEqual("connecting_rod.sldprt", output_paths["clamp"].name)
        self.assertEqual("slider_block.sldprt", output_paths["slider"].name)
        self.assertEqual("driver_gear.sldprt", output_paths["driver_gear"].name)
        self.assertEqual("idler_gear.sldprt", output_paths["idler_gear"].name)
        self.assertEqual("output_gear.sldprt", output_paths["output_gear"].name)
        self.assertEqual(
            "slider_crank_gear_train_assembly.sldasm",
            output_paths["assembly"].name,
        )
        self.assertEqual("assembly.step", output_paths["step"].name)
        self.assertEqual(7, len(output_paths["native_files"]))

    def test_connecting_rod_part_falls_back_to_stable_geometry_when_detailed_path_fails(
        self,
    ) -> None:
        stable_metadata = {"pdf_export": {"attempted": False, "succeeded": False}}

        with patch.object(
            local_cad_runner,
            "_create_detailed_connecting_rod_part",
            side_effect=RuntimeError("detailed profile failed"),
        ), patch.object(
            local_cad_runner,
            "create_clamp_jaw_part",
            return_value=(["stable fallback warning"], stable_metadata),
        ) as stable_mock:
            warnings, metadata = local_cad_runner.create_connecting_rod_part(
                sw_app=object(),
                template_path=Path("rod.prtdot"),
                output_path=Path("connecting_rod.sldprt"),
                rod_length_mm=140.0,
                rod_width_mm=24.0,
                rod_thickness_mm=12.0,
                big_end_diameter_mm=24.0,
                small_end_diameter_mm=18.0,
                pdf_output_path=Path("rod_review.pdf"),
            )

        self.assertIs(metadata, stable_metadata)
        self.assertTrue(stable_mock.called)
        self.assertEqual("stable_fallback", metadata["geometry_mode"])
        self.assertEqual("detailed profile failed", metadata["fallback_reason"])
        self.assertIn(
            "Detailed connecting rod path failed and runner fell back to the stable clamp-like geometry path: detailed profile failed",
            warnings,
        )
        self.assertIn("stable fallback warning", warnings)

    def test_cad_executor_accepts_slider_crank_manifest_with_additional_native_file(
        self,
    ) -> None:
        slider_parameters = sample_slider_crank_cad_parameters()
        generated_paths = {
            "shaft": self.artifact_dir / "crank_disk.sldprt",
            "clamp": self.artifact_dir / "connecting_rod.sldprt",
            "slider": self.artifact_dir / "slider_block.sldprt",
            "assembly": self.artifact_dir / "slider_crank_assembly.sldasm",
            "step": self.artifact_dir / "assembly.step",
            "manifest": self.artifact_dir / "cad_manifest.json",
            "native_files": [
                self.artifact_dir / "crank_disk.sldprt",
                self.artifact_dir / "connecting_rod.sldprt",
                self.artifact_dir / "slider_block.sldprt",
                self.artifact_dir / "slider_crank_assembly.sldasm",
            ],
        }
        for key in ("shaft", "clamp", "slider", "assembly", "step"):
            generated_paths[key].write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        warnings = [
            make_test_warning(
                "ASSEMBLY_PARTIAL_ALIGNMENT",
                "warning",
                "Slider-crank assembly was created with basic plane alignment only.",
                related_artifact=generated_paths["assembly"].name,
            )
        ]
        generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "SUCCESS",
                    "mechanism_type": "slider_crank",
                    "generated_files": [
                        generated_paths["shaft"].name,
                        generated_paths["clamp"].name,
                        generated_paths["slider"].name,
                        generated_paths["assembly"].name,
                    ],
                    "generated_file_roles": {
                        "primary_part": generated_paths["shaft"].name,
                        "secondary_part": generated_paths["clamp"].name,
                        "additional_part_files": [generated_paths["slider"].name],
                        "assembly": generated_paths["assembly"].name,
                    },
                    "exported_files": [generated_paths["step"].name],
                    "shaft_file": generated_paths["shaft"].name,
                    "clamp_file": generated_paths["clamp"].name,
                    "assembly_file": generated_paths["assembly"].name,
                    "parameters_used": slider_parameters,
                    "mate_attempted": True,
                    "mate_succeeded": True,
                    "mate_count": 2,
                    "post_mate_verification_run": True,
                    "floating_components_detected": 1,
                    "floating_component_details": [
                        {
                            "component_name": "connecting_rod",
                            "reason": "Only conservative plane mates are established in the slider-crank fixture.",
                            "evidence": "Fixture remains review-only after the native slider-crank generation path.",
                        }
                    ],
                    "underconstrained_component_hints": [
                        "connecting_rod may still be partially floating because only plane mates were established."
                    ],
                    "mate_attempt_summary": {"attempted": 2, "succeeded": 2, "failed": 0},
                    "mate_failure_summary": [],
                    "repair_attempted": False,
                    "repair_succeeded": False,
                    "post_mate_validation_status": "warning",
                    "release_readiness": "review_only",
                    "release_blockers": [
                        "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                        "POST_MATE_VALIDATION_WARNING",
                        "FLOATING_COMPONENTS_PRESENT",
                    ],
                    "assembly_status": "partial_alignment_only",
                    "warnings": warnings,
                    "warning_severity_summary": build_warning_summary(warnings),
                    "failed_mate_details": [],
                    "floating_component_hints": [
                        "connecting_rod may still be partially floating because only plane mates were established."
                    ],
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [],
                    "pdf_limitations": [
                        "PDF review export is optional in the current policy and is unavailable in this fixture."
                    ],
                    "pdf_runtime_notes": [
                        "Fixture did not attempt PDF export."
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=generated_paths,
            cad_parameters=slider_parameters,
        )

        self.assertTrue(is_valid)

    def test_cad_executor_accepts_gear_train_manifest_with_additional_native_file(
        self,
    ) -> None:
        gear_parameters = sample_gear_train_cad_parameters()
        generated_paths = {
            "shaft": self.artifact_dir / "driver_gear.sldprt",
            "clamp": self.artifact_dir / "idler_gear.sldprt",
            "output_gear": self.artifact_dir / "output_gear.sldprt",
            "assembly": self.artifact_dir / "gear_train_assembly.sldasm",
            "step": self.artifact_dir / "assembly.step",
            "manifest": self.artifact_dir / "cad_manifest.json",
            "native_files": [
                self.artifact_dir / "driver_gear.sldprt",
                self.artifact_dir / "idler_gear.sldprt",
                self.artifact_dir / "output_gear.sldprt",
                self.artifact_dir / "gear_train_assembly.sldasm",
            ],
        }
        for key in ("shaft", "clamp", "output_gear", "assembly", "step"):
            generated_paths[key].write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        warnings = [
            make_test_warning(
                "ASSEMBLY_PARTIAL_ALIGNMENT",
                "warning",
                "Gear-train assembly was created with basic top/front-plane alignment only.",
                related_artifact=generated_paths["assembly"].name,
            ),
            make_test_warning(
                "GEAR_PLACEHOLDER_NATIVE",
                "info",
                "Gear-train native runtime currently uses cylindrical gear placeholders; involute tooth detail is deferred.",
                related_artifact=generated_paths["assembly"].name,
            ),
        ]
        generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "SUCCESS",
                    "mechanism_type": "gear_train",
                    "generated_files": [
                        generated_paths["shaft"].name,
                        generated_paths["clamp"].name,
                        generated_paths["output_gear"].name,
                        generated_paths["assembly"].name,
                    ],
                    "generated_file_roles": {
                        "primary_part": generated_paths["shaft"].name,
                        "secondary_part": generated_paths["clamp"].name,
                        "additional_part_files": [generated_paths["output_gear"].name],
                        "assembly": generated_paths["assembly"].name,
                    },
                    "exported_files": [generated_paths["step"].name],
                    "shaft_file": generated_paths["shaft"].name,
                    "clamp_file": generated_paths["clamp"].name,
                    "assembly_file": generated_paths["assembly"].name,
                    "parameters_used": gear_parameters,
                    "mate_attempted": True,
                    "mate_succeeded": True,
                    "mate_count": 2,
                    "post_mate_verification_run": True,
                    "floating_components_detected": 1,
                    "floating_component_details": [
                        {
                            "component_name": "output_gear",
                            "reason": "Only conservative plane alignment was established in the gear-train fixture.",
                            "evidence": "Fixture remains review-only after the native gear-train generation path.",
                        }
                    ],
                    "underconstrained_component_hints": [
                        "output_gear may still be partially floating because only plane alignment was established."
                    ],
                    "mate_attempt_summary": {"attempted": 2, "succeeded": 2, "failed": 0},
                    "mate_failure_summary": [],
                    "repair_attempted": False,
                    "repair_succeeded": False,
                    "post_mate_validation_status": "warning",
                    "release_readiness": "review_only",
                    "release_blockers": [
                        "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                        "POST_MATE_VALIDATION_WARNING",
                        "FLOATING_COMPONENTS_PRESENT",
                    ],
                    "assembly_status": "partial_alignment_only",
                    "warnings": warnings,
                    "warning_severity_summary": build_warning_summary(warnings),
                    "failed_mate_details": [],
                    "floating_component_hints": [
                        "output_gear may still be partially floating because only plane alignment was established."
                    ],
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [],
                    "pdf_limitations": [
                        "PDF review export is optional in the current policy and is unavailable in this fixture."
                    ],
                    "pdf_runtime_notes": [
                        "Fixture did not attempt PDF export."
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=generated_paths,
            cad_parameters=gear_parameters,
        )

        self.assertTrue(is_valid)

    def test_cad_executor_accepts_combined_manifest_with_multiple_additional_native_files(
        self,
    ) -> None:
        combined_parameters = sample_slider_crank_with_gear_train_cad_parameters()
        generated_paths = {
            "shaft": self.artifact_dir / "crank_disk.sldprt",
            "clamp": self.artifact_dir / "connecting_rod.sldprt",
            "slider": self.artifact_dir / "slider_block.sldprt",
            "driver_gear": self.artifact_dir / "driver_gear.sldprt",
            "idler_gear": self.artifact_dir / "idler_gear.sldprt",
            "output_gear": self.artifact_dir / "output_gear.sldprt",
            "assembly": self.artifact_dir / "slider_crank_gear_train_assembly.sldasm",
            "step": self.artifact_dir / "assembly.step",
            "manifest": self.artifact_dir / "cad_manifest.json",
            "native_files": [
                self.artifact_dir / "crank_disk.sldprt",
                self.artifact_dir / "connecting_rod.sldprt",
                self.artifact_dir / "slider_block.sldprt",
                self.artifact_dir / "driver_gear.sldprt",
                self.artifact_dir / "idler_gear.sldprt",
                self.artifact_dir / "output_gear.sldprt",
                self.artifact_dir / "slider_crank_gear_train_assembly.sldasm",
            ],
        }
        for key in (
            "shaft",
            "clamp",
            "slider",
            "driver_gear",
            "idler_gear",
            "output_gear",
            "assembly",
            "step",
        ):
            generated_paths[key].write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        warnings = [
            make_test_warning(
                "ASSEMBLY_PARTIAL_ALIGNMENT",
                "warning",
                "Combined assembly was created with conservative plane-based alignment and cross-subgroup anchors, but kinematic joints remain incomplete.",
                related_artifact=generated_paths["assembly"].name,
            ),
            make_test_warning(
                "COMBINED_MECHANISM_LAYOUT_ONLY",
                "warning",
                "Combined native runtime lays out the slider-crank loop and gear train in one review assembly, but torque-transfer coupling is not implemented yet.",
                related_artifact=generated_paths["assembly"].name,
            ),
        ]
        generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "SUCCESS",
                    "mechanism_type": "slider_crank_with_gear_train",
                    "generated_files": [
                        generated_paths["shaft"].name,
                        generated_paths["clamp"].name,
                        generated_paths["slider"].name,
                        generated_paths["driver_gear"].name,
                        generated_paths["idler_gear"].name,
                        generated_paths["output_gear"].name,
                        generated_paths["assembly"].name,
                    ],
                    "generated_file_roles": {
                        "primary_part": generated_paths["shaft"].name,
                        "secondary_part": generated_paths["clamp"].name,
                        "additional_part_files": [
                            generated_paths["slider"].name,
                            generated_paths["driver_gear"].name,
                            generated_paths["idler_gear"].name,
                            generated_paths["output_gear"].name,
                        ],
                        "assembly": generated_paths["assembly"].name,
                    },
                    "exported_files": [generated_paths["step"].name],
                    "shaft_file": generated_paths["shaft"].name,
                    "clamp_file": generated_paths["clamp"].name,
                    "assembly_file": generated_paths["assembly"].name,
                    "parameters_used": combined_parameters,
                    "mate_attempted": True,
                    "mate_succeeded": True,
                    "mate_count": 6,
                    "post_mate_verification_run": True,
                    "floating_components_detected": 0,
                    "floating_component_details": [],
                    "underconstrained_component_hints": [
                        "slider_crank_gear_train_assembly achieved full basic spatial anchoring for review, but motion-defining joints or meshing mates are still not implemented yet."
                    ],
                    "mate_attempt_summary": {"attempted": 6, "succeeded": 6, "failed": 0},
                    "mate_failure_summary": [],
                    "repair_attempted": True,
                    "repair_succeeded": True,
                    "post_mate_validation_status": "warning",
                    "release_readiness": "review_only",
                    "release_blockers": [
                        "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                        "POST_MATE_VALIDATION_WARNING",
                    ],
                    "assembly_status": "partial_alignment_only",
                    "warnings": warnings,
                    "warning_severity_summary": build_warning_summary(warnings),
                    "failed_mate_details": [],
                    "floating_component_hints": [],
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [],
                    "pdf_limitations": [
                        "PDF review export is optional in the current policy and is unavailable in this fixture."
                    ],
                    "pdf_runtime_notes": [
                        "Fixture did not attempt PDF export."
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=generated_paths,
            cad_parameters=combined_parameters,
        )

        self.assertTrue(is_valid)

    def test_derive_post_mate_diagnostics_supports_fully_anchored_partial_alignment(
        self,
    ) -> None:
        diagnostics = local_cad_runner.derive_post_mate_diagnostics(
            assembly_status="partial_alignment_only",
            mate_attempted=True,
            mate_succeeded=True,
            mate_count=6,
            failed_mate_details=[],
            repair_attempted=True,
            repair_succeeded=True,
            floating_component_name="output_gear",
            assembly_label="slider_crank_gear_train_assembly",
            reference_component_name="crank_disk",
            expected_mate_attempts=6,
            fully_anchored_basic_alignment=True,
        )

        self.assertEqual(diagnostics["floating_components_detected"], 0)
        self.assertEqual(diagnostics["post_mate_validation_status"], "warning")
        self.assertEqual(diagnostics["mate_attempt_summary"]["attempted"], 6)
        self.assertEqual(diagnostics["mate_attempt_summary"]["succeeded"], 6)
        self.assertEqual(diagnostics["mate_attempt_summary"]["failed"], 0)
        self.assertEqual(diagnostics["floating_component_details"], [])
        self.assertEqual(diagnostics["floating_component_hints"], [])
        self.assertTrue(diagnostics["repair_attempted"])
        self.assertTrue(diagnostics["repair_succeeded"])
        self.assertIn(
            "slider_crank_gear_train_assembly achieved full basic spatial anchoring for review",
            diagnostics["underconstrained_component_hints"][0],
        )

    def test_cad_executor_accepts_combined_full_basic_mate_release_ready_manifest(
        self,
    ) -> None:
        combined_parameters = sample_slider_crank_with_gear_train_cad_parameters()
        generated_paths = {
            "shaft": self.artifact_dir / "crank_disk.sldprt",
            "clamp": self.artifact_dir / "connecting_rod.sldprt",
            "slider": self.artifact_dir / "slider_block.sldprt",
            "driver_gear": self.artifact_dir / "driver_gear.sldprt",
            "idler_gear": self.artifact_dir / "idler_gear.sldprt",
            "output_gear": self.artifact_dir / "output_gear.sldprt",
            "assembly": self.artifact_dir / "slider_crank_gear_train_assembly.sldasm",
            "step": self.artifact_dir / "assembly.step",
            "manifest": self.artifact_dir / "cad_manifest.json",
            "native_files": [
                self.artifact_dir / "crank_disk.sldprt",
                self.artifact_dir / "connecting_rod.sldprt",
                self.artifact_dir / "slider_block.sldprt",
                self.artifact_dir / "driver_gear.sldprt",
                self.artifact_dir / "idler_gear.sldprt",
                self.artifact_dir / "output_gear.sldprt",
                self.artifact_dir / "slider_crank_gear_train_assembly.sldasm",
            ],
        }
        for key in (
            "shaft",
            "clamp",
            "slider",
            "driver_gear",
            "idler_gear",
            "output_gear",
            "assembly",
            "step",
        ):
            generated_paths[key].write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        warnings = [
            make_test_warning(
                "COMBINED_MECHANISM_LAYOUT_ONLY",
                "warning",
                "Combined native runtime currently lays out the slider-crank loop and gear train in one release candidate assembly, but torque-transfer coupling remains simplified.",
                related_artifact=generated_paths["assembly"].name,
            ),
            make_test_warning(
                "GEAR_PLACEHOLDER_NATIVE",
                "info",
                "Combined native runtime currently uses cylindrical gear placeholders; involute tooth detail is deferred.",
                related_artifact=generated_paths["assembly"].name,
            ),
        ]
        generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "SUCCESS",
                    "mechanism_type": "slider_crank_with_gear_train",
                    "generated_files": [
                        generated_paths["shaft"].name,
                        generated_paths["clamp"].name,
                        generated_paths["slider"].name,
                        generated_paths["driver_gear"].name,
                        generated_paths["idler_gear"].name,
                        generated_paths["output_gear"].name,
                        generated_paths["assembly"].name,
                    ],
                    "exported_files": [generated_paths["step"].name],
                    "shaft_file": generated_paths["shaft"].name,
                    "clamp_file": generated_paths["clamp"].name,
                    "assembly_file": generated_paths["assembly"].name,
                    "parameters_used": combined_parameters,
                    "mate_attempted": True,
                    "mate_succeeded": True,
                    "mate_count": 6,
                    "post_mate_verification_run": True,
                    "floating_components_detected": 0,
                    "floating_component_details": [],
                    "underconstrained_component_hints": [],
                    "mate_attempt_summary": {"attempted": 6, "succeeded": 6, "failed": 0},
                    "mate_failure_summary": [],
                    "repair_attempted": True,
                    "repair_succeeded": True,
                    "post_mate_validation_status": "passed",
                    "release_readiness": "release_ready",
                    "release_blockers": [],
                    "assembly_status": "full_basic_mate",
                    "warnings": warnings,
                    "warning_severity_summary": build_warning_summary(warnings),
                    "failed_mate_details": [],
                    "floating_component_hints": [],
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [],
                    "pdf_limitations": [
                        "PDF review export is optional in the current policy and is unavailable in this fixture."
                    ],
                    "pdf_runtime_notes": [
                        "Fixture did not attempt PDF export."
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=generated_paths,
            cad_parameters=combined_parameters,
        )

        self.assertTrue(is_valid)

    def test_missing_template_path_fails_early(self) -> None:
        env = os.environ.copy()
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)
        env.pop("SOLIDWORKS_ASSEMBLY_TEMPLATE", None)

        completed = subprocess.run(
            [
                sys.executable,
                str(self.script_path),
                "--output",
                str(self.generated_paths["shaft"]),
                "--length-mm",
                "120",
                "--diameter-mm",
                "20",
            ],
            cwd=self.base_dir,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("SOLIDWORKS_PART_TEMPLATE is missing", completed.stderr)
        manifest = json.loads(
            self.generated_paths["manifest"].read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["status"], "FAILED")

    def test_health_check_outputs_named_results(self) -> None:
        env = os.environ.copy()
        env.pop("SOLIDWORKS_PART_TEMPLATE", None)
        env.pop("SOLIDWORKS_ASSEMBLY_TEMPLATE", None)

        completed = subprocess.run(
            [sys.executable, str(self.script_path), "health-check"],
            cwd=self.base_dir,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("pywin32 import", completed.stdout)
        self.assertIn("template path configured", completed.stdout)
        self.assertIn("assembly template configured", completed.stdout)
        self.assertIn("SolidWorks COM attach/create", completed.stdout)
        self.assertIn("[FAIL]", completed.stdout)

    def test_cad_executor_rejects_failed_runner_manifest(self) -> None:
        for path in self.generated_paths.values():
            if path.suffix in {".sldprt", ".sldasm", ".step"}:
                path.write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        warnings = [
            make_test_warning(
                "ASSEMBLY_PARTIAL_ALIGNMENT",
                "warning",
                "Assembly was created with basic alignment only in the local CAD runner test.",
                related_artifact=self.generated_paths["assembly"].name,
            ),
            make_test_warning(
                "PDF_EXPORT_NOT_IMPLEMENTED",
                "info",
                "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                related_artifact=self.generated_paths["assembly"].name,
            ),
        ]
        self.generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "FAILED",
                    "generated_files": [
                        self.generated_paths["shaft"].name,
                        self.generated_paths["clamp"].name,
                        self.generated_paths["assembly"].name,
                    ],
                    "exported_files": [self.generated_paths["step"].name],
                    "shaft_file": self.generated_paths["shaft"].name,
                    "clamp_file": self.generated_paths["clamp"].name,
                    "assembly_file": self.generated_paths["assembly"].name,
                    "parameters_used": self.cad_parameters,
                    "mate_attempted": True,
                    "mate_succeeded": False,
                    "mate_count": 1,
                    "post_mate_verification_run": True,
                    "floating_components_detected": 1,
                    "floating_component_details": [
                        {
                            "component_name": "clamp_jaw",
                            "reason": "Only a subset of planned mates succeeded.",
                            "evidence": "The local test runner kept the package in partial alignment.",
                        }
                    ],
                    "underconstrained_component_hints": [
                        "clamp_jaw may remain partially floating because only a subset of mates succeeded."
                    ],
                    "mate_attempt_summary": {"attempted": 2, "succeeded": 1, "failed": 1},
                    "mate_failure_summary": [
                        {
                            "mate_type": "coincident_plane",
                            "target_entities": [
                                "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                                "Front Plane@clamp_jaw-1@torsion_machine_assembly",
                            ],
                            "error_message": "Supplemental plane mate did not resolve.",
                            "stage": "mate_creation",
                            "retry_attempted": True,
                            "retry_result": "failed:alternate_plane_selection",
                            "repair_strategy_used": "alternate_plane_selection",
                        }
                    ],
                    "repair_attempted": True,
                    "repair_succeeded": False,
                    "post_mate_validation_status": "warning",
                    "release_readiness": "review_only",
                    "release_blockers": [
                        "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                        "POST_MATE_VALIDATION_WARNING",
                        "FLOATING_COMPONENTS_PRESENT",
                        "MATE_REPAIR_FAILED",
                    ],
                    "assembly_status": "partial_alignment_only",
                    "warnings": warnings,
                    "warning_severity_summary": build_warning_summary(warnings),
                    "failed_mate_details": [
                        {
                            "mate_type": "coincident_plane",
                            "target_entities": [
                                "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                                "Front Plane@clamp_jaw-1@torsion_machine_assembly",
                            ],
                            "error_message": "Supplemental plane mate did not resolve.",
                            "stage": "mate_creation",
                            "retry_attempted": True,
                            "retry_result": "failed:alternate_plane_selection",
                            "repair_strategy_used": "alternate_plane_selection",
                        }
                    ],
                    "floating_component_hints": [
                        "clamp_jaw may remain partially floating because only a subset of mates succeeded."
                    ],
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [
                        {
                            "code": "PDF_EXPORT_NOT_AVAILABLE",
                            "severity": "info",
                            "message": "PDF review export is optional in milestone 1.2 and was not available in the local CAD runner test.",
                            "source": "test_runner",
                            "related_artifact": self.generated_paths["assembly"].name,
                        }
                    ],
                    "pdf_limitations": [
                        "PDF review export is optional in the current policy and was not available in the local CAD runner test."
                    ],
                    "pdf_runtime_notes": [
                        "Local test fixture did not attempt real PDF export."
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                self.generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=self.generated_paths,
            cad_parameters=self.cad_parameters,
        )

        self.assertFalse(is_valid)

    def test_cad_executor_accepts_manifest_with_uppercase_extensions(self) -> None:
        for path in self.generated_paths.values():
            if path.suffix in {".sldprt", ".sldasm", ".step"}:
                path.write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        warnings = [
            make_test_warning(
                "ASSEMBLY_PARTIAL_ALIGNMENT",
                "warning",
                "Assembly was created with basic alignment only in the local CAD runner test.",
                related_artifact=self.generated_paths["assembly"].name,
            ),
            make_test_warning(
                "PDF_EXPORT_NOT_IMPLEMENTED",
                "info",
                "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                related_artifact=self.generated_paths["assembly"].name,
            ),
        ]
        self.generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "SUCCESS",
                    "generated_files": [
                        "main_torsion_shaft.SLDPRT",
                        "clamp_jaw.SLDPRT",
                        "torsion_machine_assembly.SLDASM",
                    ],
                    "exported_files": ["ASSEMBLY.STEP"],
                    "shaft_file": "main_torsion_shaft.SLDPRT",
                    "clamp_file": "clamp_jaw.SLDPRT",
                    "assembly_file": "torsion_machine_assembly.SLDASM",
                    "parameters_used": self.cad_parameters,
                    "mate_attempted": True,
                    "mate_succeeded": False,
                    "mate_count": 1,
                    "post_mate_verification_run": True,
                    "floating_components_detected": 1,
                    "floating_component_details": [
                        {
                            "component_name": "clamp_jaw",
                            "reason": "Only a subset of planned mates succeeded.",
                            "evidence": "Uppercase-extension fixture kept the package in partial alignment.",
                        }
                    ],
                    "underconstrained_component_hints": [
                        "clamp_jaw may remain partially floating because only a subset of mates succeeded."
                    ],
                    "mate_attempt_summary": {"attempted": 2, "succeeded": 1, "failed": 1},
                    "mate_failure_summary": [
                        {
                            "mate_type": "coincident_plane",
                            "target_entities": [
                                "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                                "Front Plane@clamp_jaw-1@torsion_machine_assembly",
                            ],
                            "error_message": "Supplemental plane mate did not resolve.",
                            "stage": "mate_creation",
                            "retry_attempted": True,
                            "retry_result": "failed:alternate_plane_selection",
                            "repair_strategy_used": "alternate_plane_selection",
                        }
                    ],
                    "repair_attempted": True,
                    "repair_succeeded": False,
                    "post_mate_validation_status": "warning",
                    "release_readiness": "review_only",
                    "release_blockers": [
                        "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                        "POST_MATE_VALIDATION_WARNING",
                        "FLOATING_COMPONENTS_PRESENT",
                        "MATE_REPAIR_FAILED",
                    ],
                    "assembly_status": "partial_alignment_only",
                    "warnings": warnings,
                    "warning_severity_summary": build_warning_summary(warnings),
                    "failed_mate_details": [
                        {
                            "mate_type": "coincident_plane",
                            "target_entities": [
                                "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                                "Front Plane@clamp_jaw-1@torsion_machine_assembly",
                            ],
                            "error_message": "Supplemental plane mate did not resolve.",
                            "stage": "mate_creation",
                            "retry_attempted": True,
                            "retry_result": "failed:alternate_plane_selection",
                            "repair_strategy_used": "alternate_plane_selection",
                        }
                    ],
                    "floating_component_hints": [
                        "clamp_jaw may remain partially floating because only a subset of mates succeeded."
                    ],
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [
                        {
                            "code": "PDF_EXPORT_NOT_AVAILABLE",
                            "severity": "info",
                            "message": "PDF review export is optional in milestone 1.2 and was not available in the uppercase-extension fixture.",
                            "source": "test_runner",
                            "related_artifact": self.generated_paths["assembly"].name,
                        }
                    ],
                    "pdf_limitations": [
                        "PDF review export is optional in the current policy and was not available in the uppercase-extension fixture."
                    ],
                    "pdf_runtime_notes": [
                        "Uppercase-extension manifest fixture did not attempt real PDF export."
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                self.generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=self.generated_paths,
            cad_parameters=self.cad_parameters,
        )

        self.assertTrue(is_valid)

    def test_cad_executor_accepts_summary_level_mate_failure_entries_without_targets(
        self,
    ) -> None:
        for path in self.generated_paths.values():
            if path.suffix in {".sldprt", ".sldasm", ".step"}:
                path.write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        warnings = [
            make_test_warning(
                "ASSEMBLY_MATE_FAILED",
                "blocking_warning",
                "Assembly was created but basic mate creation failed.",
                related_artifact=self.generated_paths["assembly"].name,
            )
        ]
        self.generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "SUCCESS",
                    "generated_files": [
                        self.generated_paths["shaft"].name,
                        self.generated_paths["clamp"].name,
                        self.generated_paths["assembly"].name,
                    ],
                    "exported_files": [self.generated_paths["step"].name],
                    "shaft_file": self.generated_paths["shaft"].name,
                    "clamp_file": self.generated_paths["clamp"].name,
                    "assembly_file": self.generated_paths["assembly"].name,
                    "parameters_used": self.cad_parameters,
                    "mate_attempted": True,
                    "mate_succeeded": False,
                    "mate_count": 0,
                    "post_mate_verification_run": True,
                    "floating_components_detected": 1,
                    "floating_component_details": [
                        {
                            "component_name": "clamp_jaw",
                            "reason": "No reliable mate set was established.",
                            "evidence": "Fixture simulates real runner output with summary-only mate failures.",
                        }
                    ],
                    "underconstrained_component_hints": [
                        "clamp_jaw may still be floating because no reliable mate set was established."
                    ],
                    "mate_attempt_summary": {"attempted": 2, "succeeded": 0, "failed": 2},
                    "mate_failure_summary": [
                        {
                            "mate_type": "concentric",
                            "stage": "exception",
                            "error_message": "Type mismatch.",
                            "retry_attempted": False,
                            "retry_result": None,
                            "repair_strategy_used": None,
                        },
                        {
                            "mate_type": "coincident_plane",
                            "stage": "exception",
                            "error_message": "Type mismatch.",
                            "retry_attempted": False,
                            "retry_result": None,
                            "repair_strategy_used": None,
                        },
                    ],
                    "repair_attempted": False,
                    "repair_succeeded": False,
                    "post_mate_validation_status": "failed",
                    "release_readiness": "not_release_ready",
                    "release_blockers": [
                        "BLOCKING_WARNING_PRESENT",
                        "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                        "POST_MATE_VALIDATION_FAILED",
                        "FLOATING_COMPONENTS_PRESENT",
                    ],
                    "assembly_status": "mate_attempt_failed",
                    "warnings": warnings,
                    "warning_severity_summary": build_warning_summary(warnings),
                    "failed_mate_details": [
                        {
                            "mate_type": "concentric",
                            "target_entities": [
                                "ShaftMateAxis@main_torsion_shaft-1@torsion_machine_assembly",
                                "ClampMateAxis@clamp_jaw-1@torsion_machine_assembly",
                            ],
                            "error_message": "Type mismatch.",
                            "stage": "exception",
                            "retry_attempted": False,
                            "retry_result": None,
                            "repair_strategy_used": None,
                        },
                        {
                            "mate_type": "coincident_plane",
                            "target_entities": [
                                "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                                "Front Plane@clamp_jaw-1@torsion_machine_assembly",
                            ],
                            "error_message": "Type mismatch.",
                            "stage": "exception",
                            "retry_attempted": False,
                            "retry_result": None,
                            "repair_strategy_used": None,
                        },
                    ],
                    "floating_component_hints": [
                        "clamp_jaw may still be floating because no reliable mate set was established."
                    ],
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [],
                    "pdf_limitations": [
                        "PDF review export is optional in this fixture."
                    ],
                    "pdf_runtime_notes": [
                        "Fixture did not attempt PDF export."
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                self.generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=self.generated_paths,
            cad_parameters=self.cad_parameters,
        )

        self.assertTrue(is_valid)

    def test_cad_executor_rejects_manifest_missing_mate_fields(self) -> None:
        for path in self.generated_paths.values():
            if path.suffix in {".sldprt", ".sldasm", ".step"}:
                path.write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        self.generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "SUCCESS",
                    "generated_files": [
                        self.generated_paths["shaft"].name,
                        self.generated_paths["clamp"].name,
                        self.generated_paths["assembly"].name,
                    ],
                    "exported_files": [self.generated_paths["step"].name],
                    "shaft_file": self.generated_paths["shaft"].name,
                    "clamp_file": self.generated_paths["clamp"].name,
                    "assembly_file": self.generated_paths["assembly"].name,
                    "parameters_used": self.cad_parameters,
                    "assembly_status": "partial_alignment_only",
                    "post_mate_verification_run": True,
                    "warning_severity_summary": {},
                    "failed_mate_details": [],
                    "floating_component_hints": [],
                    "floating_component_details": [],
                    "underconstrained_component_hints": [],
                    "mate_attempt_summary": {"attempted": 2, "succeeded": 0, "failed": 0},
                    "mate_failure_summary": [],
                    "repair_attempted": False,
                    "repair_succeeded": False,
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [],
                    "pdf_limitations": [
                        "PDF review export is optional in the current policy and is unavailable in this malformed fixture."
                    ],
                    "pdf_runtime_notes": [
                        "Malformed fixture did not attempt PDF export."
                    ],
                    "release_blockers": [],
                    "floating_components_detected": 1,
                    "post_mate_validation_status": "warning",
                    "release_readiness": "review_only",
                    "warnings": [
                        {
                            "code": "PDF_EXPORT_NOT_IMPLEMENTED",
                            "severity": "info",
                            "message": "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                            "source": "test_runner",
                            "related_artifact": self.generated_paths["assembly"].name,
                        }
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                self.generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=self.generated_paths,
            cad_parameters=self.cad_parameters,
        )

        self.assertFalse(is_valid)

    def test_cad_executor_rejects_full_basic_mate_without_release_ready(self) -> None:
        for path in self.generated_paths.values():
            if path.suffix in {".sldprt", ".sldasm", ".step"}:
                path.write_bytes(b"fake file")
        (self.artifact_dir / "runner_stdout.log").write_text("", encoding="utf-8")
        (self.artifact_dir / "runner_stderr.log").write_text("", encoding="utf-8")
        self.generated_paths["manifest"].write_text(
            json.dumps(
                {
                    "runner_name": "local_cad_runner",
                    "backend_type": "solidworks_pywin32",
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "status": "SUCCESS",
                    "generated_files": [
                        self.generated_paths["shaft"].name,
                        self.generated_paths["clamp"].name,
                        self.generated_paths["assembly"].name,
                    ],
                    "exported_files": [self.generated_paths["step"].name],
                    "shaft_file": self.generated_paths["shaft"].name,
                    "clamp_file": self.generated_paths["clamp"].name,
                    "assembly_file": self.generated_paths["assembly"].name,
                    "parameters_used": self.cad_parameters,
                    "mate_attempted": True,
                    "mate_succeeded": True,
                    "mate_count": 2,
                    "post_mate_verification_run": True,
                    "floating_components_detected": 0,
                    "floating_component_details": [],
                    "underconstrained_component_hints": [],
                    "mate_attempt_summary": {"attempted": 2, "succeeded": 2, "failed": 0},
                    "mate_failure_summary": [],
                    "repair_attempted": False,
                    "repair_succeeded": False,
                    "post_mate_validation_status": "passed",
                    "release_readiness": "review_only",
                    "release_blockers": [],
                    "assembly_status": "full_basic_mate",
                    "warnings": [
                        {
                            "code": "PDF_EXPORT_NOT_IMPLEMENTED",
                            "severity": "info",
                            "message": "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                            "source": "test_runner",
                            "related_artifact": self.generated_paths["assembly"].name,
                        }
                    ],
                    "warning_severity_summary": {
                        "info_count": 1,
                        "warning_count": 0,
                        "blocking_warning_count": 0,
                        "has_blocking_warning": False,
                    },
                    "failed_mate_details": [],
                    "floating_component_hints": [],
                    "pdf_export_attempted": False,
                    "pdf_export_succeeded": False,
                    "pdf_files": [],
                    "pdf_export_status": "pdf_export_not_available",
                    "pdf_export_warnings": [],
                    "pdf_limitations": [
                        "PDF review export is optional in the current policy and is unavailable in this fixture."
                    ],
                    "pdf_runtime_notes": [
                        "Fixture did not attempt PDF export."
                    ],
                    "stdout_log": "runner_stdout.log",
                    "stderr_log": "runner_stderr.log",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        worker = CadExecutorWorker()
        is_valid = worker.validate_manifest(
            manifest=json.loads(
                self.generated_paths["manifest"].read_text(encoding="utf-8")
            ),
            generated_paths=self.generated_paths,
            cad_parameters=self.cad_parameters,
        )

        self.assertFalse(is_valid)
