from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from app.manager import BoardManager
from app.workers.cad_executor_worker import CadExecutorWorker, CadRunnerResult
from app.workers.qa_docs_worker import QaDocsWorker


def build_cad_parameters() -> dict[str, dict[str, float | str]]:
    return {
        "shaft": {
            "part_name": "main_torsion_shaft",
            "shaft_length_mm": 180.0,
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


def build_slider_crank_cad_parameters() -> dict[str, dict[str, float | str]]:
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


def build_gear_train_cad_parameters() -> dict[str, dict[str, float | str]]:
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


def build_slider_crank_with_gear_train_cad_parameters() -> dict[str, dict[str, float | str]]:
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
        "source": "fake_cad_runner",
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


class BaseFakeCadRunner:
    def _write_logs(self, artifact_dir: Path) -> tuple[str, str]:
        stdout_name = "runner_stdout.log"
        stderr_name = "runner_stderr.log"
        (artifact_dir / stdout_name).write_text("fake runner stdout\n", encoding="utf-8")
        (artifact_dir / stderr_name).write_text("fake runner stderr\n", encoding="utf-8")
        return stdout_name, stderr_name

    def _output_paths(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> dict[str, Path]:
        mechanism_type = cad_parameters.get("mechanism", {}).get("mechanism_type")
        if mechanism_type == "slider_crank_with_gear_train":
            return {
                "shaft": artifact_dir
                / f"{cad_parameters['crank_disk']['part_name']}.sldprt",
                "clamp": artifact_dir
                / f"{cad_parameters['connecting_rod']['part_name']}.sldprt",
                "slider": artifact_dir
                / f"{cad_parameters['slider_block']['part_name']}.sldprt",
                "driver_gear": artifact_dir
                / f"{cad_parameters['driver_gear']['part_name']}.sldprt",
                "idler_gear": artifact_dir
                / f"{cad_parameters['idler_gear']['part_name']}.sldprt",
                "output_gear": artifact_dir
                / f"{cad_parameters['output_gear']['part_name']}.sldprt",
                "assembly": artifact_dir
                / f"{cad_parameters['assembly']['assembly_name']}.sldasm",
                "step": artifact_dir / "assembly.step",
                "manifest": artifact_dir / "cad_manifest.json",
            }
        if mechanism_type == "gear_train":
            return {
                "shaft": artifact_dir
                / f"{cad_parameters['driver_gear']['part_name']}.sldprt",
                "clamp": artifact_dir
                / f"{cad_parameters['idler_gear']['part_name']}.sldprt",
                "output_gear": artifact_dir
                / f"{cad_parameters['output_gear']['part_name']}.sldprt",
                "assembly": artifact_dir
                / f"{cad_parameters['assembly']['assembly_name']}.sldasm",
                "step": artifact_dir / "assembly.step",
                "manifest": artifact_dir / "cad_manifest.json",
            }
        if mechanism_type == "slider_crank":
            return {
                "shaft": artifact_dir
                / f"{cad_parameters['crank_disk']['part_name']}.sldprt",
                "clamp": artifact_dir
                / f"{cad_parameters['connecting_rod']['part_name']}.sldprt",
                "slider": artifact_dir
                / f"{cad_parameters['slider_block']['part_name']}.sldprt",
                "assembly": artifact_dir
                / f"{cad_parameters['assembly']['assembly_name']}.sldasm",
                "step": artifact_dir / "assembly.step",
                "manifest": artifact_dir / "cad_manifest.json",
            }
        return {
            "shaft": artifact_dir
            / f"{cad_parameters['shaft']['part_name']}.sldprt",
            "clamp": artifact_dir
            / f"{cad_parameters['clamp_jaw']['part_name']}.sldprt",
            "assembly": artifact_dir
            / f"{cad_parameters['assembly']['assembly_name']}.sldasm",
            "step": artifact_dir / "assembly.step",
            "manifest": artifact_dir / "cad_manifest.json",
        }

    def _write_native_outputs(self, output_paths: dict[str, Path]) -> None:
        output_paths["shaft"].write_bytes(b"fake primary part")
        output_paths["clamp"].write_bytes(b"fake secondary part")
        if "driver_gear" in output_paths:
            output_paths["driver_gear"].write_bytes(b"fake driver gear")
        if "idler_gear" in output_paths:
            output_paths["idler_gear"].write_bytes(b"fake idler gear")
        if "output_gear" in output_paths:
            output_paths["output_gear"].write_bytes(b"fake output gear")
        if "slider" in output_paths:
            output_paths["slider"].write_bytes(b"fake slider")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")

    def _write_success_manifest(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
        output_paths: dict[str, Path],
        *,
        assembly_status: str = "partial_alignment_only",
        floating_components_detected: int = 1,
        post_mate_validation_status: str = "warning",
        release_readiness: str = "review_only",
        mate_succeeded: bool = False,
        mate_count: int = 1,
        warnings: list[dict[str, object]] | None = None,
        release_blockers: list[str] | None = None,
        failed_mate_details: list[dict[str, object]] | None = None,
        floating_component_hints: list[str] | None = None,
        floating_component_details: list[dict[str, object]] | None = None,
        underconstrained_component_hints: list[object] | None = None,
        mate_attempt_summary: dict[str, int] | None = None,
        mate_failure_summary: list[dict[str, object]] | None = None,
        repair_attempted: bool = False,
        repair_succeeded: bool = False,
        pdf_export_attempted: bool = False,
        pdf_export_succeeded: bool = False,
        pdf_files: list[str] | None = None,
        pdf_export_status: str = "pdf_export_not_available",
        pdf_export_warnings: list[dict[str, object]] | None = None,
        pdf_limitations: list[str] | None = None,
        pdf_runtime_notes: list[str] | None = None,
        include_assembly_file: bool = True,
        include_assembly_status: bool = True,
    ) -> None:
        stdout_name, stderr_name = self._write_logs(artifact_dir)
        mechanism_type = str(
            cad_parameters.get("mechanism", {}).get("mechanism_type", "torsion_rig")
        ).strip() or "torsion_rig"
        generated_files = [
            output_paths["shaft"].name,
            output_paths["clamp"].name,
            output_paths["assembly"].name,
        ]
        if mechanism_type == "slider_crank_with_gear_train":
            generated_files = [
                output_paths["shaft"].name,
                output_paths["clamp"].name,
                output_paths["slider"].name,
                output_paths["driver_gear"].name,
                output_paths["idler_gear"].name,
                output_paths["output_gear"].name,
                output_paths["assembly"].name,
            ]
        elif mechanism_type == "gear_train":
            generated_files = [
                output_paths["shaft"].name,
                output_paths["clamp"].name,
                output_paths["output_gear"].name,
                output_paths["assembly"].name,
            ]
        elif mechanism_type == "slider_crank":
            generated_files = [
                output_paths["shaft"].name,
                output_paths["clamp"].name,
                output_paths["slider"].name,
                output_paths["assembly"].name,
            ]
        warnings = warnings or [
            make_test_warning(
                "ASSEMBLY_PARTIAL_ALIGNMENT",
                "warning",
                "Assembly was created with basic alignment only in the fake CAD runner.",
                related_artifact=output_paths["assembly"].name,
            ),
            make_test_warning(
                "PDF_EXPORT_NOT_IMPLEMENTED",
                "info",
                "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                related_artifact=output_paths["assembly"].name,
            ),
        ]
        warning_severity_summary = build_warning_summary(warnings)
        if (
            mechanism_type == "slider_crank_with_gear_train"
            and assembly_status == "partial_alignment_only"
            and mate_count < 6
        ):
            mate_count = 6
        if (
            mechanism_type == "slider_crank_with_gear_train"
            and assembly_status == "partial_alignment_only"
            and floating_components_detected > 0
            and floating_component_hints is None
            and floating_component_details is None
            and underconstrained_component_hints is None
            and mate_count >= 6
        ):
            floating_components_detected = 0
        if failed_mate_details is None and assembly_status != "full_basic_mate":
            if mechanism_type == "slider_crank_with_gear_train":
                failed_mate_details = []
            elif mechanism_type == "gear_train":
                failed_mate_details = [
                    {
                        "mate_type": "coincident_plane",
                        "target_entities": [
                            "Top Plane@driver_gear-1@gear_train_assembly",
                            "Top Plane@idler_gear-1@gear_train_assembly",
                        ],
                        "error_message": "Gear-train alignment mate did not fully resolve.",
                        "stage": "mate_creation",
                        "retry_attempted": True,
                        "retry_result": "failed:alternate_plane_selection",
                        "repair_strategy_used": "alternate_plane_selection",
                    }
                ]
            else:
                failed_mate_details = [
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
                ]
        elif failed_mate_details is None:
            failed_mate_details = []
        mate_failure_summary = mate_failure_summary or list(failed_mate_details)
        if floating_component_hints is None and floating_components_detected:
            floating_component_hints = (
                [
                    "output_gear may remain partially floating because only a subset of combined alignment mates succeeded.",
                ]
                if mechanism_type == "slider_crank_with_gear_train"
                else [
                    "output_gear may remain partially floating because only a subset of gear-train alignment mates succeeded.",
                ]
                if mechanism_type == "gear_train"
                else [
                    "clamp_jaw may remain partially floating because only a subset of mates succeeded.",
                ]
            )
        elif floating_component_hints is None:
            floating_component_hints = []
        if floating_component_details is None and floating_components_detected:
            floating_component_details = (
                [
                    {
                        "component_name": "output_gear",
                        "reason": "Only a subset of planned combined alignment mates succeeded.",
                        "evidence": "The fake runner left the combined package in partial alignment for review.",
                        "suggested_fix": "Inspect subgroup plane selections and coupling assumptions before retrying.",
                    }
                ]
                if mechanism_type == "slider_crank_with_gear_train"
                else [
                    {
                        "component_name": "output_gear",
                        "reason": "Only a subset of planned gear-train alignment mates succeeded.",
                        "evidence": "The fake runner left the gear-train package in partial alignment for review.",
                        "suggested_fix": "Inspect alternate plane selections or center-distance assumptions before retrying.",
                    }
                ]
                if mechanism_type == "gear_train"
                else [
                    {
                        "component_name": "clamp_jaw",
                        "reason": "Only a subset of planned mates succeeded.",
                        "evidence": "The fake runner left the package in partial alignment for review.",
                        "suggested_fix": "Inspect alternate plane or axis selections before retrying.",
                    }
                ]
            )
        elif floating_component_details is None:
            floating_component_details = []
        if underconstrained_component_hints is None and floating_components_detected:
            underconstrained_component_hints = (
                [
                    "output_gear may remain partially floating because only a subset of combined alignment mates succeeded.",
                    {
                        "component_name": "slider_crank_gear_train_assembly",
                        "hint": "Assembly still permits limited review-only motion.",
                    },
                ]
                if mechanism_type == "slider_crank_with_gear_train"
                else [
                    "output_gear may remain partially floating because only a subset of alignment mates succeeded.",
                    {
                        "component_name": "gear_train_assembly",
                        "hint": "Assembly still permits limited review-only motion.",
                    },
                ]
                if mechanism_type == "gear_train"
                else [
                    "clamp_jaw may remain partially floating because only a subset of mates succeeded.",
                    {
                        "component_name": "torsion_machine_assembly",
                        "hint": "Assembly still permits limited review-only motion.",
                    },
                ]
            )
        elif underconstrained_component_hints is None:
            underconstrained_component_hints = []
        mate_attempt_summary = mate_attempt_summary or {
            "attempted": 6 if mechanism_type == "slider_crank_with_gear_train" else 2,
            "succeeded": mate_count,
            "failed": len(mate_failure_summary),
        }
        if release_blockers is None:
            if release_readiness == "release_ready":
                release_blockers = []
            elif release_readiness == "review_only":
                release_blockers = [
                    "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                    "POST_MATE_VALIDATION_WARNING",
                ]
                if floating_components_detected > 0:
                    release_blockers.append("FLOATING_COMPONENTS_PRESENT")
            else:
                release_blockers = [
                    "BLOCKING_WARNING_PRESENT",
                    "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                    "POST_MATE_VALIDATION_FAILED",
                ]
        if repair_attempted and not repair_succeeded and "MATE_REPAIR_FAILED" not in release_blockers:
            release_blockers.append("MATE_REPAIR_FAILED")
        pdf_files = pdf_files or []
        pdf_export_warnings = pdf_export_warnings or [
            make_test_warning(
                "PDF_EXPORT_NOT_AVAILABLE",
                "info",
                "PDF review export is optional in milestone 1.2 and was not available in the fake CAD runner.",
                related_artifact=output_paths["assembly"].name,
            )
        ]
        pdf_limitations = pdf_limitations or (
            [
                "PDF review export is optional in the current policy and was not available in the fake CAD runner."
            ]
            if pdf_export_status in {"pdf_export_not_available", "pdf_export_failed"}
            else []
        )
        pdf_runtime_notes = pdf_runtime_notes or [
            "Fake CAD runner reports PDF export metadata deterministically for tests."
        ]
        payload: dict[str, object] = {
            "runner_name": "fake_cad_runner",
            "backend_type": "test_backend",
            "created_at": "2026-01-01T00:00:00+00:00",
            "status": "SUCCESS",
            "generated_files": generated_files,
            "exported_files": [output_paths["step"].name],
            "shaft_file": output_paths["shaft"].name,
            "clamp_file": output_paths["clamp"].name,
            "parameters_used": cad_parameters,
            "mate_attempted": True,
            "mate_succeeded": mate_succeeded,
            "mate_count": mate_count,
            "post_mate_verification_run": True,
            "floating_components_detected": floating_components_detected,
            "floating_component_details": floating_component_details,
            "underconstrained_component_hints": underconstrained_component_hints,
            "mate_attempt_summary": mate_attempt_summary,
            "mate_failure_summary": mate_failure_summary,
            "repair_attempted": repair_attempted,
            "repair_succeeded": repair_succeeded,
            "pdf_export_attempted": pdf_export_attempted,
            "pdf_export_succeeded": pdf_export_succeeded,
            "pdf_files": pdf_files,
            "pdf_export_status": pdf_export_status,
            "pdf_export_warnings": pdf_export_warnings,
            "pdf_limitations": pdf_limitations,
            "pdf_runtime_notes": pdf_runtime_notes,
            "post_mate_validation_status": post_mate_validation_status,
            "release_readiness": release_readiness,
            "release_blockers": release_blockers,
            "warnings": warnings,
            "warning_severity_summary": warning_severity_summary,
            "failed_mate_details": failed_mate_details,
            "floating_component_hints": floating_component_hints,
            "stdout_log": stdout_name,
            "stderr_log": stderr_name,
        }
        if include_assembly_file:
            payload["assembly_file"] = output_paths["assembly"].name
        if include_assembly_status:
            payload["assembly_status"] = assembly_status
        if mechanism_type == "slider_crank_with_gear_train":
            payload["mechanism_type"] = "slider_crank_with_gear_train"
            payload["generated_file_roles"] = {
                "primary_part": output_paths["shaft"].name,
                "secondary_part": output_paths["clamp"].name,
                "additional_part_files": [
                    output_paths["slider"].name,
                    output_paths["driver_gear"].name,
                    output_paths["idler_gear"].name,
                    output_paths["output_gear"].name,
                ],
                "assembly": output_paths["assembly"].name,
            }
        elif mechanism_type == "slider_crank":
            payload["mechanism_type"] = "slider_crank"
            payload["generated_file_roles"] = {
                "primary_part": output_paths["shaft"].name,
                "secondary_part": output_paths["clamp"].name,
                "additional_part_files": [output_paths["slider"].name],
                "assembly": output_paths["assembly"].name,
            }
        elif mechanism_type == "gear_train":
            payload["mechanism_type"] = "gear_train"
            payload["generated_file_roles"] = {
                "primary_part": output_paths["shaft"].name,
                "secondary_part": output_paths["clamp"].name,
                "additional_part_files": [output_paths["output_gear"].name],
                "assembly": output_paths["assembly"].name,
            }

        output_paths["manifest"].write_text(
            json.dumps(payload, indent=2),
            encoding="utf-8",
        )


class FakeCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        self._write_native_outputs(output_paths)
        self._write_success_manifest(artifact_dir, cad_parameters, output_paths)
        native_file_paths = [
            output_paths["shaft"],
            output_paths["clamp"],
            output_paths["assembly"],
        ]
        if "driver_gear" in output_paths:
            native_file_paths.insert(2, output_paths["slider"])
            native_file_paths.insert(3, output_paths["driver_gear"])
            native_file_paths.insert(4, output_paths["idler_gear"])
            native_file_paths.insert(5, output_paths["output_gear"])
        if "output_gear" in output_paths:
            if "driver_gear" not in output_paths:
                native_file_paths.insert(2, output_paths["output_gear"])
        if "slider" in output_paths:
            if "driver_gear" not in output_paths:
                native_file_paths.insert(2, output_paths["slider"])
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="fake_test_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
            native_file_paths=native_file_paths,
        )


class ReleaseReadyCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(
            artifact_dir,
            cad_parameters,
            output_paths,
            assembly_status="full_basic_mate",
            floating_components_detected=False,
            post_mate_validation_status="passed",
            release_readiness="release_ready",
            mate_succeeded=True,
            mate_count=2,
            warnings=[
                make_test_warning(
                    "PDF_EXPORT_NOT_IMPLEMENTED",
                    "info",
                    "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                    related_artifact=output_paths["assembly"].name,
                )
            ],
            release_blockers=[],
            failed_mate_details=[],
            floating_component_hints=[],
        )
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="release_ready_test_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class ReleaseReadyWarningCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(
            artifact_dir,
            cad_parameters,
            output_paths,
            assembly_status="full_basic_mate",
            floating_components_detected=False,
            post_mate_validation_status="passed",
            release_readiness="release_ready",
            mate_succeeded=True,
            mate_count=2,
            warnings=[
                make_test_warning(
                    "SAVE_RETURN_VALUE_WARNING",
                    "warning",
                    "SolidWorks SaveAs3 returned a non-success value for torsion_machine_assembly.sldasm, but the file exists and was accepted.",
                    related_artifact=output_paths["assembly"].name,
                ),
                make_test_warning(
                    "PDF_EXPORT_NOT_IMPLEMENTED",
                    "info",
                    "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                    related_artifact=output_paths["assembly"].name,
                ),
            ],
            release_blockers=[],
            failed_mate_details=[],
            floating_component_hints=[],
        )
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="release_ready_warning_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class BlockingWarningCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(
            artifact_dir,
            cad_parameters,
            output_paths,
            assembly_status="full_basic_mate",
            floating_components_detected=False,
            post_mate_validation_status="passed",
            release_readiness="not_release_ready",
            mate_succeeded=True,
            mate_count=2,
            warnings=[
                make_test_warning(
                    "CAD_RUNNER_BLOCKER",
                    "blocking_warning",
                    "A blocking warning was raised by the fake CAD runner.",
                    related_artifact=output_paths["assembly"].name,
                ),
                make_test_warning(
                    "PDF_EXPORT_NOT_IMPLEMENTED",
                    "info",
                    "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                    related_artifact=output_paths["assembly"].name,
                ),
            ],
            release_blockers=[
                "BLOCKING_WARNING_PRESENT"
            ],
            failed_mate_details=[],
            floating_component_hints=[],
        )
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="blocking_warning_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class ReleaseReadyBlockedCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(
            artifact_dir,
            cad_parameters,
            output_paths,
            assembly_status="full_basic_mate",
            floating_components_detected=False,
            post_mate_validation_status="passed",
            release_readiness="release_ready",
            mate_succeeded=True,
            mate_count=2,
            warnings=[
                make_test_warning(
                    "PDF_EXPORT_NOT_IMPLEMENTED",
                    "info",
                    "PDF export is not implemented in milestone 1.0; review package currently includes native CAD and STEP only.",
                    related_artifact=output_paths["assembly"].name,
                )
            ],
            release_blockers=["UNEXPECTED_BLOCKER_STILL_PRESENT"],
            failed_mate_details=[],
            floating_component_hints=[],
        )
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="release_ready_blocked_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class RepairRecoveredCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(
            artifact_dir,
            cad_parameters,
            output_paths,
            assembly_status="full_basic_mate",
            floating_components_detected=0,
            post_mate_validation_status="passed",
            release_readiness="release_ready",
            mate_succeeded=True,
            mate_count=2,
            warnings=[
                make_test_warning(
                    "PDF_EXPORT_NOT_IMPLEMENTED",
                    "info",
                    "PDF export is not implemented in milestone 1.1; review package currently includes native CAD and STEP only.",
                    related_artifact=output_paths["assembly"].name,
                )
            ],
            release_blockers=[],
            failed_mate_details=[],
            floating_component_hints=[],
            floating_component_details=[],
            underconstrained_component_hints=[],
            mate_attempt_summary={"attempted": 2, "succeeded": 2, "failed": 0},
            mate_failure_summary=[],
            repair_attempted=True,
            repair_succeeded=True,
        )
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="repair_recovered_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class PostMateFailedCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(
            artifact_dir,
            cad_parameters,
            output_paths,
            assembly_status="mate_attempt_failed",
            floating_components_detected=1,
            post_mate_validation_status="failed",
            release_readiness="not_release_ready",
            mate_succeeded=False,
            mate_count=0,
            warnings=[
                make_test_warning(
                    "ASSEMBLY_MATE_FAILED",
                    "blocking_warning",
                    "The fake runner could not complete the basic assembly mate set.",
                    related_artifact=output_paths["assembly"].name,
                ),
                make_test_warning(
                    "PDF_EXPORT_NOT_IMPLEMENTED",
                    "info",
                    "PDF export is not implemented in milestone 1.1; review package currently includes native CAD and STEP only.",
                    related_artifact=output_paths["assembly"].name,
                ),
            ],
            release_blockers=[
                "BLOCKING_WARNING_PRESENT",
                "ASSEMBLY_ALIGNMENT_INCOMPLETE",
                "POST_MATE_VALIDATION_FAILED",
                "FLOATING_COMPONENTS_PRESENT",
                "MATE_REPAIR_FAILED",
            ],
            failed_mate_details=[
                {
                    "mate_type": "concentric",
                    "target_entities": [
                        "ShaftMateAxis@main_torsion_shaft-1@torsion_machine_assembly",
                        "ClampMateAxis@clamp_jaw-1@torsion_machine_assembly",
                    ],
                    "error_message": "Required assembly axes were not selectable.",
                    "stage": "selection",
                    "retry_attempted": True,
                    "retry_result": "selection_failed",
                    "repair_strategy_used": "reselect_reference_axes_after_rebuild",
                },
                {
                    "mate_type": "coincident_plane",
                    "target_entities": [
                        "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                        "Front Plane@clamp_jaw-1@torsion_machine_assembly",
                    ],
                    "error_message": "Required assembly planes were not selectable.",
                    "stage": "selection",
                    "retry_attempted": True,
                    "retry_result": "selection_failed",
                    "repair_strategy_used": "alternate_plane_selection",
                }
            ],
            floating_component_hints=[
                "clamp_jaw is likely still floating because basic mates could not be completed."
            ],
            floating_component_details=[
                {
                    "component_name": "clamp_jaw",
                    "reason": "No reliable mate set was established.",
                    "evidence": "The fake runner left the assembly in mate_attempt_failed.",
                    "suggested_fix": "Inspect reference axis and plane selection before retrying.",
                }
            ],
            underconstrained_component_hints=[
                "clamp_jaw is likely still floating because basic mates could not be completed."
            ],
            mate_attempt_summary={"attempted": 2, "succeeded": 0, "failed": 2},
            mate_failure_summary=[
                {
                    "mate_type": "concentric",
                    "target_entities": [
                        "ShaftMateAxis@main_torsion_shaft-1@torsion_machine_assembly",
                        "ClampMateAxis@clamp_jaw-1@torsion_machine_assembly",
                    ],
                    "error_message": "Required assembly axes were not selectable.",
                    "stage": "selection",
                    "retry_attempted": True,
                    "retry_result": "selection_failed",
                    "repair_strategy_used": "reselect_reference_axes_after_rebuild",
                },
                {
                    "mate_type": "coincident_plane",
                    "target_entities": [
                        "Front Plane@main_torsion_shaft-1@torsion_machine_assembly",
                        "Front Plane@clamp_jaw-1@torsion_machine_assembly",
                    ],
                    "error_message": "Required assembly planes were not selectable.",
                    "stage": "selection",
                    "retry_attempted": True,
                    "retry_result": "selection_failed",
                    "repair_strategy_used": "alternate_plane_selection",
                }
            ],
            repair_attempted=True,
            repair_succeeded=False,
        )
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="post_mate_failed_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class PdfReadyCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        pdf_names = [
            "assembly_review.pdf",
            "shaft_review.pdf",
            "clamp_review.pdf",
        ]
        for name in pdf_names:
            (artifact_dir / name).write_bytes(b"%PDF-1.4 fake")
        self._write_success_manifest(
            artifact_dir,
            cad_parameters,
            output_paths,
            assembly_status="full_basic_mate",
            floating_components_detected=0,
            post_mate_validation_status="passed",
            release_readiness="release_ready",
            mate_succeeded=True,
            mate_count=2,
            warnings=[
                make_test_warning(
                    "PDF_EXPORT_PACKAGE_READY",
                    "info",
                    "PDF review package was generated successfully in the fake CAD runner.",
                    related_artifact=output_paths["assembly"].name,
                )
            ],
            release_blockers=[],
            failed_mate_details=[],
            floating_component_hints=[],
            floating_component_details=[],
            underconstrained_component_hints=[],
            mate_attempt_summary={"attempted": 2, "succeeded": 2, "failed": 0},
            mate_failure_summary=[],
            repair_attempted=False,
            repair_succeeded=False,
            pdf_export_attempted=True,
            pdf_export_succeeded=True,
            pdf_files=pdf_names,
            pdf_export_status="full_pdf_package",
            pdf_export_warnings=[],
        )
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="pdf_ready_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class MissingClampCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(artifact_dir, cad_parameters, output_paths)
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="missing_clamp_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class MissingAssemblyCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(artifact_dir, cad_parameters, output_paths)
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="missing_assembly_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class MissingStepCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        self._write_success_manifest(artifact_dir, cad_parameters, output_paths)
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="missing_step_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class MissingManifestCadRunner(BaseFakeCadRunner):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_logs(artifact_dir)
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=None,
            backend="missing_manifest_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class BadManifestCadRunner(BaseFakeCadRunner):
    def __init__(
        self,
        *,
        include_assembly_file: bool = True,
        include_assembly_status: bool = True,
    ) -> None:
        self.include_assembly_file = include_assembly_file
        self.include_assembly_status = include_assembly_status

    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        output_paths = self._output_paths(artifact_dir, cad_parameters)
        output_paths["shaft"].write_bytes(b"fake shaft")
        output_paths["clamp"].write_bytes(b"fake clamp")
        output_paths["assembly"].write_bytes(b"fake assembly")
        output_paths["step"].write_bytes(b"fake step")
        self._write_success_manifest(
            artifact_dir,
            cad_parameters,
            output_paths,
            include_assembly_file=self.include_assembly_file,
            include_assembly_status=self.include_assembly_status,
        )
        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=output_paths["manifest"],
            backend="bad_manifest_runner",
            metadata={
                "stdout_log_path": "runner_stdout.log",
                "stderr_log_path": "runner_stderr.log",
            },
        )


class MissingBomCadExecutorWorker(CadExecutorWorker):
    def run(self, artifact_dir: Path):
        result = super().run(artifact_dir)
        if result.success and result.bom_path is not None and result.bom_path.exists():
            result.bom_path.unlink()
        return result


class InvalidPackageSummaryCadExecutorWorker(CadExecutorWorker):
    def _write_package_summary(
        self,
        path: Path,
        manifest: dict[str, object],
        report: dict[str, object],
        generated_paths: dict[str, Path],
        bom_path: Path,
    ) -> None:
        path.write_text(
            json.dumps(
                {
                    "checker_status": report.get("status", "UNKNOWN"),
                    "assembly_status": manifest.get("assembly_status", "unknown"),
                },
                indent=2,
            ),
            encoding="utf-8",
        )


class MissingPdfStatusCadExecutorWorker(CadExecutorWorker):
    def _write_package_summary(
        self,
        path: Path,
        manifest: dict[str, object],
        report: dict[str, object],
        generated_paths: dict[str, Path],
        bom_path: Path,
    ) -> None:
        super()._write_package_summary(path, manifest, report, generated_paths, bom_path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload.pop("pdf_export_status", None)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


class MissingBomSummaryCadExecutorWorker(CadExecutorWorker):
    def _write_package_summary(
        self,
        path: Path,
        manifest: dict[str, object],
        report: dict[str, object],
        generated_paths: dict[str, Path],
        bom_path: Path,
    ) -> None:
        super()._write_package_summary(path, manifest, report, generated_paths, bom_path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload.pop("bom_summary", None)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


class MissingRunnerInputSchemaCadExecutorWorker(CadExecutorWorker):
    def _write_package_summary(
        self,
        path: Path,
        manifest: dict[str, object],
        report: dict[str, object],
        generated_paths: dict[str, Path],
        bom_path: Path,
    ) -> None:
        super()._write_package_summary(path, manifest, report, generated_paths, bom_path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload.pop("runner_input_schema_version", None)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


class MissingApprovalPacketQaDocsWorker(QaDocsWorker):
    def run(self, task, artifact_dir: Path):
        result = super().run(task, artifact_dir)
        packet_path = artifact_dir / "approval_packet.json"
        if result.success and packet_path.exists():
            packet_path.unlink()
        return result


class MissingReleasePacketQaDocsWorker(QaDocsWorker):
    def run(self, task, artifact_dir: Path):
        result = super().run(task, artifact_dir)
        packet_path = artifact_dir / "release_packet.json"
        if result.success and packet_path.exists():
            packet_path.unlink()
            result.release_packet_path = None
        return result


class UnexpectedReleasePacketQaDocsWorker(QaDocsWorker):
    def run(self, task, artifact_dir: Path):
        result = super().run(task, artifact_dir)
        if result.success and result.release_packet_path is None:
            rogue_path = artifact_dir / "release_packet.json"
            rogue_path.write_text(
                json.dumps(
                    {
                        "packet_type": "release_packet_v0.9b",
                        "release_classification": "release_ready",
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        return result


class MissingApprovalSeverityQaDocsWorker(QaDocsWorker):
    def run(self, task, artifact_dir: Path):
        result = super().run(task, artifact_dir)
        packet_path = artifact_dir / "approval_packet.json"
        if result.success and packet_path.exists():
            payload = json.loads(packet_path.read_text(encoding="utf-8"))
            payload.pop("warning_severity_summary", None)
            packet_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return result


class RunTaskTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_dir = (
            Path(__file__).resolve().parent.parent
            / ".test_runs"
            / f"run-{uuid4().hex[:8]}"
        )
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.base_dir, ignore_errors=True)

    def test_run_task_creates_review_package_and_completes(self) -> None:
        task = self.manager.create_task(
            title="L bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = self.manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id

        self.assertEqual(final_task.status, "done")
        self.assertTrue((artifact_dir / "main_torsion_shaft.sldprt").exists())
        self.assertTrue((artifact_dir / "clamp_jaw.sldprt").exists())
        self.assertTrue((artifact_dir / "torsion_machine_assembly.sldasm").exists())
        self.assertTrue((artifact_dir / "assembly.step").exists())
        self.assertTrue((artifact_dir / "bom.csv").exists())
        self.assertTrue((artifact_dir / "package_summary.json").exists())
        self.assertTrue((artifact_dir / "approval_packet.json").exists())
        self.assertFalse((artifact_dir / "release_packet.json").exists())
        self.assertTrue((artifact_dir / "summary.md").exists())

        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )
        approval_packet = json.loads(
            (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
        )

        self.assertIn("assembly.step", summary)
        self.assertIn("BOM file: bom.csv", summary)
        self.assertIn("Package summary: package_summary.json", summary)
        self.assertIn("Approval packet: approval_packet.json", summary)
        self.assertIn("Runner input schema: cad_runner_input_v2", summary)
        self.assertIn("Runner input file: runner_input.json", summary)
        self.assertIn(
            "Release packet: not generated because release governance did not classify this package as release_ready.",
            summary,
        )
        self.assertIn("Release readiness: review_only", summary)
        self.assertIn("Warning severity summary: info=1, warning=1, blocking_warning=0", summary)
        self.assertIn("Co blocking warning: False", summary)
        self.assertIn("Floating component hints:", summary)
        self.assertIn("Mate attempted: True", summary)
        self.assertIn("Mate succeeded: False", summary)
        self.assertEqual(package_summary["checker_status"], "SAFE")
        self.assertIn("assembly.step", package_summary["exported_neutral_files"])
        self.assertEqual(package_summary["release_readiness"], "review_only")
        self.assertTrue(package_summary["release_blockers"])
        self.assertEqual(
            package_summary["runner_input_schema_version"],
            "cad_runner_input_v2",
        )
        self.assertEqual(package_summary["runner_input_file"], "runner_input.json")
        self.assertEqual(
            package_summary["mate_plan_summary"]["planned_mate_count"],
            2,
        )
        self.assertEqual(package_summary["bom_row_count"], 3)
        self.assertIn("material", package_summary["bom_fields_present"])
        self.assertTrue(package_summary["missing_bom_metadata"])
        self.assertIn("## BOM", summary)
        self.assertIn("Missing BOM metadata:", summary)
        self.assertEqual(approval_packet["release_readiness"], "review_only")
        self.assertEqual(approval_packet["bom_path"], "bom.csv")
        self.assertEqual(
            approval_packet["bom_summary"],
            package_summary["bom_summary"],
        )
        self.assertIn("warning_severity_summary", approval_packet)
        self.assertEqual(
            approval_packet["runner_input_schema_version"],
            "cad_runner_input_v2",
        )
        self.assertEqual(approval_packet["runner_input_file"], "runner_input.json")
        self.assertIn("failed_mate_details", approval_packet["mate_diagnostics"])
        self.assertIn("floating_component_hints", approval_packet["mate_diagnostics"])

    def test_run_task_carries_slider_crank_native_metadata(self) -> None:
        task = self.manager.create_task(
            title="Slider crank mechanism",
            user_goal="Create a tay quay con truot review package for layout review.",
        )

        final_task, _ = self.manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        spec = json.loads((artifact_dir / "spec.json").read_text(encoding="utf-8"))
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )
        approval_packet = json.loads(
            (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
        )
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")

        self.assertEqual(final_task.status, "done")
        self.assertEqual(spec["mechanism_type"], "slider_crank")
        self.assertEqual(
            spec["parts_to_generate"],
            ["crank_disk", "connecting_rod", "slider_block"],
        )
        self.assertEqual(package_summary["mechanism_type"], "slider_crank")
        self.assertEqual(package_summary["design_family"], "slider_crank")
        self.assertEqual(
            package_summary["generation_strategy"],
            "slider_crank_native_v1",
        )
        self.assertEqual(
            package_summary["planned_parts_to_generate"],
            ["crank_disk", "connecting_rod", "slider_block"],
        )
        self.assertEqual(package_summary["runner_input_file"], "runner_input.json")
        self.assertEqual(
            package_summary["mate_plan_summary"]["planned_mate_count"],
            2,
        )
        self.assertEqual(
            package_summary["generated_native_files"],
            [
                "crank_disk.sldprt",
                "connecting_rod.sldprt",
                "slider_block.sldprt",
                "slider_crank_assembly.sldasm",
            ],
        )
        self.assertEqual(
            approval_packet["mechanism_type"],
            "slider_crank",
        )
        self.assertEqual(
            approval_packet["mate_plan_summary"]["plan_name"],
            "slider_crank_basic_alignment_plan",
        )
        self.assertIn("Mechanism type: slider_crank", summary)
        self.assertIn("Mate plan: slider_crank_basic_alignment_plan", summary)
        self.assertIn(
            "Planned mechanism parts: crank_disk, connecting_rod, slider_block",
            summary,
        )
        self.assertFalse(
            any("placeholder execution adapter" in item for item in package_summary["known_limitations"])
        )
        self.assertEqual(final_task.current_step, "completed_review_package")

    def test_run_task_carries_gear_train_native_metadata(self) -> None:
        task = self.manager.create_task(
            title="Three gear train mechanism",
            user_goal="Create a 3 bánh răng review package for layout review.",
        )

        final_task, _ = self.manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        spec = json.loads((artifact_dir / "spec.json").read_text(encoding="utf-8"))
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )
        approval_packet = json.loads(
            (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
        )
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")

        self.assertEqual(final_task.status, "done")
        self.assertEqual(spec["mechanism_type"], "gear_train")
        self.assertEqual(
            spec["parts_to_generate"],
            ["driver_gear", "idler_gear", "output_gear"],
        )
        self.assertEqual(package_summary["mechanism_type"], "gear_train")
        self.assertEqual(package_summary["design_family"], "gear_train")
        self.assertEqual(
            package_summary["generation_strategy"],
            "gear_train_native_v1",
        )
        self.assertEqual(
            package_summary["planned_parts_to_generate"],
            ["driver_gear", "idler_gear", "output_gear"],
        )
        self.assertEqual(package_summary["runner_input_file"], "runner_input.json")
        self.assertEqual(
            package_summary["mate_plan_summary"]["planned_mate_count"],
            2,
        )
        self.assertEqual(
            package_summary["generated_native_files"],
            [
                "driver_gear.sldprt",
                "idler_gear.sldprt",
                "output_gear.sldprt",
                "gear_train_assembly.sldasm",
            ],
        )
        self.assertEqual(package_summary["bom_row_count"], 4)
        self.assertEqual(approval_packet["mechanism_type"], "gear_train")
        self.assertEqual(
            approval_packet["mate_plan_summary"]["plan_name"],
            "gear_train_basic_alignment_plan",
        )
        self.assertIn("Mechanism type: gear_train", summary)
        self.assertIn("Mate plan: gear_train_basic_alignment_plan", summary)
        self.assertIn(
            "Planned mechanism parts: driver_gear, idler_gear, output_gear",
            summary,
        )
        self.assertFalse(
            any("placeholder execution adapter" in item for item in package_summary["known_limitations"])
        )
        self.assertEqual(final_task.current_step, "completed_review_package")

    def test_run_task_carries_combined_native_metadata(self) -> None:
        task = self.manager.create_task(
            title="Slider crank with three gears mechanism",
            user_goal="Create a tay quay con truot 3 banh rang review package for layout review.",
        )

        final_task, _ = self.manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        spec = json.loads((artifact_dir / "spec.json").read_text(encoding="utf-8"))
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )
        approval_packet = json.loads(
            (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
        )
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")

        self.assertEqual(final_task.status, "done")
        self.assertEqual(spec["mechanism_type"], "slider_crank_with_gear_train")
        self.assertEqual(
            spec["parts_to_generate"],
            [
                "crank_disk",
                "connecting_rod",
                "slider_block",
                "driver_gear",
                "idler_gear",
                "output_gear",
            ],
        )
        self.assertEqual(
            package_summary["mechanism_type"],
            "slider_crank_with_gear_train",
        )
        self.assertEqual(
            package_summary["design_family"],
            "slider_crank_with_gear_train",
        )
        self.assertEqual(
            package_summary["generation_strategy"],
            "slider_crank_with_gear_train_native_v1",
        )
        self.assertEqual(
            package_summary["planned_parts_to_generate"],
            [
                "crank_disk",
                "connecting_rod",
                "slider_block",
                "driver_gear",
                "idler_gear",
                "output_gear",
            ],
        )
        self.assertEqual(package_summary["runner_input_file"], "runner_input.json")
        self.assertEqual(
            package_summary["mate_plan_summary"]["planned_mate_count"],
            6,
        )
        self.assertEqual(
            package_summary["generated_native_files"],
            [
                "crank_disk.sldprt",
                "connecting_rod.sldprt",
                "slider_block.sldprt",
                "driver_gear.sldprt",
                "idler_gear.sldprt",
                "output_gear.sldprt",
                "slider_crank_gear_train_assembly.sldasm",
            ],
        )
        self.assertEqual(package_summary["bom_row_count"], 7)
        self.assertEqual(
            approval_packet["mechanism_type"],
            "slider_crank_with_gear_train",
        )
        self.assertEqual(
            approval_packet["mate_plan_summary"]["plan_name"],
            "combined_cross_anchor_basic_mate_plan",
        )
        self.assertIn("Mechanism type: slider_crank_with_gear_train", summary)
        self.assertIn("Mate plan: combined_cross_anchor_basic_mate_plan", summary)
        self.assertIn(
            "Planned mechanism parts: crank_disk, connecting_rod, slider_block, driver_gear, idler_gear, output_gear",
            summary,
        )
        self.assertFalse(
            any(
                "placeholder execution adapter" in item
                for item in package_summary["known_limitations"]
            )
        )
        self.assertEqual(final_task.current_step, "completed_review_package")

    def test_bom_enrichment_is_reflected_in_summary_and_packets(self) -> None:
        task = self.manager.create_task(
            title="BOM enriched package",
            user_goal="Create a review package with enriched BOM metadata.",
        )

        final_task, _ = self.manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )
        approval_packet = json.loads(
            (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
        )
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")
        bom_lines = (artifact_dir / "bom.csv").read_text(encoding="utf-8").splitlines()

        self.assertEqual(final_task.status, "done")
        self.assertIn(
            "part_name,file_name,quantity,type,material,classification,revision,source,generated_by,notes",
            bom_lines[0],
        )
        self.assertIn("main_torsion_shaft", bom_lines[1])
        self.assertEqual(package_summary["bom_summary"]["row_count"], 3)
        self.assertIn("generated_by", package_summary["bom_fields_present"])
        self.assertTrue(package_summary["bom_quality_notes"])
        self.assertTrue(package_summary["missing_bom_metadata"])
        self.assertEqual(approval_packet["bom_path"], "bom.csv")
        self.assertEqual(approval_packet["bom_summary"], package_summary["bom_summary"])
        self.assertEqual(
            approval_packet["missing_bom_metadata"],
            package_summary["missing_bom_metadata"],
        )
        self.assertIn("## BOM", summary)
        self.assertIn("BOM rows: 3", summary)
        self.assertIn("generated_by", summary)

    def test_run_task_waits_for_approval_when_required(self) -> None:
        task = self.manager.create_task(
            title="Gear housing",
            user_goal="Create a housing for a compact gear train.",
            approval_required=True,
        )

        final_task, _ = self.manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "waiting_approval")
        self.assertEqual(final_task.current_step, "awaiting_review_approval")

    def test_run_task_waits_for_release_approval_when_release_ready(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=ReleaseReadyCadRunner()),
        )
        task = manager.create_task(
            title="Release-ready torsion set",
            user_goal="Create a release-ready torsion review package.",
            approval_required=True,
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "waiting_approval")
        self.assertEqual(final_task.current_step, "awaiting_release_approval")

    def test_run_task_completes_as_release_package_when_release_ready(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=ReleaseReadyCadRunner()),
        )
        task = manager.create_task(
            title="Release-ready torsion set",
            user_goal="Create a release-ready torsion review package.",
        )

        final_task, _ = manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")
        release_packet = json.loads(
            (artifact_dir / "release_packet.json").read_text(encoding="utf-8")
        )

        self.assertEqual(final_task.status, "done")
        self.assertEqual(final_task.current_step, "completed_release_package")
        self.assertIn("Release readiness: release_ready", summary)
        self.assertIn("Danh gia package: release_ready.", summary)
        self.assertIn("Release packet: release_packet.json", summary)
        self.assertIn("Runner input schema: cad_runner_input_v2", summary)
        self.assertEqual(release_packet["bom_path"], str(artifact_dir / "bom.csv"))
        self.assertEqual(release_packet["pdf_export_status"], "pdf_export_not_available")
        self.assertTrue(release_packet["pdf_limitations"])
        self.assertEqual(release_packet["review_bundle_files"]["bom"], "bom.csv")
        self.assertEqual(
            release_packet["runner_input_schema_version"],
            "cad_runner_input_v2",
        )
        self.assertEqual(release_packet["runner_input_file"], "runner_input.json")
        self.assertTrue(release_packet["artifact_paths"]["runner_input_path"].endswith("runner_input.json"))
        self.assertEqual(release_packet["release_classification"], "release_ready")
        self.assertEqual(release_packet["release_readiness"], "release_ready")
        self.assertEqual(release_packet["release_blockers"], [])

    def test_non_blocking_warning_does_not_block_release_ready(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=ReleaseReadyWarningCadRunner()),
        )
        task = manager.create_task(
            title="Release-ready torsion set with warnings",
            user_goal="Create a release-ready torsion review package with non-blocking warnings.",
        )

        final_task, _ = manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )

        self.assertEqual(final_task.status, "done")
        self.assertEqual(final_task.current_step, "completed_release_package")
        self.assertEqual(package_summary["release_readiness"], "release_ready")
        self.assertEqual(
            package_summary["warning_severity_summary"]["blocking_warning_count"],
            0,
        )

    def test_blocking_warning_forces_review_path(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=BlockingWarningCadRunner()),
        )
        task = manager.create_task(
            title="Blocking warning torsion set",
            user_goal="Create a torsion review package with a blocking warning.",
            approval_required=True,
        )

        final_task, _ = manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")

        self.assertEqual(final_task.status, "waiting_approval")
        self.assertEqual(final_task.current_step, "awaiting_review_approval")
        self.assertIn("Co blocking warning: True", summary)
        self.assertFalse((artifact_dir / "release_packet.json").exists())

    def test_run_task_goes_to_need_clarification_when_inputs_missing(self) -> None:
        task = self.manager.create_task(
            title="Motor plate",
            user_goal="Create a motor plate for a NEMA17 mount.",
            required_inputs=["hole spacing", "plate thickness"],
            missing_inputs=["hole spacing"],
        )

        final_task, _ = self.manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id

        self.assertEqual(final_task.status, "need_clarification")
        self.assertTrue((artifact_dir / "spec.json").exists())
        self.assertFalse((artifact_dir / "check_report.json").exists())

    def test_run_task_fails_when_planner_cannot_build_valid_spec(self) -> None:
        task = self.manager.create_task(
            title="   ",
            user_goal="   ",
        )

        final_task, _ = self.manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("Planner could not", final_task.last_error)

    def test_run_task_retries_checker_once_then_fails(self) -> None:
        task = self.manager.create_task(
            title="Fixture plate",
            user_goal="Create a plate for a fixture.",
            required_inputs=["   "],
        )

        final_task, _ = self.manager.run_task(task.task_id)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        report = json.loads(
            (artifact_dir / "check_report.json").read_text(encoding="utf-8")
        )

        self.assertEqual(final_task.status, "failed")
        self.assertEqual(final_task.retry_count, 1)
        self.assertEqual(report["status"], "FAILED")
        self.assertIn("No required_inputs", final_task.last_error)

    def test_run_task_fails_when_required_planning_artifact_is_missing(self) -> None:
        task = self.manager.create_task(
            title="Artifact validation bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        routed_task, _ = self.manager.route_task(task.task_id)
        routed_task, _ = self.manager._run_planner(routed_task)
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        self.assertEqual(routed_task.status, "engineering_check")
        (artifact_dir / "spec.json").unlink()

        final_task, _ = self.manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("Planning artifacts missing", final_task.last_error)

    def test_run_task_fails_when_cad_runner_does_not_create_clamp_file(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=MissingClampCadRunner()),
        )
        task = manager.create_task(
            title="Missing clamp bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid cad_manifest", final_task.last_error)

    def test_run_task_fails_when_cad_runner_does_not_create_assembly_file(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=MissingAssemblyCadRunner()),
        )
        task = manager.create_task(
            title="Missing assembly bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid cad_manifest", final_task.last_error)

    def test_run_task_fails_when_step_export_is_missing(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=MissingStepCadRunner()),
        )
        task = manager.create_task(
            title="Missing STEP bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid cad_manifest", final_task.last_error)

    def test_run_task_fails_when_cad_manifest_is_missing(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=MissingManifestCadRunner()),
        )
        task = manager.create_task(
            title="Missing manifest bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("cad_manifest.json", final_task.last_error)

    def test_run_task_fails_when_manifest_is_missing_assembly_file(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(
                runner=BadManifestCadRunner(include_assembly_file=False),
            ),
        )
        task = manager.create_task(
            title="Bad manifest assembly file",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid cad_manifest", final_task.last_error)

    def test_run_task_fails_when_manifest_is_missing_assembly_status(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(
                runner=BadManifestCadRunner(include_assembly_status=False),
            ),
        )
        task = manager.create_task(
            title="Bad manifest assembly status",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid cad_manifest", final_task.last_error)

    def test_run_task_fails_when_bom_is_missing(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=MissingBomCadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Missing BOM bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("CAD artifact validation failed", final_task.last_error)

    def test_run_task_fails_when_package_summary_is_invalid(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=InvalidPackageSummaryCadExecutorWorker(
                runner=FakeCadRunner(),
            ),
        )
        task = manager.create_task(
            title="Invalid package summary bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid package_summary", final_task.last_error)

    def test_run_task_fails_when_release_ready_manifest_has_release_blockers(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=ReleaseReadyBlockedCadRunner()),
        )
        task = manager.create_task(
            title="Blocked release bracket",
            user_goal="Create a release-ready torsion review package.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid cad_manifest", final_task.last_error)

    def test_run_task_fails_when_approval_packet_is_missing(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
            qa_docs_worker=MissingApprovalPacketQaDocsWorker(),
        )
        task = manager.create_task(
            title="Missing approval packet bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("QA packet validation failed", final_task.last_error)

    def test_run_task_fails_when_approval_packet_missing_warning_severity_summary(
        self,
    ) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
            qa_docs_worker=MissingApprovalSeverityQaDocsWorker(),
        )
        task = manager.create_task(
            title="Missing approval severity bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("QA packet validation failed", final_task.last_error)

    def test_run_task_fails_when_release_ready_package_is_missing_release_packet(
        self,
    ) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=ReleaseReadyCadRunner()),
            qa_docs_worker=MissingReleasePacketQaDocsWorker(),
        )
        task = manager.create_task(
            title="Missing release packet bracket",
            user_goal="Create a release-ready torsion review package.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("QA packet validation failed", final_task.last_error)

    def test_run_task_fails_when_review_only_package_generates_release_packet(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
            qa_docs_worker=UnexpectedReleasePacketQaDocsWorker(),
        )
        task = manager.create_task(
            title="Unexpected release packet bracket",
            user_goal="Create a mounting bracket with two holes.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("QA packet validation failed", final_task.last_error)

    def test_repair_metadata_is_carried_into_packets(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=RepairRecoveredCadRunner()),
        )
        task = manager.create_task(
            title="Repair recovered release bracket",
            user_goal="Create a release-ready torsion review package after one safe repair.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "done")
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        approval_packet = json.loads(
            (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
        )
        release_packet = json.loads(
            (artifact_dir / "release_packet.json").read_text(encoding="utf-8")
        )
        self.assertTrue(approval_packet["repair_attempted"])
        self.assertTrue(approval_packet["repair_succeeded"])
        self.assertEqual(approval_packet["mate_attempt_summary"]["attempted"], 2)
        self.assertEqual(
            release_packet["release_decision_basis"]["repair_attempted"],
            True,
        )

    def test_post_mate_failure_blocks_release_and_skips_release_packet(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=PostMateFailedCadRunner()),
        )
        task = manager.create_task(
            title="Post mate failed review bracket",
            user_goal="Create a review package with explicit mating blockers.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "done")
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )
        approval_packet = json.loads(
            (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
        )
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")
        self.assertEqual(package_summary["release_readiness"], "not_release_ready")
        self.assertIn("POST_MATE_VALIDATION_FAILED", package_summary["release_blockers"])
        self.assertEqual(approval_packet["floating_components_detected"], 1)
        self.assertFalse((artifact_dir / "release_packet.json").exists())
        self.assertIn("Floating components detected: 1", summary)
        self.assertIn("Repair attempted: True", summary)

    def test_pdf_export_success_is_reflected_in_review_bundle(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=PdfReadyCadRunner()),
        )
        task = manager.create_task(
            title="PDF ready release bracket",
            user_goal="Create a release-ready package with PDF review exports.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "done")
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )
        approval_packet = json.loads(
            (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
        )
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")
        self.assertEqual(package_summary["pdf_export_status"], "full_pdf_package")
        self.assertEqual(len(package_summary["pdf_review_files"]), 3)
        self.assertEqual(
            package_summary["pdf_export_summary"]["generated_files"],
            package_summary["pdf_review_files"],
        )
        self.assertEqual(package_summary["pdf_export_summary"]["missing_files"], [])
        self.assertEqual(
            approval_packet["pdf_review_files"],
            package_summary["pdf_review_files"],
        )
        self.assertEqual(
            approval_packet["pdf_quality_notes"],
            package_summary["pdf_quality_notes"],
        )
        self.assertIn("## PDF artifacts", summary)
        self.assertIn("assembly_review.pdf", summary)

    def test_pdf_not_available_keeps_package_valid_with_limitations(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=CadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="PDF optional review bracket",
            user_goal="Create a review package even when PDF export is unavailable.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "done")
        artifact_dir = self.base_dir / "board" / "artifacts" / task.task_id
        package_summary = json.loads(
            (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
        )
        summary = (artifact_dir / "summary.md").read_text(encoding="utf-8")
        self.assertEqual(package_summary["pdf_export_status"], "pdf_export_not_available")
        self.assertTrue(package_summary["known_limitations"])
        self.assertTrue(package_summary["pdf_limitations"])
        self.assertTrue(package_summary["pdf_quality_notes"])
        self.assertIn("## Known limitations", summary)
        self.assertIn("PDF export status: pdf_export_not_available", summary)
        self.assertIn("PDF limitations:", summary)
        self.assertIn("## Recommended next action", summary)

    def test_run_task_fails_when_package_summary_missing_pdf_export_status(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=MissingPdfStatusCadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Missing PDF status bracket",
            user_goal="Create a review package with malformed package summary.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid package_summary", final_task.last_error)

    def test_run_task_fails_when_package_summary_missing_bom_summary(self) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=MissingBomSummaryCadExecutorWorker(runner=FakeCadRunner()),
        )
        task = manager.create_task(
            title="Missing BOM summary bracket",
            user_goal="Create a review package with malformed BOM summary metadata.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid package_summary", final_task.last_error)

    def test_run_task_fails_when_package_summary_missing_runner_input_schema_version(
        self,
    ) -> None:
        manager = BoardManager(
            self.base_dir,
            cad_executor_worker=MissingRunnerInputSchemaCadExecutorWorker(
                runner=FakeCadRunner()
            ),
        )
        task = manager.create_task(
            title="Missing runner input schema bracket",
            user_goal="Create a review package with malformed runner input schema metadata.",
        )

        final_task, _ = manager.run_task(task.task_id)

        self.assertEqual(final_task.status, "failed")
        self.assertIn("invalid package_summary", final_task.last_error)
