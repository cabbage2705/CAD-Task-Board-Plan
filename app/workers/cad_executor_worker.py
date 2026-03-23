from __future__ import annotations

import csv
import inspect
import json
import os
import shlex
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol
from uuid import uuid4

from app.generators import GeneratorRegistry
from app.generators.base import GenerationPlan
from app.mechanism_contracts import (
    RUNNER_INPUT_SCHEMA_VERSION,
    build_mate_plan,
    build_mate_plan_summary,
)


def _write_runner_logs(
    artifact_dir: Path,
    stdout: str,
    stderr: str,
) -> tuple[Path, Path]:
    stdout_log_path = artifact_dir / "runner_stdout.log"
    stderr_log_path = artifact_dir / "runner_stderr.log"
    stdout_log_path.write_text(stdout or "", encoding="utf-8")
    stderr_log_path.write_text(stderr or "", encoding="utf-8")
    return stdout_log_path, stderr_log_path


def _derive_mechanism_type_from_cad_parameters(
    cad_parameters: dict[str, dict[str, float | str]],
) -> str:
    mechanism_payload = cad_parameters.get("mechanism")
    if isinstance(mechanism_payload, dict):
        explicit = str(mechanism_payload.get("mechanism_type", "")).strip()
        if explicit:
            return explicit
    if {
        "crank_disk",
        "connecting_rod",
        "slider_block",
        "driver_gear",
        "idler_gear",
        "output_gear",
    }.issubset(cad_parameters):
        return "slider_crank_with_gear_train"
    if {"driver_gear", "idler_gear", "output_gear"}.issubset(cad_parameters):
        return "gear_train"
    if {"crank_disk", "connecting_rod", "slider_block"}.issubset(cad_parameters):
        return "slider_crank"
    return "torsion_rig"


def _build_runner_argument_overrides(
    output_paths: dict[str, Path | list[Path]],
    cad_parameters: dict[str, dict[str, float | str]],
) -> dict[str, object]:
    mechanism_type = _derive_mechanism_type_from_cad_parameters(cad_parameters)
    arguments: dict[str, object] = {
        "mechanism_type": mechanism_type,
        "output": str(output_paths["shaft"]),
        "assembly_output": str(output_paths["assembly"]),
        "step_output": str(output_paths["step"]),
    }
    assembly = cad_parameters["assembly"]
    if mechanism_type == "slider_crank_with_gear_train":
        crank = cad_parameters["crank_disk"]
        rod = cad_parameters["connecting_rod"]
        slider = cad_parameters["slider_block"]
        driver_gear = cad_parameters["driver_gear"]
        idler_gear = cad_parameters["idler_gear"]
        output_gear = cad_parameters["output_gear"]
        arguments.update(
            {
                "rod_output": str(output_paths["clamp"]),
                "slider_output": str(output_paths["slider"]),
                "driver_output": str(output_paths["driver_gear"]),
                "idler_output": str(output_paths["idler_gear"]),
                "driven_output": str(output_paths["output_gear"]),
                "crank_radius_mm": float(crank["crank_radius_mm"]),
                "crank_thickness_mm": float(crank["crank_thickness_mm"]),
                "bore_diameter_mm": float(crank["bore_diameter_mm"]),
                "pin_diameter_mm": float(crank["pin_diameter_mm"]),
                "rod_length_mm": float(rod["rod_length_mm"]),
                "rod_width_mm": float(rod["rod_width_mm"]),
                "rod_thickness_mm": float(rod["rod_thickness_mm"]),
                "big_end_diameter_mm": float(rod["big_end_diameter_mm"]),
                "small_end_diameter_mm": float(rod["small_end_diameter_mm"]),
                "slider_length_mm": float(slider["slider_length_mm"]),
                "slider_width_mm": float(slider["slider_width_mm"]),
                "slider_thickness_mm": float(slider["slider_thickness_mm"]),
                "slider_hole_diameter_mm": float(slider["pin_hole_diameter_mm"]),
                "driver_pitch_diameter_mm": float(driver_gear["pitch_diameter_mm"]),
                "driver_thickness_mm": float(driver_gear["thickness_mm"]),
                "driver_bore_diameter_mm": float(driver_gear["bore_diameter_mm"]),
                "driver_tooth_count": float(driver_gear["tooth_count"]),
                "idler_pitch_diameter_mm": float(idler_gear["pitch_diameter_mm"]),
                "idler_thickness_mm": float(idler_gear["thickness_mm"]),
                "idler_bore_diameter_mm": float(idler_gear["bore_diameter_mm"]),
                "idler_tooth_count": float(idler_gear["tooth_count"]),
                "driven_pitch_diameter_mm": float(output_gear["pitch_diameter_mm"]),
                "driven_thickness_mm": float(output_gear["thickness_mm"]),
                "driven_bore_diameter_mm": float(output_gear["bore_diameter_mm"]),
                "driven_tooth_count": float(output_gear["tooth_count"]),
                "driver_idler_center_distance_mm": float(
                    assembly["driver_to_idler_center_distance_mm"]
                ),
                "idler_driven_center_distance_mm": float(
                    assembly["idler_to_output_center_distance_mm"]
                ),
                "mate_strategy": str(assembly["mate_strategy"]),
            }
        )
        return arguments
    if mechanism_type == "gear_train":
        driver_gear = cad_parameters["driver_gear"]
        idler_gear = cad_parameters["idler_gear"]
        output_gear = cad_parameters["output_gear"]
        arguments.update(
            {
                "idler_output": str(output_paths["clamp"]),
                "driven_output": str(output_paths["output_gear"]),
                "driver_pitch_diameter_mm": float(driver_gear["pitch_diameter_mm"]),
                "driver_thickness_mm": float(driver_gear["thickness_mm"]),
                "driver_bore_diameter_mm": float(driver_gear["bore_diameter_mm"]),
                "driver_tooth_count": float(driver_gear["tooth_count"]),
                "idler_pitch_diameter_mm": float(idler_gear["pitch_diameter_mm"]),
                "idler_thickness_mm": float(idler_gear["thickness_mm"]),
                "idler_bore_diameter_mm": float(idler_gear["bore_diameter_mm"]),
                "idler_tooth_count": float(idler_gear["tooth_count"]),
                "driven_pitch_diameter_mm": float(output_gear["pitch_diameter_mm"]),
                "driven_thickness_mm": float(output_gear["thickness_mm"]),
                "driven_bore_diameter_mm": float(output_gear["bore_diameter_mm"]),
                "driven_tooth_count": float(output_gear["tooth_count"]),
                "driver_idler_center_distance_mm": float(
                    assembly["driver_to_idler_center_distance_mm"]
                ),
                "idler_driven_center_distance_mm": float(
                    assembly["idler_to_output_center_distance_mm"]
                ),
                "mate_strategy": str(assembly["mate_strategy"]),
            }
        )
        return arguments
    if mechanism_type == "slider_crank":
        crank = cad_parameters["crank_disk"]
        rod = cad_parameters["connecting_rod"]
        slider = cad_parameters["slider_block"]
        arguments.update(
            {
                "rod_output": str(output_paths["clamp"]),
                "slider_output": str(output_paths["slider"]),
                "crank_radius_mm": float(crank["crank_radius_mm"]),
                "crank_thickness_mm": float(crank["crank_thickness_mm"]),
                "bore_diameter_mm": float(crank["bore_diameter_mm"]),
                "pin_diameter_mm": float(crank["pin_diameter_mm"]),
                "rod_length_mm": float(rod["rod_length_mm"]),
                "rod_width_mm": float(rod["rod_width_mm"]),
                "rod_thickness_mm": float(rod["rod_thickness_mm"]),
                "big_end_diameter_mm": float(rod["big_end_diameter_mm"]),
                "small_end_diameter_mm": float(rod["small_end_diameter_mm"]),
                "slider_length_mm": float(slider["slider_length_mm"]),
                "slider_width_mm": float(slider["slider_width_mm"]),
                "slider_thickness_mm": float(slider["slider_thickness_mm"]),
                "slider_hole_diameter_mm": float(slider["pin_hole_diameter_mm"]),
                "mate_strategy": str(assembly["mate_strategy"]),
            }
        )
        return arguments

    shaft = cad_parameters["shaft"]
    clamp = cad_parameters["clamp_jaw"]
    arguments.update(
        {
            "clamp_output": str(output_paths["clamp"]),
            "length_mm": float(shaft["shaft_length_mm"]),
            "diameter_mm": float(shaft["shaft_diameter_mm"]),
            "jaw_length_mm": float(clamp["jaw_length_mm"]),
            "jaw_width_mm": float(clamp["jaw_width_mm"]),
            "jaw_thickness_mm": float(clamp["jaw_thickness_mm"]),
            "jaw_hole_diameter_mm": float(clamp["jaw_hole_diameter_mm"]),
            "mate_strategy": str(assembly["mate_strategy"]),
        }
    )
    return arguments


def _write_runner_input_payload(
    path: Path,
    output_paths: dict[str, Path | list[Path]],
    cad_parameters: dict[str, dict[str, float | str]],
) -> None:
    mechanism_type = _derive_mechanism_type_from_cad_parameters(cad_parameters)
    mate_plan = build_mate_plan(
        mechanism_type=mechanism_type,
        cad_parameters=cad_parameters,
    )
    payload = {
        "schema_version": RUNNER_INPUT_SCHEMA_VERSION,
        "mechanism_type": mechanism_type,
        "command_arguments": _build_runner_argument_overrides(
            output_paths=output_paths,
            cad_parameters=cad_parameters,
        ),
        "cad_parameters": cad_parameters,
        "mate_plan": mate_plan,
        "mate_plan_summary": build_mate_plan_summary(mate_plan),
    }
    temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    with temp_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=True)
    os.replace(temp_path, path)


@dataclass
class CadRunnerResult:
    success: bool
    shaft_path: Path | None
    clamp_path: Path | None
    assembly_path: Path | None
    step_path: Path | None
    manifest_path: Path | None
    backend: str
    metadata: dict[str, object]
    native_file_paths: list[Path] | None = None
    error: str = ""


class CadRunner(Protocol):
    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        ...


class CommandCadRunner:
    def __init__(self, command: str | None = None) -> None:
        self.command = command or os.environ.get("CAD_RUNNER_COMMAND", "").strip()
        self.base_dir = Path(__file__).resolve().parent.parent.parent

    def build_cad_package(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> CadRunnerResult:
        if not self.command:
            stdout_log_path, stderr_log_path = _write_runner_logs(
                artifact_dir,
                stdout="",
                stderr="No CAD runner configured. Set CAD_RUNNER_COMMAND or inject a CadRunner.\n",
            )
            return CadRunnerResult(
                success=False,
                shaft_path=None,
                clamp_path=None,
                assembly_path=None,
                step_path=None,
                manifest_path=None,
                backend="command_runner",
                metadata={
                    "stdout_log_path": stdout_log_path.name,
                    "stderr_log_path": stderr_log_path.name,
                },
                native_file_paths=None,
                error="No CAD runner configured. Set CAD_RUNNER_COMMAND or inject a CadRunner.",
            )

        output_paths = self._resolve_output_paths(artifact_dir, cad_parameters)
        native_file_paths = list(output_paths["native_files"])
        manifest_path = artifact_dir / "cad_manifest.json"
        runner_input_path = artifact_dir / "runner_input.json"
        _write_runner_input_payload(
            path=runner_input_path,
            output_paths=output_paths,
            cad_parameters=cad_parameters,
        )
        command = self._build_command(
            output_paths=output_paths,
            cad_parameters=cad_parameters,
            runner_input_path=runner_input_path,
        )

        try:
            completed = subprocess.run(
                command,
                cwd=self.base_dir,
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:
            stdout_log_path, stderr_log_path = _write_runner_logs(
                artifact_dir,
                stdout="",
                stderr=f"CAD runner launch failed: {exc}\n",
            )
            return CadRunnerResult(
                success=False,
                shaft_path=None,
                clamp_path=None,
                assembly_path=None,
                step_path=None,
                manifest_path=None,
                backend="command_runner",
                metadata={
                    "stdout_log_path": stdout_log_path.name,
                    "stderr_log_path": stderr_log_path.name,
                },
                native_file_paths=None,
                error=f"CAD runner launch failed: {exc}",
            )

        stdout_log_path, stderr_log_path = _write_runner_logs(
            artifact_dir,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
        self._inject_log_paths(
            manifest_path=manifest_path,
            stdout_log_name=stdout_log_path.name,
            stderr_log_name=stderr_log_path.name,
        )

        metadata = {
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "returncode": completed.returncode,
            "stdout_log_path": stdout_log_path.name,
            "stderr_log_path": stderr_log_path.name,
            "runner_input_path": runner_input_path.name,
        }
        if completed.returncode != 0:
            return CadRunnerResult(
                success=False,
                shaft_path=output_paths["shaft"] if output_paths["shaft"].exists() else None,
                clamp_path=output_paths["clamp"] if output_paths["clamp"].exists() else None,
                assembly_path=output_paths["assembly"]
                if output_paths["assembly"].exists()
                else None,
                step_path=output_paths["step"] if output_paths["step"].exists() else None,
                manifest_path=manifest_path if manifest_path.exists() else None,
                backend="command_runner",
                metadata=metadata,
                native_file_paths=[
                    path for path in native_file_paths if path.exists()
                ] or None,
                error="CAD runner returned a non-zero exit code.",
            )

        missing_files = [
            path.name
            for path in (*native_file_paths, output_paths["step"])
            if not path.exists()
        ]
        if missing_files:
            return CadRunnerResult(
                success=False,
                shaft_path=output_paths["shaft"] if output_paths["shaft"].exists() else None,
                clamp_path=output_paths["clamp"] if output_paths["clamp"].exists() else None,
                assembly_path=output_paths["assembly"]
                if output_paths["assembly"].exists()
                else None,
                step_path=output_paths["step"] if output_paths["step"].exists() else None,
                manifest_path=manifest_path if manifest_path.exists() else None,
                backend="command_runner",
                metadata=metadata,
                native_file_paths=[
                    path for path in native_file_paths if path.exists()
                ] or None,
                error=(
                    "CAD runner finished but did not create the expected CAD files: "
                    + ", ".join(missing_files)
                    + "."
                ),
            )

        if not manifest_path.exists():
            return CadRunnerResult(
                success=False,
                shaft_path=output_paths["shaft"],
                clamp_path=output_paths["clamp"],
                assembly_path=output_paths["assembly"],
                step_path=output_paths["step"],
                manifest_path=None,
                backend="command_runner",
                metadata=metadata,
                native_file_paths=native_file_paths,
                error="CAD runner finished but did not create cad_manifest.json.",
            )

        return CadRunnerResult(
            success=True,
            shaft_path=output_paths["shaft"],
            clamp_path=output_paths["clamp"],
            assembly_path=output_paths["assembly"],
            step_path=output_paths["step"],
            manifest_path=manifest_path,
            backend="command_runner",
            metadata=metadata,
            native_file_paths=native_file_paths,
        )

    def _resolve_output_paths(
        self,
        artifact_dir: Path,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> dict[str, Path | list[Path]]:
        mechanism_type = self._mechanism_type(cad_parameters)
        assembly_name = str(cad_parameters["assembly"]["assembly_name"]).strip()
        if mechanism_type == "slider_crank_with_gear_train":
            crank_name = str(cad_parameters["crank_disk"]["part_name"]).strip()
            rod_name = str(cad_parameters["connecting_rod"]["part_name"]).strip()
            slider_name = str(cad_parameters["slider_block"]["part_name"]).strip()
            driver_name = str(cad_parameters["driver_gear"]["part_name"]).strip()
            idler_name = str(cad_parameters["idler_gear"]["part_name"]).strip()
            output_name = str(cad_parameters["output_gear"]["part_name"]).strip()
            crank_path = artifact_dir / f"{crank_name}.sldprt"
            rod_path = artifact_dir / f"{rod_name}.sldprt"
            slider_path = artifact_dir / f"{slider_name}.sldprt"
            driver_path = artifact_dir / f"{driver_name}.sldprt"
            idler_path = artifact_dir / f"{idler_name}.sldprt"
            output_path = artifact_dir / f"{output_name}.sldprt"
            assembly_path = artifact_dir / f"{assembly_name}.sldasm"
            return {
                "shaft": crank_path,
                "clamp": rod_path,
                "slider": slider_path,
                "driver_gear": driver_path,
                "idler_gear": idler_path,
                "output_gear": output_path,
                "assembly": assembly_path,
                "step": artifact_dir / "assembly.step",
                "native_files": [
                    crank_path,
                    rod_path,
                    slider_path,
                    driver_path,
                    idler_path,
                    output_path,
                    assembly_path,
                ],
            }
        if mechanism_type == "gear_train":
            driver_name = str(cad_parameters["driver_gear"]["part_name"]).strip()
            idler_name = str(cad_parameters["idler_gear"]["part_name"]).strip()
            output_name = str(cad_parameters["output_gear"]["part_name"]).strip()
            driver_path = artifact_dir / f"{driver_name}.sldprt"
            idler_path = artifact_dir / f"{idler_name}.sldprt"
            output_path = artifact_dir / f"{output_name}.sldprt"
            assembly_path = artifact_dir / f"{assembly_name}.sldasm"
            return {
                "shaft": driver_path,
                "clamp": idler_path,
                "output_gear": output_path,
                "assembly": assembly_path,
                "step": artifact_dir / "assembly.step",
                "native_files": [
                    driver_path,
                    idler_path,
                    output_path,
                    assembly_path,
                ],
            }
        if mechanism_type == "slider_crank":
            crank_name = str(cad_parameters["crank_disk"]["part_name"]).strip()
            rod_name = str(cad_parameters["connecting_rod"]["part_name"]).strip()
            slider_name = str(cad_parameters["slider_block"]["part_name"]).strip()
            crank_path = artifact_dir / f"{crank_name}.sldprt"
            rod_path = artifact_dir / f"{rod_name}.sldprt"
            slider_path = artifact_dir / f"{slider_name}.sldprt"
            assembly_path = artifact_dir / f"{assembly_name}.sldasm"
            return {
                "shaft": crank_path,
                "clamp": rod_path,
                "slider": slider_path,
                "assembly": assembly_path,
                "step": artifact_dir / "assembly.step",
                "native_files": [
                    crank_path,
                    rod_path,
                    slider_path,
                    assembly_path,
                ],
            }
        shaft_name = str(cad_parameters["shaft"]["part_name"]).strip()
        clamp_name = str(cad_parameters["clamp_jaw"]["part_name"]).strip()
        assembly_path = artifact_dir / f"{assembly_name}.sldasm"
        return {
            "shaft": artifact_dir / f"{shaft_name}.sldprt",
            "clamp": artifact_dir / f"{clamp_name}.sldprt",
            "assembly": assembly_path,
            "step": artifact_dir / "assembly.step",
            "native_files": [
                artifact_dir / f"{shaft_name}.sldprt",
                artifact_dir / f"{clamp_name}.sldprt",
                assembly_path,
            ],
        }

    def _build_command(
        self,
        output_paths: dict[str, Path | list[Path]],
        cad_parameters: dict[str, dict[str, float | str]],
        runner_input_path: Path,
    ) -> list[str]:
        command = shlex.split(self.command, posix=False)
        argument_overrides = _build_runner_argument_overrides(
            output_paths=output_paths,
            cad_parameters=cad_parameters,
        )
        arguments: list[str] = []
        for key, value in argument_overrides.items():
            option_name = "--" + str(key).replace("_", "-")
            arguments.extend([option_name, str(value)])
        arguments.extend(["--input-json", str(runner_input_path)])
        return command + arguments

    def _mechanism_type(
        self,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> str:
        mechanism_payload = cad_parameters.get("mechanism")
        if isinstance(mechanism_payload, dict):
            explicit = str(mechanism_payload.get("mechanism_type", "")).strip()
            if explicit:
                return explicit
        if {
            "crank_disk",
            "connecting_rod",
            "slider_block",
            "driver_gear",
            "idler_gear",
            "output_gear",
        }.issubset(cad_parameters):
            return "slider_crank_with_gear_train"
        if {"driver_gear", "idler_gear", "output_gear"}.issubset(cad_parameters):
            return "gear_train"
        if {"crank_disk", "connecting_rod", "slider_block"}.issubset(cad_parameters):
            return "slider_crank"
        return "torsion_rig"

    def _inject_log_paths(
        self,
        manifest_path: Path,
        stdout_log_name: str,
        stderr_log_name: str,
    ) -> None:
        if not manifest_path.exists():
            return
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return
        manifest["stdout_log"] = stdout_log_name
        manifest["stderr_log"] = stderr_log_name
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


@dataclass
class CadExecutorResult:
    success: bool
    shaft_path: Path | None
    clamp_path: Path | None
    assembly_path: Path | None
    step_path: Path | None
    manifest_path: Path | None
    bom_path: Path | None
    package_summary_path: Path | None
    native_file_paths: list[Path] | None = None
    release_readiness: str | None = None
    error: str = ""


class CadExecutorWorker:
    def __init__(
        self,
        runner: CadRunner | None = None,
        generator_registry: GeneratorRegistry | None = None,
    ) -> None:
        self.runner = runner or CommandCadRunner()
        self.generator_registry = generator_registry or GeneratorRegistry()

    def run(self, artifact_dir: Path) -> CadExecutorResult:
        spec_path = artifact_dir / "spec.json"
        report_path = artifact_dir / "check_report.json"

        if not spec_path.exists():
            return self._failure("cad_executor could not find spec.json.")
        if not report_path.exists():
            return self._failure("cad_executor could not find check_report.json.")

        try:
            spec = json.loads(spec_path.read_text(encoding="utf-8"))
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return self._failure("cad_executor could not parse input artifacts.")

        if report.get("status") != "SAFE":
            return self._failure(
                "cad_executor requires a SAFE check_report before execution."
            )

        try:
            generation_plan = self.generator_registry.resolve(spec)
        except ValueError as exc:
            return self._failure(str(exc))

        cad_parameters = self._normalize_cad_parameters(generation_plan.cad_parameters)
        if cad_parameters is None:
            return self._failure(
                "cad_executor requires valid cad_parameters in spec.json."
            )
        runner_input_path = artifact_dir / "runner_input.json"

        runner_result = self.runner.build_cad_package(
            artifact_dir=artifact_dir,
            cad_parameters=cad_parameters,
        )
        native_file_paths = self._resolve_native_file_paths(runner_result)
        if (
            not runner_result.success
            or runner_result.shaft_path is None
            or runner_result.clamp_path is None
            or runner_result.assembly_path is None
            or runner_result.step_path is None
            or runner_result.manifest_path is None
            or not native_file_paths
        ):
            derived_error = runner_result.error or self._derive_runner_failure(
                runner_result
            )
            return self._failure(
                self._append_log_paths(derived_error, runner_result.metadata)
            )

        try:
            manifest = json.loads(runner_result.manifest_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return self._failure(
                self._append_log_paths(
                    "cad_executor could not parse cad_manifest.json.",
                    runner_result.metadata,
                )
            )

        generated_paths = {
            "shaft": runner_result.shaft_path,
            "clamp": runner_result.clamp_path,
            "assembly": runner_result.assembly_path,
            "step": runner_result.step_path,
            "manifest": runner_result.manifest_path,
            "native_files": native_file_paths,
        }
        if not runner_input_path.exists():
            runner_input_output_paths = CommandCadRunner(command="")._resolve_output_paths(
                artifact_dir,
                cad_parameters,
            )
            _write_runner_input_payload(
                path=runner_input_path,
                output_paths=runner_input_output_paths,
                cad_parameters=cad_parameters,
            )

        generated_paths["runner_input"] = runner_input_path
        if not self.validate_manifest(
            manifest=manifest,
            generated_paths=generated_paths,
            cad_parameters=cad_parameters,
        ):
            return self._failure(
                self._append_log_paths(
                    "cad_executor produced an invalid cad_manifest.json.",
                    runner_result.metadata,
                )
            )

        bom_path = artifact_dir / "bom.csv"
        package_summary_path = artifact_dir / "package_summary.json"

        self._write_bom_csv(
            path=bom_path,
            cad_parameters=cad_parameters,
            generated_paths=generated_paths,
        )
        if not self.validate_bom(
            path=bom_path,
            cad_parameters=cad_parameters,
            generated_paths=generated_paths,
        ):
            return self._failure("cad_executor produced an invalid bom.csv.")

        self._write_package_summary_compat(
            path=package_summary_path,
            manifest=manifest,
            report=report,
            generated_paths=generated_paths,
            bom_path=bom_path,
            generation_plan=generation_plan,
        )
        if not self.validate_package_summary(
            path=package_summary_path,
            manifest=manifest,
            report=report,
            generated_paths=generated_paths,
            bom_path=bom_path,
            generation_plan=generation_plan,
        ):
            return self._failure("cad_executor produced an invalid package_summary.json.")

        return CadExecutorResult(
            success=True,
            shaft_path=runner_result.shaft_path,
            clamp_path=runner_result.clamp_path,
            assembly_path=runner_result.assembly_path,
            step_path=runner_result.step_path,
            manifest_path=runner_result.manifest_path,
            bom_path=bom_path,
            package_summary_path=package_summary_path,
            native_file_paths=native_file_paths,
            release_readiness=self._derive_release_readiness(manifest),
        )

    def validate_manifest(
        self,
        manifest: dict[str, object],
        generated_paths: dict[str, object],
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> bool:
        required_keys = {
            "runner_name",
            "backend_type",
            "created_at",
            "status",
            "generated_files",
            "shaft_file",
            "clamp_file",
            "assembly_file",
            "parameters_used",
            "mate_attempted",
            "mate_succeeded",
            "mate_count",
            "assembly_status",
            "floating_components_detected",
            "post_mate_verification_run",
            "floating_component_details",
            "underconstrained_component_hints",
            "mate_attempt_summary",
            "mate_failure_summary",
            "repair_attempted",
            "repair_succeeded",
            "pdf_export_attempted",
            "pdf_export_succeeded",
            "pdf_files",
            "pdf_export_status",
            "pdf_export_warnings",
            "pdf_limitations",
            "pdf_runtime_notes",
            "post_mate_validation_status",
            "release_readiness",
            "release_blockers",
            "warnings",
            "warning_severity_summary",
            "failed_mate_details",
            "floating_component_hints",
            "stdout_log",
            "stderr_log",
        }
        if not required_keys.issubset(manifest):
            return False
        if manifest["status"] != "SUCCESS":
            return False
        if str(manifest["assembly_status"]).strip() not in {
            "full_basic_mate",
            "partial_alignment_only",
            "mate_attempt_failed",
        }:
            return False
        if not str(manifest["runner_name"]).strip():
            return False
        if not str(manifest["backend_type"]).strip():
            return False
        if not isinstance(manifest["mate_attempted"], bool):
            return False
        if not isinstance(manifest["mate_succeeded"], bool):
            return False
        if not isinstance(manifest["mate_count"], int):
            return False
        if manifest["mate_count"] < 0:
            return False
        floating_components_detected = self._normalize_count_value(
            manifest["floating_components_detected"]
        )
        if floating_components_detected is None:
            return False
        if not isinstance(manifest["post_mate_verification_run"], bool):
            return False
        if not isinstance(manifest["repair_attempted"], bool):
            return False
        if not isinstance(manifest["repair_succeeded"], bool):
            return False
        if not isinstance(manifest["pdf_export_attempted"], bool):
            return False
        if not isinstance(manifest["pdf_export_succeeded"], bool):
            return False
        post_mate_validation_status = self._normalize_post_mate_validation_status(
            manifest["post_mate_validation_status"]
        )
        if post_mate_validation_status is None:
            return False
        manifest_release_readiness = str(manifest["release_readiness"]).strip()
        if manifest_release_readiness not in {
            "release_ready",
            "review_only",
            "not_release_ready",
        }:
            return False
        warnings = self._normalize_warnings(
            manifest["warnings"],
            default_source=str(manifest["runner_name"]).strip() or "cad_runner",
        )
        if warnings is None:
            return False
        if not isinstance(manifest["generated_files"], list):
            return False
        if not isinstance(manifest["parameters_used"], dict):
            return False
        failed_mate_details = self._normalize_failed_mate_details(
            manifest["failed_mate_details"]
        )
        if failed_mate_details is None:
            return False
        floating_component_details = self._normalize_floating_component_details(
            manifest["floating_component_details"]
        )
        if floating_component_details is None:
            return False
        floating_component_hints = self._normalize_string_list(
            manifest["floating_component_hints"]
        )
        if floating_component_hints is None:
            return False
        underconstrained_component_hints = self._normalize_hints_list(
            manifest["underconstrained_component_hints"]
        )
        if underconstrained_component_hints is None:
            return False
        mate_attempt_summary = self._normalize_mate_attempt_summary(
            manifest["mate_attempt_summary"]
        )
        if mate_attempt_summary is None:
            return False
        mate_failure_summary = self._normalize_mate_failure_summary(
            manifest["mate_failure_summary"]
        )
        if mate_failure_summary is None:
            return False
        pdf_files = self._normalize_optional_file_list(manifest["pdf_files"])
        if pdf_files is None:
            return False
        pdf_export_warnings = self._normalize_warnings(
            manifest["pdf_export_warnings"],
            default_source=str(manifest["runner_name"]).strip() or "cad_runner",
        )
        if pdf_export_warnings is None:
            return False
        pdf_limitations = self._normalize_string_list(manifest["pdf_limitations"])
        if pdf_limitations is None:
            return False
        pdf_runtime_notes = self._normalize_string_list(manifest["pdf_runtime_notes"])
        if pdf_runtime_notes is None:
            return False
        pdf_export_status = str(manifest["pdf_export_status"]).strip()
        if pdf_export_status not in {
            "full_pdf_package",
            "partial_pdf_package",
            "pdf_export_failed",
            "pdf_export_not_available",
        }:
            return False
        release_blockers = self._normalize_string_list(manifest["release_blockers"])
        if release_blockers is None:
            return False
        warning_severity_summary = self._summarize_warning_severity(warnings)
        if not self._warning_severity_summary_matches(
            manifest["warning_severity_summary"],
            warning_severity_summary,
        ):
            return False
        if not manifest["mate_attempted"]:
            return False
        expected_release_blockers = self._build_release_blockers(
            assembly_status=str(manifest["assembly_status"]).strip(),
            post_mate_validation_status=post_mate_validation_status,
            warning_severity_summary=warning_severity_summary,
            floating_components_detected=floating_components_detected,
            repair_attempted=bool(manifest["repair_attempted"]),
            repair_succeeded=bool(manifest["repair_succeeded"]),
        )
        expected_release_readiness = self._classify_release_readiness(
            assembly_status=str(manifest["assembly_status"]).strip(),
            post_mate_validation_status=post_mate_validation_status,
            warning_severity_summary=warning_severity_summary,
            release_blockers=expected_release_blockers,
        )
        if release_blockers != expected_release_blockers:
            return False
        if manifest_release_readiness != expected_release_readiness:
            return False
        if manifest["assembly_status"] == "full_basic_mate":
            if (
                not manifest["mate_succeeded"]
                or manifest["mate_count"] < 2
                or floating_components_detected > 0
                or post_mate_validation_status != "passed"
                or manifest["release_readiness"] == "review_only"
            ):
                return False
        if manifest["assembly_status"] == "partial_alignment_only":
            if (
                manifest["release_readiness"] != "review_only"
                or post_mate_validation_status != "warning"
                or not release_blockers
            ):
                return False
        if manifest["assembly_status"] == "mate_attempt_failed":
            if (
                manifest["mate_succeeded"]
                or manifest["mate_count"] != 0
                or floating_components_detected <= 0
                or post_mate_validation_status != "failed"
                or manifest["release_readiness"] != "not_release_ready"
                or not release_blockers
                or not failed_mate_details
            ):
                return False
        if floating_components_detected > 0 and not floating_component_details:
            return False
        if bool(manifest["repair_succeeded"]) and not bool(manifest["repair_attempted"]):
            return False
        if bool(manifest["pdf_export_succeeded"]) and not bool(manifest["pdf_export_attempted"]):
            return False
        if bool(manifest["pdf_export_succeeded"]) and not pdf_files:
            return False
        if pdf_export_status == "full_pdf_package" and not bool(manifest["pdf_export_succeeded"]):
            return False
        if pdf_export_status == "partial_pdf_package" and (
            bool(manifest["pdf_export_succeeded"]) or not pdf_files
        ):
            return False
        if pdf_export_status == "pdf_export_failed" and bool(manifest["pdf_export_succeeded"]):
            return False
        if pdf_export_status == "pdf_export_not_available" and pdf_files:
            return False
        if pdf_export_status == "pdf_export_not_available" and bool(manifest["pdf_export_attempted"]):
            return False
        if pdf_export_status in {"pdf_export_not_available", "pdf_export_failed"} and not pdf_limitations:
            return False
        if not pdf_runtime_notes:
            return False
        expected_attempted = (
            self._expected_mate_attempt_count(cad_parameters)
            if manifest["mate_attempted"]
            else 0
        )
        if mate_attempt_summary["attempted"] != expected_attempted:
            return False
        if mate_attempt_summary["succeeded"] != int(manifest["mate_count"]):
            return False
        if mate_attempt_summary["failed"] != len(mate_failure_summary):
            return False

        expected_files = {
            "shaft_file": generated_paths["shaft"].name,
            "clamp_file": generated_paths["clamp"].name,
            "assembly_file": generated_paths["assembly"].name,
        }
        for key, expected_name in expected_files.items():
            if str(manifest[key]).lower() != expected_name.lower():
                return False

        generated_files = {str(name).lower() for name in manifest["generated_files"]}
        expected_generated_files = {
            path.name.lower()
            for path in self._generated_native_paths(generated_paths)
        }
        if expected_generated_files != generated_files:
            return False

        if not self._parameters_match(manifest["parameters_used"], cad_parameters):
            return False

        stdout_log = str(manifest["stdout_log"]).strip()
        stderr_log = str(manifest["stderr_log"]).strip()
        if not stdout_log or not stderr_log:
            return False

        artifact_dir = generated_paths["manifest"].parent
        if not (artifact_dir / stdout_log).exists():
            return False
        if not (artifact_dir / stderr_log).exists():
            return False
        for pdf_file in pdf_files:
            if not (artifact_dir / pdf_file).exists():
                return False
        if not all(path.exists() for path in self._generated_native_paths(generated_paths)):
            return False
        return all(
            path.exists()
            for path in (
                generated_paths["shaft"],
                generated_paths["clamp"],
                generated_paths["assembly"],
                generated_paths["step"],
                generated_paths["manifest"],
            )
        )

    def _bom_fieldnames(self) -> list[str]:
        return [
            "part_name",
            "file_name",
            "quantity",
            "type",
            "material",
            "classification",
            "revision",
            "source",
            "generated_by",
            "notes",
        ]

    def _build_bom_rows(
        self,
        cad_parameters: dict[str, dict[str, float | str]],
        generated_paths: dict[str, object],
    ) -> list[dict[str, str]]:
        unknown_note = (
            "Material and revision remain unknown because no authoritative BOM metadata "
            "source was provided in the current workflow."
        )
        mechanism_type = self._mechanism_type(cad_parameters)
        rows: list[dict[str, str]]
        if mechanism_type == "slider_crank_with_gear_train":
            slider_path = self._find_native_path(generated_paths, "slider_block")
            driver_gear_path = self._find_native_path(generated_paths, "driver_gear")
            idler_gear_path = self._find_native_path(generated_paths, "idler_gear")
            output_gear_path = self._find_native_path(generated_paths, "output_gear")
            if slider_path is None:
                slider_path = generated_paths["clamp"]
            if driver_gear_path is None:
                driver_gear_path = generated_paths["shaft"]
            if idler_gear_path is None:
                idler_gear_path = generated_paths["clamp"]
            if output_gear_path is None:
                output_gear_path = generated_paths["clamp"]
            rows = [
                {
                    "part_name": str(cad_parameters["crank_disk"]["part_name"]),
                    "file_name": generated_paths["shaft"].name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "crank_disk_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["connecting_rod"]["part_name"]),
                    "file_name": generated_paths["clamp"].name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "connecting_rod_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["slider_block"]["part_name"]),
                    "file_name": slider_path.name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "slider_block_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["driver_gear"]["part_name"]),
                    "file_name": driver_gear_path.name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "driver_gear_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["idler_gear"]["part_name"]),
                    "file_name": idler_gear_path.name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "idler_gear_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["output_gear"]["part_name"]),
                    "file_name": output_gear_path.name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "output_gear_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
            ]
        elif mechanism_type == "gear_train":
            output_gear_path = self._find_native_path(generated_paths, "output_gear")
            if output_gear_path is None:
                output_gear_path = generated_paths["clamp"]
            rows = [
                {
                    "part_name": str(cad_parameters["driver_gear"]["part_name"]),
                    "file_name": generated_paths["shaft"].name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "driver_gear_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["idler_gear"]["part_name"]),
                    "file_name": generated_paths["clamp"].name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "idler_gear_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["output_gear"]["part_name"]),
                    "file_name": output_gear_path.name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "output_gear_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
            ]
        elif mechanism_type == "slider_crank":
            slider_path = self._find_native_path(generated_paths, "slider_block")
            if slider_path is None:
                slider_path = generated_paths["clamp"]
            rows = [
                {
                    "part_name": str(cad_parameters["crank_disk"]["part_name"]),
                    "file_name": generated_paths["shaft"].name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "crank_disk_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["connecting_rod"]["part_name"]),
                    "file_name": generated_paths["clamp"].name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "connecting_rod_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["slider_block"]["part_name"]),
                    "file_name": slider_path.name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "slider_block_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
            ]
        else:
            rows = [
                {
                    "part_name": str(cad_parameters["shaft"]["part_name"]),
                    "file_name": generated_paths["shaft"].name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "torsion_shaft_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
                {
                    "part_name": str(cad_parameters["clamp_jaw"]["part_name"]),
                    "file_name": generated_paths["clamp"].name,
                    "quantity": "1",
                    "type": "part",
                    "material": "unknown",
                    "classification": "clamp_component_part",
                    "revision": "unknown",
                    "source": "cad_parameters",
                    "generated_by": "cad_executor_worker",
                    "notes": unknown_note,
                },
            ]
        rows.append(
            {
                "part_name": str(cad_parameters["assembly"]["assembly_name"]),
                "file_name": generated_paths["assembly"].name,
                "quantity": "1",
                "type": "assembly",
                "material": "not_available",
                "classification": "mechanical_assembly",
                "revision": "unknown",
                "source": "cad_executor_worker",
                "generated_by": "cad_executor_worker",
                "notes": (
                    "Assembly row summarizes the generated review package assembly; "
                    "material metadata is not tracked separately at this level."
                ),
            }
        )
        return rows

    def _read_bom_rows(
        self,
        path: Path,
    ) -> tuple[list[str], list[dict[str, str]]] | None:
        if not path.exists():
            return None
        try:
            with path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)
                fieldnames = list(reader.fieldnames or [])
        except OSError:
            return None
        return fieldnames, rows

    def _derive_bom_metadata(
        self,
        rows: list[dict[str, str]],
        fieldnames: list[str],
        bom_name: str,
    ) -> tuple[dict[str, object], list[str], list[dict[str, object]]]:
        missing_bom_metadata: list[dict[str, object]] = []
        for row in rows:
            missing_fields: list[str] = []
            for field_name in ("material", "revision"):
                value = str(row.get(field_name, "")).strip().lower()
                if value in {"", "unknown", "not_available", "n/a"}:
                    missing_fields.append(field_name)
            if missing_fields:
                missing_bom_metadata.append(
                    {
                        "part_name": str(row.get("part_name", "")).strip(),
                        "file_name": str(row.get("file_name", "")).strip(),
                        "missing_fields": missing_fields,
                    }
                )

        bom_quality_notes: list[str] = []
        if any(
            "material" in item["missing_fields"]
            for item in missing_bom_metadata
            if isinstance(item, dict)
        ):
            bom_quality_notes.append(
                "Material metadata remains unknown for one or more BOM rows because no authoritative material source is available."
            )
        if any(
            "revision" in item["missing_fields"]
            for item in missing_bom_metadata
            if isinstance(item, dict)
        ):
            bom_quality_notes.append(
                "Revision metadata remains unknown for one or more BOM rows because no revision control source is connected yet."
            )
        bom_summary = {
            "bom_path": bom_name,
            "row_count": len(rows),
            "fields_present": list(fieldnames),
            "part_row_count": sum(1 for row in rows if str(row.get("type", "")).strip() == "part"),
            "assembly_row_count": sum(
                1 for row in rows if str(row.get("type", "")).strip() == "assembly"
            ),
            "missing_metadata_row_count": len(missing_bom_metadata),
        }
        return bom_summary, bom_quality_notes, missing_bom_metadata

    def validate_bom(
        self,
        path: Path,
        cad_parameters: dict[str, dict[str, float | str]],
        generated_paths: dict[str, object],
    ) -> bool:
        bom_payload = self._read_bom_rows(path)
        if bom_payload is None:
            return False
        fieldnames, rows = bom_payload
        expected_fields = self._bom_fieldnames()
        if not rows:
            return False
        if fieldnames != expected_fields:
            return False

        expected_rows = {
            tuple(row[field] for field in expected_fields)
            for row in self._build_bom_rows(cad_parameters, generated_paths)
        }
        actual_rows = {
            tuple(str(row.get(field, "")) for field in expected_fields)
            for row in rows
        }
        if not expected_rows.issubset(actual_rows):
            return False

        for row in rows:
            if str(row.get("quantity", "")).strip() != "1":
                return False
            if str(row.get("type", "")).strip() not in {"part", "assembly"}:
                return False
            if not str(row.get("source", "")).strip():
                return False
            if not str(row.get("generated_by", "")).strip():
                return False

        return True

    def _expected_mate_attempt_count(
        self,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> int:
        mechanism_type = self._mechanism_type(cad_parameters)
        if mechanism_type == "slider_crank_with_gear_train":
            return 6
        return 2

    def _build_pdf_export_summary(
        self,
        manifest: dict[str, object],
        generation_plan: GenerationPlan | None = None,
    ) -> dict[str, object]:
        pdf_files = self._normalize_optional_file_list(manifest.get("pdf_files", [])) or []
        expected_files = ["assembly_review.pdf", "shaft_review.pdf", "clamp_review.pdf"]
        if generation_plan is not None and generation_plan.mechanism_type == "slider_crank_with_gear_train":
            expected_files = [
                "assembly_review.pdf",
                "crank_review.pdf",
                "rod_review.pdf",
                "slider_review.pdf",
                "driver_gear_review.pdf",
                "idler_gear_review.pdf",
                "output_gear_review.pdf",
            ]
        elif generation_plan is not None and generation_plan.mechanism_type == "gear_train":
            expected_files = [
                "assembly_review.pdf",
                "driver_gear_review.pdf",
                "idler_gear_review.pdf",
                "output_gear_review.pdf",
            ]
        elif generation_plan is not None and generation_plan.mechanism_type == "slider_crank":
            expected_files = [
                "assembly_review.pdf",
                "crank_review.pdf",
                "rod_review.pdf",
                "slider_review.pdf",
            ]
        return {
            "attempted": bool(manifest.get("pdf_export_attempted", False)),
            "succeeded": bool(manifest.get("pdf_export_succeeded", False)),
            "status": str(
                manifest.get("pdf_export_status", "pdf_export_not_available")
            ),
            "expected_files": expected_files,
            "generated_files": pdf_files,
            "missing_files": [name for name in expected_files if name not in pdf_files],
        }

    def _build_pdf_quality_notes(
        self,
        pdf_export_status: str,
        pdf_export_warnings: list[dict[str, object]],
        pdf_limitations: list[str],
        pdf_runtime_notes: list[str],
    ) -> list[str]:
        notes: list[str] = []
        if pdf_export_status == "full_pdf_package":
            notes.append("A full PDF review package is available for operator-facing review.")
        elif pdf_export_status == "partial_pdf_package":
            notes.append(
                "Only a partial PDF review package is available; use native CAD and STEP for the missing views."
            )
        elif pdf_export_status == "pdf_export_failed":
            notes.append(
                "PDF export was attempted but did not produce a complete review package."
            )
        else:
            notes.append(
                "PDF export is optional in the current policy and is not available in this environment."
            )
        for item in pdf_limitations:
            if item not in notes:
                notes.append(item)
        for warning in pdf_export_warnings:
            message = str(warning.get("message", "")).strip()
            if message and message not in notes:
                notes.append(message)
        for item in pdf_runtime_notes:
            if item not in notes:
                notes.append(item)
        return notes

    def validate_package_summary(
        self,
        path: Path,
        manifest: dict[str, object],
        report: dict[str, object],
        generated_paths: dict[str, object],
        bom_path: Path,
        generation_plan: GenerationPlan | None = None,
    ) -> bool:
        if not path.exists():
            return False
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return False

        bom_payload = self._read_bom_rows(bom_path)
        if bom_payload is None:
            return False
        bom_fieldnames, bom_rows = bom_payload
        expected_bom_summary, expected_bom_quality_notes, expected_missing_bom_metadata = (
            self._derive_bom_metadata(
                rows=bom_rows,
                fieldnames=bom_fieldnames,
                bom_name=bom_path.name,
            )
        )

        required_keys = {
            "generated_native_files",
            "native_cad_files",
            "exported_neutral_files",
            "neutral_review_files",
            "review_bundle_version",
            "runner_input_schema_version",
            "runner_input_file",
            "checker_status",
            "assembly_status",
            "mate_attempted",
            "mate_succeeded",
            "mate_count",
            "floating_components_detected",
            "post_mate_verification_run",
            "floating_component_details",
            "underconstrained_component_hints",
            "mate_attempt_summary",
            "mate_failure_summary",
            "repair_attempted",
            "repair_succeeded",
            "pdf_export_attempted",
            "pdf_export_succeeded",
            "pdf_files",
            "pdf_review_files",
            "pdf_export_status",
            "pdf_export_warnings",
            "pdf_limitations",
            "pdf_runtime_notes",
            "pdf_export_summary",
            "pdf_quality_notes",
            "post_mate_validation_status",
            "release_readiness",
            "warnings",
            "warning_severity_summary",
            "release_blockers",
            "failed_mate_details",
            "floating_component_hints",
            "mate_plan",
            "mate_plan_summary",
            "diagnostics_refs",
            "assembly_quality_summary",
            "engineering_summary",
            "release_governance_summary",
            "packet_files",
            "known_limitations",
            "timestamps",
            "bom_file",
            "bom_summary",
            "bom_row_count",
            "bom_fields_present",
            "bom_quality_notes",
            "missing_bom_metadata",
            "summary_format",
        }
        if not required_keys.issubset(payload):
            return False
        if payload["summary_format"] != "review_release_package_v1.8":
            return False
        if str(payload.get("review_bundle_version", "")).strip() != "1.8":
            return False
        expected_runner_input_schema_version = (
            generation_plan.runner_input_schema_version
            if generation_plan is not None
            else RUNNER_INPUT_SCHEMA_VERSION
        )
        if payload["runner_input_schema_version"] != expected_runner_input_schema_version:
            return False
        expected_runner_input_name = (
            generated_paths["runner_input"].name
            if isinstance(generated_paths.get("runner_input"), Path)
            else "runner_input.json"
        )
        if str(payload.get("runner_input_file", "")).strip() != expected_runner_input_name:
            return False
        manifest_warnings = self._normalize_warnings(
            manifest.get("warnings", []),
            default_source=str(manifest.get("runner_name", "cad_runner")).strip()
            or "cad_runner",
        )
        if manifest_warnings is None:
            return False
        package_warnings = self._normalize_warnings(
            payload["warnings"],
            default_source=str(manifest.get("runner_name", "cad_runner")).strip()
            or "cad_runner",
        )
        if package_warnings is None:
            return False
        expected_warning_summary = self._summarize_warning_severity(manifest_warnings)
        expected_post_mate_validation_status = self._normalize_post_mate_validation_status(
            manifest.get("post_mate_validation_status", "")
        )
        expected_failed_mate_details = self._normalize_failed_mate_details(
            manifest.get("failed_mate_details", [])
        )
        expected_floating_component_hints = self._normalize_string_list(
            manifest.get("floating_component_hints", [])
        )
        expected_floating_component_details = self._normalize_floating_component_details(
            manifest.get("floating_component_details", [])
        )
        expected_underconstrained_component_hints = self._normalize_hints_list(
            manifest.get("underconstrained_component_hints", [])
        )
        expected_mate_attempt_summary = self._normalize_mate_attempt_summary(
            manifest.get("mate_attempt_summary", {})
        )
        expected_mate_failure_summary = self._normalize_mate_failure_summary(
            manifest.get("mate_failure_summary", [])
        )
        expected_mate_plan = (
            generation_plan.mate_plan
            if generation_plan is not None
            else build_mate_plan(
                mechanism_type=self._mechanism_type(cad_parameters),
                cad_parameters=cad_parameters,
            )
        )
        expected_mate_plan_summary = build_mate_plan_summary(expected_mate_plan)
        expected_pdf_files = self._normalize_optional_file_list(
            manifest.get("pdf_files", [])
        )
        expected_pdf_export_warnings = self._normalize_warnings(
            manifest.get("pdf_export_warnings", []),
            default_source=str(manifest.get("runner_name", "cad_runner")).strip()
            or "cad_runner",
        )
        expected_pdf_limitations = self._normalize_string_list(
            manifest.get("pdf_limitations", [])
        )
        expected_pdf_runtime_notes = self._normalize_string_list(
            manifest.get("pdf_runtime_notes", [])
        )
        expected_release_blockers = self._normalize_string_list(
            manifest.get("release_blockers", [])
        )
        if (
            expected_post_mate_validation_status is None
            or expected_failed_mate_details is None
            or expected_floating_component_hints is None
            or expected_floating_component_details is None
            or expected_underconstrained_component_hints is None
            or expected_mate_attempt_summary is None
            or expected_mate_failure_summary is None
            or expected_pdf_files is None
            or expected_pdf_export_warnings is None
            or expected_pdf_limitations is None
            or expected_pdf_runtime_notes is None
            or expected_release_blockers is None
        ):
            return False
        expected_known_limitations = self._derive_known_limitations(
            warnings=manifest_warnings,
            pdf_export_status=str(
                manifest.get("pdf_export_status", "pdf_export_not_available")
            ),
            pdf_export_warnings=expected_pdf_export_warnings,
            pdf_limitations=expected_pdf_limitations,
            bom_quality_notes=expected_bom_quality_notes,
            generation_plan=generation_plan,
        )
        if payload["checker_status"] != report.get("status"):
            return False
        if payload["assembly_status"] != manifest.get("assembly_status"):
            return False
        if payload["mate_attempted"] != manifest.get("mate_attempted"):
            return False
        if payload["mate_succeeded"] != manifest.get("mate_succeeded"):
            return False
        if payload["mate_count"] != manifest.get("mate_count"):
            return False
        if payload["floating_components_detected"] != manifest.get(
            "floating_components_detected"
        ):
            return False
        if payload["post_mate_verification_run"] != manifest.get(
            "post_mate_verification_run"
        ):
            return False
        if payload["floating_component_details"] != expected_floating_component_details:
            return False
        if (
            payload["underconstrained_component_hints"]
            != expected_underconstrained_component_hints
        ):
            return False
        if payload["mate_attempt_summary"] != expected_mate_attempt_summary:
            return False
        if payload["mate_failure_summary"] != expected_mate_failure_summary:
            return False
        if payload["repair_attempted"] != manifest.get("repair_attempted"):
            return False
        if payload["repair_succeeded"] != manifest.get("repair_succeeded"):
            return False
        if payload["pdf_export_attempted"] != manifest.get("pdf_export_attempted"):
            return False
        if payload["pdf_export_succeeded"] != manifest.get("pdf_export_succeeded"):
            return False
        if payload["pdf_files"] != expected_pdf_files:
            return False
        if payload["pdf_review_files"] != expected_pdf_files:
            return False
        if payload["pdf_export_status"] != manifest.get("pdf_export_status"):
            return False
        if payload["pdf_export_warnings"] != expected_pdf_export_warnings:
            return False
        if payload["pdf_limitations"] != expected_pdf_limitations:
            return False
        if payload["pdf_runtime_notes"] != expected_pdf_runtime_notes:
            return False
        if payload["pdf_export_summary"] != self._build_pdf_export_summary(
            manifest,
            generation_plan=generation_plan,
        ):
            return False
        if payload["pdf_quality_notes"] != self._build_pdf_quality_notes(
            pdf_export_status=str(
                manifest.get("pdf_export_status", "pdf_export_not_available")
            ),
            pdf_export_warnings=expected_pdf_export_warnings,
            pdf_limitations=expected_pdf_limitations,
            pdf_runtime_notes=expected_pdf_runtime_notes,
        ):
            return False
        if payload["post_mate_validation_status"] != expected_post_mate_validation_status:
            return False
        if payload["release_readiness"] != manifest.get("release_readiness"):
            return False
        if payload["bom_file"] != bom_path.name:
            return False
        if payload["bom_summary"] != expected_bom_summary:
            return False
        if payload["bom_row_count"] != expected_bom_summary["row_count"]:
            return False
        if payload["bom_fields_present"] != expected_bom_summary["fields_present"]:
            return False
        if payload["bom_quality_notes"] != expected_bom_quality_notes:
            return False
        if payload["missing_bom_metadata"] != expected_missing_bom_metadata:
            return False
        if not isinstance(payload["timestamps"], dict):
            return False
        if package_warnings != manifest_warnings:
            return False
        if not self._warning_severity_summary_matches(
            payload["warning_severity_summary"],
            expected_warning_summary,
        ):
            return False
        if payload["release_blockers"] != expected_release_blockers:
            return False
        if payload["failed_mate_details"] != expected_failed_mate_details:
            return False
        if payload["floating_component_hints"] != expected_floating_component_hints:
            return False
        if payload["mate_plan"] != expected_mate_plan:
            return False
        if payload["mate_plan_summary"] != expected_mate_plan_summary:
            return False
        if payload["native_cad_files"] != payload["generated_native_files"]:
            return False
        if payload["neutral_review_files"] != payload["exported_neutral_files"]:
            return False
        diagnostics_refs = payload["diagnostics_refs"]
        if not isinstance(diagnostics_refs, dict):
            return False
        expected_diagnostics_refs = {
            "check_report": "check_report.json",
            "cad_manifest": generated_paths["manifest"].name,
            "runner_stdout_log": str(manifest.get("stdout_log", "")),
            "runner_stderr_log": str(manifest.get("stderr_log", "")),
            "runner_input": expected_runner_input_name,
        }
        if diagnostics_refs != expected_diagnostics_refs:
            return False
        assembly_quality_summary = payload["assembly_quality_summary"]
        if not isinstance(assembly_quality_summary, dict):
            return False
        expected_assembly_quality_summary = {
            "assembly_status": manifest.get("assembly_status"),
            "mate_attempted": manifest.get("mate_attempted"),
            "mate_succeeded": manifest.get("mate_succeeded"),
            "mate_count": manifest.get("mate_count"),
            "floating_components_detected": manifest.get(
                "floating_components_detected"
            ),
            "post_mate_validation_status": expected_post_mate_validation_status,
            "release_readiness": manifest.get("release_readiness"),
            "repair_attempted": manifest.get("repair_attempted"),
            "repair_succeeded": manifest.get("repair_succeeded"),
        }
        if assembly_quality_summary != expected_assembly_quality_summary:
            return False
        engineering_summary = payload["engineering_summary"]
        if not isinstance(engineering_summary, dict):
            return False
        if engineering_summary.get("checker_status") != report.get("status"):
            return False
        release_governance_summary = payload["release_governance_summary"]
        if not isinstance(release_governance_summary, dict):
            return False
        if release_governance_summary.get("release_readiness") != manifest.get("release_readiness"):
            return False
        if release_governance_summary.get("release_blockers") != expected_release_blockers:
            return False
        packet_files = payload["packet_files"]
        if not isinstance(packet_files, dict):
            return False
        if packet_files.get("package_summary") != path.name:
            return False
        if packet_files.get("approval_packet") != "approval_packet.json":
            return False
        known_limitations = payload["known_limitations"]
        if not isinstance(known_limitations, list):
            return False
        if known_limitations != expected_known_limitations:
            return False

        native_files = {str(name).lower() for name in payload["generated_native_files"]}
        expected_native = {
            path.name.lower()
            for path in self._generated_native_paths(generated_paths)
        }
        if native_files != expected_native:
            return False

        neutral_files = {str(name).lower() for name in payload["exported_neutral_files"]}
        if neutral_files != {generated_paths["step"].name.lower()}:
            return False

        timestamps = payload["timestamps"]
        for key in ("checked_at", "cad_generated_at", "packaged_at"):
            value = str(timestamps.get(key, "")).strip()
            if not value:
                return False

        return True

    def _write_bom_csv(
        self,
        path: Path,
        cad_parameters: dict[str, dict[str, float | str]],
        generated_paths: dict[str, object],
    ) -> None:
        rows = self._build_bom_rows(cad_parameters, generated_paths)
        temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        with temp_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=self._bom_fieldnames(),
            )
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp_path, path)

    def _write_package_summary(
        self,
        path: Path,
        manifest: dict[str, object],
        report: dict[str, object],
        generated_paths: dict[str, object],
        bom_path: Path,
        generation_plan: GenerationPlan | None = None,
    ) -> None:
        bom_payload = self._read_bom_rows(bom_path)
        if bom_payload is None:
            raise ValueError("cad_executor could not summarize bom.csv because it is missing.")
        bom_fieldnames, bom_rows = bom_payload
        bom_summary, bom_quality_notes, missing_bom_metadata = self._derive_bom_metadata(
            rows=bom_rows,
            fieldnames=bom_fieldnames,
            bom_name=bom_path.name,
        )
        normalized_warnings = self._normalize_warnings(
            manifest.get("warnings", []),
            default_source=str(manifest.get("runner_name", "cad_runner")).strip()
            or "cad_runner",
        ) or []
        warning_severity_summary = self._summarize_warning_severity(normalized_warnings)
        failed_mate_details = self._normalize_failed_mate_details(
            manifest.get("failed_mate_details", [])
        ) or []
        floating_component_hints = self._normalize_string_list(
            manifest.get("floating_component_hints", [])
        ) or []
        pdf_files = self._normalize_optional_file_list(
            manifest.get("pdf_files", [])
        ) or []
        pdf_export_status = str(
            manifest.get("pdf_export_status", "pdf_export_not_available")
        )
        pdf_export_warnings = self._normalize_warnings(
            manifest.get("pdf_export_warnings", []),
            default_source=str(manifest.get("runner_name", "cad_runner")).strip()
            or "cad_runner",
        ) or []
        pdf_limitations = self._normalize_string_list(
            manifest.get("pdf_limitations", [])
        ) or []
        pdf_runtime_notes = self._normalize_string_list(
            manifest.get("pdf_runtime_notes", [])
        ) or []
        post_mate_validation_status = self._normalize_post_mate_validation_status(
            manifest.get("post_mate_validation_status", "")
        ) or "failed"
        release_blockers = self._normalize_string_list(
            manifest.get("release_blockers", [])
        ) or []
        mate_plan = (
            generation_plan.mate_plan
            if generation_plan is not None
            else build_mate_plan(
                mechanism_type=self._mechanism_type(manifest.get("parameters_used", {})),
                cad_parameters=manifest.get("parameters_used", {}),
            )
        )
        runner_input_path = generated_paths.get("runner_input")
        runner_input_name = (
            runner_input_path.name if isinstance(runner_input_path, Path) else "runner_input.json"
        )
        payload = {
            "summary_format": "review_release_package_v1.8",
            "review_bundle_version": "1.8",
            "design_family": generation_plan.design_family if generation_plan else "torsion_rig",
            "mechanism_type": generation_plan.mechanism_type if generation_plan else "torsion_rig",
            "generation_strategy": generation_plan.generation_strategy if generation_plan else "torsion_rig_native_v1",
            "generator_version": generation_plan.generator_version if generation_plan else "1.4",
            "runner_input_schema_version": generation_plan.runner_input_schema_version
            if generation_plan
            else RUNNER_INPUT_SCHEMA_VERSION,
            "runner_input_file": runner_input_name,
            "planned_parts_to_generate": generation_plan.parts_to_generate if generation_plan else [],
            "planned_assemblies_to_generate": generation_plan.assemblies_to_generate if generation_plan else [],
            "planned_topology": generation_plan.topology if generation_plan else {},
            "generated_native_files": [
                path.name for path in self._generated_native_paths(generated_paths)
            ],
            "native_cad_files": [
                path.name for path in self._generated_native_paths(generated_paths)
            ],
            "exported_neutral_files": [generated_paths["step"].name],
            "neutral_review_files": [generated_paths["step"].name],
            "checker_status": report.get("status", "UNKNOWN"),
            "assembly_status": manifest.get("assembly_status", "unknown"),
            "mate_attempted": manifest.get("mate_attempted", False),
            "mate_succeeded": manifest.get("mate_succeeded", False),
            "mate_count": manifest.get("mate_count", 0),
            "floating_components_detected": manifest.get(
                "floating_components_detected",
                1,
            ),
            "post_mate_verification_run": manifest.get(
                "post_mate_verification_run",
                False,
            ),
            "floating_component_details": self._normalize_floating_component_details(
                manifest.get("floating_component_details", [])
            )
            or [],
            "underconstrained_component_hints": self._normalize_hints_list(
                manifest.get("underconstrained_component_hints", [])
            )
            or [],
            "mate_attempt_summary": self._normalize_mate_attempt_summary(
                manifest.get("mate_attempt_summary", {})
            )
            or {"attempted": 0, "succeeded": 0, "failed": 0},
            "mate_failure_summary": self._normalize_mate_failure_summary(
                manifest.get("mate_failure_summary", [])
            )
            or [],
            "repair_attempted": manifest.get("repair_attempted", False),
            "repair_succeeded": manifest.get("repair_succeeded", False),
            "pdf_export_attempted": manifest.get("pdf_export_attempted", False),
            "pdf_export_succeeded": manifest.get("pdf_export_succeeded", False),
            "pdf_files": pdf_files,
            "pdf_review_files": pdf_files,
            "pdf_export_status": pdf_export_status,
            "pdf_export_warnings": pdf_export_warnings,
            "pdf_limitations": pdf_limitations,
            "pdf_runtime_notes": pdf_runtime_notes,
            "pdf_export_summary": self._build_pdf_export_summary(
                manifest,
                generation_plan=generation_plan,
            ),
            "pdf_quality_notes": self._build_pdf_quality_notes(
                pdf_export_status=pdf_export_status,
                pdf_export_warnings=pdf_export_warnings,
                pdf_limitations=pdf_limitations,
                pdf_runtime_notes=pdf_runtime_notes,
            ),
            "post_mate_validation_status": post_mate_validation_status,
            "release_readiness": manifest.get("release_readiness", "not_release_ready"),
            "warnings": normalized_warnings,
            "warning_severity_summary": warning_severity_summary,
            "release_blockers": release_blockers,
            "failed_mate_details": failed_mate_details,
            "floating_component_hints": floating_component_hints,
            "mate_plan": mate_plan,
            "mate_plan_summary": build_mate_plan_summary(mate_plan),
            "diagnostics_refs": {
                "check_report": "check_report.json",
                "cad_manifest": generated_paths["manifest"].name,
                "runner_stdout_log": str(manifest.get("stdout_log", "")),
                "runner_stderr_log": str(manifest.get("stderr_log", "")),
                "runner_input": runner_input_name,
            },
            "engineering_summary": {
                "checker_status": report.get("status", "UNKNOWN"),
                "checked_at": report.get("checked_at", ""),
                "safety_factor": report.get("numeric_results", {}).get(
                    "safety_factor",
                    "n/a",
                ),
            },
            "assembly_quality_summary": {
                "assembly_status": manifest.get("assembly_status", "unknown"),
                "mate_attempted": manifest.get("mate_attempted", False),
                "mate_succeeded": manifest.get("mate_succeeded", False),
                "mate_count": manifest.get("mate_count", 0),
                "floating_components_detected": manifest.get(
                    "floating_components_detected",
                    1,
                ),
                "post_mate_validation_status": post_mate_validation_status,
                "release_readiness": manifest.get(
                    "release_readiness",
                    "not_release_ready",
                ),
                "repair_attempted": manifest.get("repair_attempted", False),
                "repair_succeeded": manifest.get("repair_succeeded", False),
            },
            "release_governance_summary": {
                "release_readiness": manifest.get("release_readiness", "not_release_ready"),
                "release_blockers": release_blockers,
                "has_blocking_warning": warning_severity_summary["has_blocking_warning"],
                "post_mate_validation_status": post_mate_validation_status,
            },
            "bom_summary": bom_summary,
            "bom_row_count": bom_summary["row_count"],
            "bom_fields_present": bom_summary["fields_present"],
            "bom_quality_notes": bom_quality_notes,
            "missing_bom_metadata": missing_bom_metadata,
            "packet_files": {
                "summary": "summary.md",
                "package_summary": path.name,
                "approval_packet": "approval_packet.json",
                "release_packet": "release_packet.json"
                if manifest.get("release_readiness") == "release_ready"
                else "",
            },
            "known_limitations": self._derive_known_limitations(
                warnings=normalized_warnings,
                pdf_export_status=pdf_export_status,
                pdf_export_warnings=pdf_export_warnings,
                pdf_limitations=pdf_limitations,
                bom_quality_notes=bom_quality_notes,
                generation_plan=generation_plan,
            ),
            "timestamps": {
                "checked_at": report.get("checked_at", ""),
                "cad_generated_at": manifest.get("created_at", ""),
                "packaged_at": datetime.now(timezone.utc).isoformat(),
            },
            "bom_file": bom_path.name,
            "summary_path": path.name,
        }
        temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=True)
        os.replace(temp_path, path)

    def _write_package_summary_compat(
        self,
        path: Path,
        manifest: dict[str, object],
        report: dict[str, object],
        generated_paths: dict[str, Path],
        bom_path: Path,
        generation_plan: GenerationPlan | None,
    ) -> None:
        writer = self._write_package_summary
        signature = inspect.signature(writer)
        if "generation_plan" in signature.parameters:
            writer(
                path=path,
                manifest=manifest,
                report=report,
                generated_paths=generated_paths,
                bom_path=bom_path,
                generation_plan=generation_plan,
            )
            return
        writer(
            path=path,
            manifest=manifest,
            report=report,
            generated_paths=generated_paths,
            bom_path=bom_path,
        )

    def _normalize_post_mate_validation_status(self, value: object) -> str | None:
        normalized = str(value).strip().lower()
        mapping = {
            "pass": "passed",
            "passed": "passed",
            "warning": "warning",
            "warn_review_only": "warning",
            "warn": "warning",
            "warn_review": "warning",
            "warn_review_only.": "warning",
            "fail": "failed",
            "failed": "failed",
        }
        return mapping.get(normalized)

    def _normalize_warnings(
        self,
        payload: object,
        default_source: str,
    ) -> list[dict[str, object]] | None:
        if not isinstance(payload, list):
            return None
        normalized: list[dict[str, object]] = []
        for item in payload:
            if isinstance(item, dict):
                code = str(item.get("code", "")).strip() or "CAD_RUNTIME_WARNING"
                severity = str(item.get("severity", "")).strip().lower() or "warning"
                message = str(item.get("message", "")).strip()
                source = str(item.get("source", default_source)).strip() or default_source
                related_artifact = str(item.get("related_artifact", "")).strip()
            else:
                code, severity = self._infer_legacy_warning_code_and_severity(str(item))
                message = str(item).strip()
                source = default_source
                related_artifact = ""
            if severity not in {"info", "warning", "blocking_warning"}:
                return None
            if not message:
                return None
            warning: dict[str, object] = {
                "code": code,
                "severity": severity,
                "message": message,
                "source": source,
            }
            if related_artifact:
                warning["related_artifact"] = related_artifact
            normalized.append(warning)
        return normalized

    def _infer_legacy_warning_code_and_severity(self, message: str) -> tuple[str, str]:
        lowered = message.lower()
        if "pdf export" in lowered:
            return "PDF_EXPORT_NOT_IMPLEMENTED", "info"
        if "saveas3 returned a non-success value" in lowered:
            return "SAVE_RETURN_VALUE_WARNING", "warning"
        if "basic alignment" in lowered or "partial alignment" in lowered:
            return "ASSEMBLY_PARTIAL_ALIGNMENT", "warning"
        if "blocking" in lowered or "failed" in lowered:
            return "CAD_RUNTIME_WARNING", "warning"
        return "CAD_RUNTIME_WARNING", "warning"

    def _summarize_warning_severity(
        self,
        warnings: list[dict[str, object]],
    ) -> dict[str, object]:
        summary = {
            "info_count": 0,
            "warning_count": 0,
            "blocking_warning_count": 0,
            "has_blocking_warning": False,
        }
        for warning in warnings:
            severity = str(warning.get("severity", "warning")).strip().lower()
            if severity == "info":
                summary["info_count"] += 1
            elif severity == "blocking_warning":
                summary["blocking_warning_count"] += 1
            else:
                summary["warning_count"] += 1
        summary["has_blocking_warning"] = summary["blocking_warning_count"] > 0
        return summary

    def _warning_severity_summary_matches(
        self,
        actual: object,
        expected: dict[str, object],
    ) -> bool:
        if not isinstance(actual, dict):
            return False
        return actual == expected

    def _normalize_count_value(self, value: object) -> int | None:
        if isinstance(value, bool):
            return 1 if value else 0
        try:
            normalized = int(value)
        except (TypeError, ValueError):
            return None
        if normalized < 0:
            return None
        return normalized

    def _normalize_optional_file_list(self, payload: object) -> list[str] | None:
        if not isinstance(payload, list):
            return None
        normalized: list[str] = []
        for item in payload:
            text = str(item).strip()
            if not text:
                return None
            normalized.append(text)
        return normalized

    def _normalize_failed_mate_details(
        self,
        payload: object,
    ) -> list[dict[str, object]] | None:
        if not isinstance(payload, list):
            return None
        normalized: list[dict[str, object]] = []
        for item in payload:
            if not isinstance(item, dict):
                return None
            mate_type = str(item.get("mate_type", "")).strip()
            target_entities = item.get("target_entities")
            error_message = str(item.get("error_message", "")).strip()
            stage = str(item.get("stage", "")).strip()
            retry_attempted = item.get("retry_attempted")
            retry_result = item.get("retry_result")
            repair_strategy_used = item.get("repair_strategy_used")
            if (
                not mate_type
                or not isinstance(target_entities, list)
                or not all(str(entity).strip() for entity in target_entities)
                or not error_message
                or not stage
                or (
                    retry_attempted is not None
                    and not isinstance(retry_attempted, bool)
                )
            ):
                return None
            normalized_item: dict[str, object] = {
                "mate_type": mate_type,
                "target_entities": [str(entity).strip() for entity in target_entities],
                "error_message": error_message,
                "stage": stage,
                "retry_attempted": bool(retry_attempted)
                if retry_attempted is not None
                else None,
                "retry_result": str(retry_result).strip() if retry_result is not None else None,
                "repair_strategy_used": str(repair_strategy_used).strip()
                if repair_strategy_used is not None
                else None,
            }
            normalized.append(normalized_item)
        return normalized

    def _normalize_floating_component_details(
        self,
        payload: object,
    ) -> list[dict[str, object]] | None:
        if not isinstance(payload, list):
            return None
        normalized: list[dict[str, object]] = []
        for item in payload:
            if not isinstance(item, dict):
                return None
            component_name = str(item.get("component_name", "")).strip()
            reason = str(item.get("reason", "")).strip()
            evidence = str(item.get("evidence", "")).strip()
            suggested_fix = str(item.get("suggested_fix", "")).strip()
            if not component_name or not reason or not evidence:
                return None
            normalized_item: dict[str, object] = {
                "component_name": component_name,
                "reason": reason,
                "evidence": evidence,
            }
            if suggested_fix:
                normalized_item["suggested_fix"] = suggested_fix
            normalized.append(normalized_item)
        return normalized

    def _normalize_hints_list(self, payload: object) -> list[object] | None:
        if not isinstance(payload, list):
            return None
        normalized: list[object] = []
        for item in payload:
            if isinstance(item, dict):
                if not all(str(value).strip() for value in item.values()):
                    return None
                normalized.append({str(key): str(value).strip() for key, value in item.items()})
            else:
                text = str(item).strip()
                if not text:
                    return None
                normalized.append(text)
        return normalized

    def _normalize_mate_attempt_summary(
        self,
        payload: object,
    ) -> dict[str, int] | None:
        if not isinstance(payload, dict):
            return None
        try:
            attempted = int(payload.get("attempted"))
            succeeded = int(payload.get("succeeded"))
            failed = int(payload.get("failed"))
        except (TypeError, ValueError):
            return None
        if attempted < 0 or succeeded < 0 or failed < 0:
            return None
        if succeeded + failed != attempted:
            return None
        return {
            "attempted": attempted,
            "succeeded": succeeded,
            "failed": failed,
        }

    def _normalize_mate_failure_summary(
        self,
        payload: object,
    ) -> list[dict[str, object]] | None:
        if not isinstance(payload, list):
            return None
        normalized: list[dict[str, object]] = []
        for item in payload:
            if not isinstance(item, dict):
                return None
            mate_type = str(item.get("mate_type", "")).strip()
            stage = str(item.get("stage", "")).strip()
            error_message = str(item.get("error_message", "")).strip()
            retry_attempted = item.get("retry_attempted")
            retry_result = item.get("retry_result")
            repair_strategy_used = item.get("repair_strategy_used")
            target_entities = item.get("target_entities")
            if (
                not mate_type
                or not stage
                or not error_message
                or (
                    retry_attempted is not None
                    and not isinstance(retry_attempted, bool)
                )
            ):
                return None
            normalized_item: dict[str, object] = {
                "mate_type": mate_type,
                "stage": stage,
                "error_message": error_message,
                "retry_attempted": bool(retry_attempted)
                if retry_attempted is not None
                else None,
                "retry_result": str(retry_result).strip() if retry_result is not None else None,
                "repair_strategy_used": str(repair_strategy_used).strip()
                if repair_strategy_used is not None
                else None,
            }
            if isinstance(target_entities, list):
                normalized_targets = [str(entity).strip() for entity in target_entities if str(entity).strip()]
                if len(normalized_targets) != len(target_entities):
                    return None
                normalized_item["target_entities"] = normalized_targets
            elif target_entities is not None:
                return None
            normalized.append(normalized_item)
        return normalized

    def _normalize_string_list(self, payload: object) -> list[str] | None:
        if not isinstance(payload, list):
            return None
        normalized: list[str] = []
        for item in payload:
            text = str(item).strip()
            if not text:
                return None
            normalized.append(text)
        return normalized

    def _derive_known_limitations(
        self,
        warnings: list[dict[str, object]],
        pdf_export_status: str,
        pdf_export_warnings: list[dict[str, object]],
        pdf_limitations: list[str],
        bom_quality_notes: list[str],
        generation_plan: GenerationPlan | None = None,
    ) -> list[str]:
        limitations: list[str] = []
        if (
            generation_plan is not None
            and generation_plan.mechanism_type != "torsion_rig"
            and "placeholder" in generation_plan.generation_strategy
        ):
            limitations.append(
                f"{generation_plan.mechanism_type} is currently routed through a placeholder execution adapter; the runtime CAD package remains on the stable torsion-rig family until a native generator is added."
            )
        if pdf_export_status in {"pdf_export_not_available", "pdf_export_failed"}:
            limitations.append(
                "PDF review export remains optional in milestone 1.3 and does not block release by default."
            )
        for note in bom_quality_notes:
            if note not in limitations:
                limitations.append(note)
        for note in pdf_limitations:
            if note not in limitations:
                limitations.append(note)
        for warning in [*warnings, *pdf_export_warnings]:
            code = str(warning.get("code", "")).strip()
            message = str(warning.get("message", "")).strip()
            if code.startswith("PDF_EXPORT") and message and message not in limitations:
                limitations.append(message)
        return limitations

    def _build_release_blockers(
        self,
        assembly_status: str,
        post_mate_validation_status: str,
        warning_severity_summary: dict[str, object],
        floating_components_detected: int,
        repair_attempted: bool,
        repair_succeeded: bool,
    ) -> list[str]:
        blockers: list[str] = []
        if warning_severity_summary["has_blocking_warning"]:
            blockers.append("BLOCKING_WARNING_PRESENT")
        if assembly_status != "full_basic_mate":
            blockers.append("ASSEMBLY_ALIGNMENT_INCOMPLETE")
        if post_mate_validation_status == "failed":
            blockers.append("POST_MATE_VALIDATION_FAILED")
        elif post_mate_validation_status == "warning":
            blockers.append("POST_MATE_VALIDATION_WARNING")
        if floating_components_detected > 0:
            blockers.append("FLOATING_COMPONENTS_PRESENT")
        if repair_attempted and not repair_succeeded:
            blockers.append("MATE_REPAIR_FAILED")
        deduped: list[str] = []
        for blocker in blockers:
            if blocker not in deduped:
                deduped.append(blocker)
        return deduped

    def _classify_release_readiness(
        self,
        assembly_status: str,
        post_mate_validation_status: str,
        warning_severity_summary: dict[str, object],
        release_blockers: list[str],
    ) -> str:
        if (
            warning_severity_summary["has_blocking_warning"]
            or post_mate_validation_status == "failed"
        ):
            return "not_release_ready"
        if assembly_status == "full_basic_mate" and not release_blockers:
            return "release_ready"
        if assembly_status == "partial_alignment_only" or (
            post_mate_validation_status == "warning"
            and not warning_severity_summary["has_blocking_warning"]
        ):
            return "review_only"
        return "not_release_ready"

    def _mechanism_type(
        self,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> str:
        mechanism_payload = cad_parameters.get("mechanism")
        if isinstance(mechanism_payload, dict):
            explicit = str(mechanism_payload.get("mechanism_type", "")).strip()
            if explicit:
                return explicit
        if {
            "crank_disk",
            "connecting_rod",
            "slider_block",
            "driver_gear",
            "idler_gear",
            "output_gear",
        }.issubset(cad_parameters):
            return "slider_crank_with_gear_train"
        if {"driver_gear", "idler_gear", "output_gear"}.issubset(cad_parameters):
            return "gear_train"
        if {"crank_disk", "connecting_rod", "slider_block"}.issubset(cad_parameters):
            return "slider_crank"
        return "torsion_rig"

    def _resolve_native_file_paths(
        self,
        runner_result: CadRunnerResult,
    ) -> list[Path]:
        if runner_result.native_file_paths:
            return list(runner_result.native_file_paths)
        native_paths: list[Path] = []
        for path in (
            runner_result.shaft_path,
            runner_result.clamp_path,
            runner_result.assembly_path,
        ):
            if path is not None and path not in native_paths:
                native_paths.append(path)
        return native_paths

    def _generated_native_paths(
        self,
        generated_paths: dict[str, object],
    ) -> list[Path]:
        native_paths = generated_paths.get("native_files")
        if isinstance(native_paths, list) and all(
            isinstance(path, Path) for path in native_paths
        ):
            return list(native_paths)
        fallback_paths: list[Path] = []
        for key in ("shaft", "clamp", "assembly"):
            path = generated_paths.get(key)
            if isinstance(path, Path):
                fallback_paths.append(path)
        return fallback_paths

    def _find_native_path(
        self,
        generated_paths: dict[str, object],
        stem: str,
    ) -> Path | None:
        for path in self._generated_native_paths(generated_paths):
            if path.stem == stem:
                return path
        return None

    def _parameters_match(
        self,
        actual: object,
        expected: dict[str, dict[str, float | str]],
    ) -> bool:
        if not isinstance(actual, dict):
            return False
        for section_name, expected_section in expected.items():
            actual_section = actual.get(section_name)
            if not isinstance(actual_section, dict):
                return False
            for key, expected_value in expected_section.items():
                actual_value = actual_section.get(key)
                if isinstance(expected_value, float):
                    try:
                        if float(actual_value) != expected_value:
                            return False
                    except (TypeError, ValueError):
                        return False
                else:
                    if str(actual_value) != str(expected_value):
                        return False
        return True

    def _normalize_cad_parameters(
        self,
        payload: object,
    ) -> dict[str, dict[str, float | str]] | None:
        if not isinstance(payload, dict):
            return None
        mechanism_type = self._mechanism_type(payload)
        if mechanism_type == "slider_crank_with_gear_train":
            try:
                crank_payload = payload["crank_disk"]
                rod_payload = payload["connecting_rod"]
                slider_payload = payload["slider_block"]
                driver_payload = payload["driver_gear"]
                idler_payload = payload["idler_gear"]
                output_payload = payload["output_gear"]
                assembly_payload = payload["assembly"]
            except KeyError:
                return None
            if not all(
                isinstance(section, dict)
                for section in (
                    crank_payload,
                    rod_payload,
                    slider_payload,
                    driver_payload,
                    idler_payload,
                    output_payload,
                    assembly_payload,
                )
            ):
                return None
            try:
                crank_disk = {
                    "part_name": str(crank_payload["part_name"]).strip(),
                    "crank_radius_mm": float(crank_payload["crank_radius_mm"]),
                    "crank_thickness_mm": float(crank_payload["crank_thickness_mm"]),
                    "bore_diameter_mm": float(crank_payload["bore_diameter_mm"]),
                    "pin_diameter_mm": float(crank_payload["pin_diameter_mm"]),
                }
                connecting_rod = {
                    "part_name": str(rod_payload["part_name"]).strip(),
                    "rod_length_mm": float(rod_payload["rod_length_mm"]),
                    "rod_width_mm": float(rod_payload["rod_width_mm"]),
                    "rod_thickness_mm": float(rod_payload["rod_thickness_mm"]),
                    "big_end_diameter_mm": float(rod_payload["big_end_diameter_mm"]),
                    "small_end_diameter_mm": float(rod_payload["small_end_diameter_mm"]),
                }
                slider_block = {
                    "part_name": str(slider_payload["part_name"]).strip(),
                    "slider_length_mm": float(slider_payload["slider_length_mm"]),
                    "slider_width_mm": float(slider_payload["slider_width_mm"]),
                    "slider_thickness_mm": float(slider_payload["slider_thickness_mm"]),
                    "pin_hole_diameter_mm": float(slider_payload["pin_hole_diameter_mm"]),
                }
                driver_gear = {
                    "part_name": str(driver_payload["part_name"]).strip(),
                    "pitch_diameter_mm": float(driver_payload["pitch_diameter_mm"]),
                    "thickness_mm": float(driver_payload["thickness_mm"]),
                    "bore_diameter_mm": float(driver_payload["bore_diameter_mm"]),
                    "tooth_count": float(driver_payload["tooth_count"]),
                }
                idler_gear = {
                    "part_name": str(idler_payload["part_name"]).strip(),
                    "pitch_diameter_mm": float(idler_payload["pitch_diameter_mm"]),
                    "thickness_mm": float(idler_payload["thickness_mm"]),
                    "bore_diameter_mm": float(idler_payload["bore_diameter_mm"]),
                    "tooth_count": float(idler_payload["tooth_count"]),
                }
                output_gear = {
                    "part_name": str(output_payload["part_name"]).strip(),
                    "pitch_diameter_mm": float(output_payload["pitch_diameter_mm"]),
                    "thickness_mm": float(output_payload["thickness_mm"]),
                    "bore_diameter_mm": float(output_payload["bore_diameter_mm"]),
                    "tooth_count": float(output_payload["tooth_count"]),
                }
                assembly = {
                    "assembly_name": str(assembly_payload["assembly_name"]).strip(),
                    "mate_strategy": str(
                        assembly_payload.get("mate_strategy", "basic_alignment")
                    ).strip(),
                    "driver_to_idler_center_distance_mm": float(
                        assembly_payload["driver_to_idler_center_distance_mm"]
                    ),
                    "idler_to_output_center_distance_mm": float(
                        assembly_payload["idler_to_output_center_distance_mm"]
                    ),
                }
            except (KeyError, TypeError, ValueError):
                return None
            if (
                not crank_disk["part_name"]
                or not connecting_rod["part_name"]
                or not slider_block["part_name"]
                or not driver_gear["part_name"]
                or not idler_gear["part_name"]
                or not output_gear["part_name"]
                or not assembly["assembly_name"]
                or not assembly["mate_strategy"]
                or crank_disk["crank_radius_mm"] <= 0.0
                or crank_disk["crank_thickness_mm"] <= 0.0
                or crank_disk["bore_diameter_mm"] <= 0.0
                or crank_disk["pin_diameter_mm"] <= 0.0
                or connecting_rod["rod_length_mm"] <= 0.0
                or connecting_rod["rod_width_mm"] <= 0.0
                or connecting_rod["rod_thickness_mm"] <= 0.0
                or connecting_rod["big_end_diameter_mm"] <= 0.0
                or connecting_rod["small_end_diameter_mm"] <= 0.0
                or slider_block["slider_length_mm"] <= 0.0
                or slider_block["slider_width_mm"] <= 0.0
                or slider_block["slider_thickness_mm"] <= 0.0
                or slider_block["pin_hole_diameter_mm"] <= 0.0
                or driver_gear["pitch_diameter_mm"] <= 0.0
                or driver_gear["thickness_mm"] <= 0.0
                or driver_gear["bore_diameter_mm"] <= 0.0
                or driver_gear["tooth_count"] <= 0.0
                or idler_gear["pitch_diameter_mm"] <= 0.0
                or idler_gear["thickness_mm"] <= 0.0
                or idler_gear["bore_diameter_mm"] <= 0.0
                or idler_gear["tooth_count"] <= 0.0
                or output_gear["pitch_diameter_mm"] <= 0.0
                or output_gear["thickness_mm"] <= 0.0
                or output_gear["bore_diameter_mm"] <= 0.0
                or output_gear["tooth_count"] <= 0.0
                or assembly["driver_to_idler_center_distance_mm"] <= 0.0
                or assembly["idler_to_output_center_distance_mm"] <= 0.0
            ):
                return None
            return {
                "mechanism": {
                    "mechanism_type": "slider_crank_with_gear_train"
                },
                "crank_disk": crank_disk,
                "connecting_rod": connecting_rod,
                "slider_block": slider_block,
                "driver_gear": driver_gear,
                "idler_gear": idler_gear,
                "output_gear": output_gear,
                "assembly": assembly,
            }
        if mechanism_type == "gear_train" or {
            "driver_gear",
            "idler_gear",
            "output_gear",
        }.issubset(payload):
            try:
                driver_payload = payload["driver_gear"]
                idler_payload = payload["idler_gear"]
                output_payload = payload["output_gear"]
                assembly_payload = payload["assembly"]
            except KeyError:
                return None
            if not all(
                isinstance(section, dict)
                for section in (
                    driver_payload,
                    idler_payload,
                    output_payload,
                    assembly_payload,
                )
            ):
                return None
            try:
                driver_gear = {
                    "part_name": str(driver_payload["part_name"]).strip(),
                    "pitch_diameter_mm": float(driver_payload["pitch_diameter_mm"]),
                    "thickness_mm": float(driver_payload["thickness_mm"]),
                    "bore_diameter_mm": float(driver_payload["bore_diameter_mm"]),
                    "tooth_count": float(driver_payload["tooth_count"]),
                }
                idler_gear = {
                    "part_name": str(idler_payload["part_name"]).strip(),
                    "pitch_diameter_mm": float(idler_payload["pitch_diameter_mm"]),
                    "thickness_mm": float(idler_payload["thickness_mm"]),
                    "bore_diameter_mm": float(idler_payload["bore_diameter_mm"]),
                    "tooth_count": float(idler_payload["tooth_count"]),
                }
                output_gear = {
                    "part_name": str(output_payload["part_name"]).strip(),
                    "pitch_diameter_mm": float(output_payload["pitch_diameter_mm"]),
                    "thickness_mm": float(output_payload["thickness_mm"]),
                    "bore_diameter_mm": float(output_payload["bore_diameter_mm"]),
                    "tooth_count": float(output_payload["tooth_count"]),
                }
                assembly = {
                    "assembly_name": str(assembly_payload["assembly_name"]).strip(),
                    "mate_strategy": str(
                        assembly_payload.get("mate_strategy", "basic_alignment")
                    ).strip(),
                    "driver_to_idler_center_distance_mm": float(
                        assembly_payload["driver_to_idler_center_distance_mm"]
                    ),
                    "idler_to_output_center_distance_mm": float(
                        assembly_payload["idler_to_output_center_distance_mm"]
                    ),
                }
            except (KeyError, TypeError, ValueError):
                return None
            for gear in (driver_gear, idler_gear, output_gear):
                if (
                    not gear["part_name"]
                    or gear["pitch_diameter_mm"] <= 0.0
                    or gear["thickness_mm"] <= 0.0
                    or gear["bore_diameter_mm"] <= 0.0
                    or gear["tooth_count"] <= 0.0
                ):
                    return None
            if (
                not assembly["assembly_name"]
                or not assembly["mate_strategy"]
                or assembly["driver_to_idler_center_distance_mm"] <= 0.0
                or assembly["idler_to_output_center_distance_mm"] <= 0.0
            ):
                return None
            return {
                "mechanism": {"mechanism_type": "gear_train"},
                "driver_gear": driver_gear,
                "idler_gear": idler_gear,
                "output_gear": output_gear,
                "assembly": assembly,
            }
        if mechanism_type == "slider_crank" or {
            "crank_disk",
            "connecting_rod",
            "slider_block",
        }.issubset(payload):
            try:
                crank_payload = payload["crank_disk"]
                rod_payload = payload["connecting_rod"]
                slider_payload = payload["slider_block"]
                assembly_payload = payload["assembly"]
            except KeyError:
                return None
            if not all(
                isinstance(section, dict)
                for section in (
                    crank_payload,
                    rod_payload,
                    slider_payload,
                    assembly_payload,
                )
            ):
                return None
            try:
                crank_disk = {
                    "part_name": str(crank_payload["part_name"]).strip(),
                    "crank_radius_mm": float(crank_payload["crank_radius_mm"]),
                    "crank_thickness_mm": float(crank_payload["crank_thickness_mm"]),
                    "bore_diameter_mm": float(crank_payload["bore_diameter_mm"]),
                    "pin_diameter_mm": float(crank_payload["pin_diameter_mm"]),
                }
                connecting_rod = {
                    "part_name": str(rod_payload["part_name"]).strip(),
                    "rod_length_mm": float(rod_payload["rod_length_mm"]),
                    "rod_width_mm": float(rod_payload["rod_width_mm"]),
                    "rod_thickness_mm": float(rod_payload["rod_thickness_mm"]),
                    "big_end_diameter_mm": float(rod_payload["big_end_diameter_mm"]),
                    "small_end_diameter_mm": float(rod_payload["small_end_diameter_mm"]),
                }
                slider_block = {
                    "part_name": str(slider_payload["part_name"]).strip(),
                    "slider_length_mm": float(slider_payload["slider_length_mm"]),
                    "slider_width_mm": float(slider_payload["slider_width_mm"]),
                    "slider_thickness_mm": float(slider_payload["slider_thickness_mm"]),
                    "pin_hole_diameter_mm": float(slider_payload["pin_hole_diameter_mm"]),
                }
                assembly = {
                    "assembly_name": str(assembly_payload["assembly_name"]).strip(),
                    "mate_strategy": str(
                        assembly_payload.get("mate_strategy", "basic_alignment")
                    ).strip(),
                }
            except (KeyError, TypeError, ValueError):
                return None
            if (
                not crank_disk["part_name"]
                or not connecting_rod["part_name"]
                or not slider_block["part_name"]
                or not assembly["assembly_name"]
                or crank_disk["crank_radius_mm"] <= 0.0
                or crank_disk["crank_thickness_mm"] <= 0.0
                or crank_disk["bore_diameter_mm"] <= 0.0
                or crank_disk["pin_diameter_mm"] <= 0.0
                or connecting_rod["rod_length_mm"] <= 0.0
                or connecting_rod["rod_width_mm"] <= 0.0
                or connecting_rod["rod_thickness_mm"] <= 0.0
                or connecting_rod["big_end_diameter_mm"] <= 0.0
                or connecting_rod["small_end_diameter_mm"] <= 0.0
                or slider_block["slider_length_mm"] <= 0.0
                or slider_block["slider_width_mm"] <= 0.0
                or slider_block["slider_thickness_mm"] <= 0.0
                or slider_block["pin_hole_diameter_mm"] <= 0.0
                or not assembly["mate_strategy"]
            ):
                return None
            return {
                "mechanism": {"mechanism_type": "slider_crank"},
                "crank_disk": crank_disk,
                "connecting_rod": connecting_rod,
                "slider_block": slider_block,
                "assembly": assembly,
            }
        try:
            shaft_payload = payload["shaft"]
            clamp_payload = payload["clamp_jaw"]
            assembly_payload = payload["assembly"]
        except KeyError:
            return None
        if not isinstance(shaft_payload, dict):
            return None
        if not isinstance(clamp_payload, dict):
            return None
        if not isinstance(assembly_payload, dict):
            return None

        try:
            shaft = {
                "part_name": str(shaft_payload["part_name"]).strip(),
                "shaft_length_mm": float(shaft_payload["shaft_length_mm"]),
                "shaft_diameter_mm": float(shaft_payload["shaft_diameter_mm"]),
            }
            clamp_jaw = {
                "part_name": str(clamp_payload["part_name"]).strip(),
                "jaw_length_mm": float(clamp_payload["jaw_length_mm"]),
                "jaw_width_mm": float(clamp_payload["jaw_width_mm"]),
                "jaw_thickness_mm": float(clamp_payload.get("jaw_thickness_mm", 20.0)),
                "jaw_hole_diameter_mm": float(
                    clamp_payload.get(
                        "jaw_hole_diameter_mm",
                        shaft["shaft_diameter_mm"] + 0.5,
                    )
                ),
            }
            assembly = {
                "assembly_name": str(assembly_payload["assembly_name"]).strip(),
                "mate_strategy": str(
                    assembly_payload.get("mate_strategy", "basic_alignment")
                ).strip(),
            }
        except (KeyError, TypeError, ValueError):
            return None

        if (
            not shaft["part_name"]
            or not clamp_jaw["part_name"]
            or not assembly["assembly_name"]
        ):
            return None
        if shaft["shaft_length_mm"] <= 0.0 or shaft["shaft_diameter_mm"] <= 0.0:
            return None
        if (
            clamp_jaw["jaw_length_mm"] <= 0.0
            or clamp_jaw["jaw_width_mm"] <= 0.0
            or clamp_jaw["jaw_thickness_mm"] <= 0.0
            or clamp_jaw["jaw_hole_diameter_mm"] <= 0.0
        ):
            return None
        if not assembly["mate_strategy"]:
            return None

        return {
            "shaft": shaft,
            "clamp_jaw": clamp_jaw,
            "assembly": assembly,
        }

    def _derive_runner_failure(self, runner_result: CadRunnerResult) -> str:
        if (
            runner_result.shaft_path is None
            and runner_result.clamp_path is None
            and runner_result.assembly_path is None
            and runner_result.step_path is None
            and runner_result.manifest_path is None
        ):
            return "cad_executor runner did not return required CAD artifacts."
        missing_outputs = []
        if runner_result.shaft_path is None:
            missing_outputs.append("main_torsion_shaft.sldprt")
        if runner_result.clamp_path is None:
            missing_outputs.append("clamp_jaw.sldprt")
        if runner_result.assembly_path is None:
            missing_outputs.append("torsion_machine_assembly.sldasm")
        if runner_result.step_path is None:
            missing_outputs.append("assembly.step")
        if runner_result.manifest_path is None:
            missing_outputs.append("cad_manifest.json")
        native_file_paths = self._resolve_native_file_paths(runner_result)
        if not native_file_paths:
            missing_outputs.append("native CAD files")
        if missing_outputs:
            return (
                "cad_executor runner did not return required CAD artifacts: "
                + ", ".join(missing_outputs)
                + "."
            )
        return "cad_executor runner failed to build the CAD package."

    def _append_log_paths(
        self,
        message: str,
        metadata: dict[str, object],
    ) -> str:
        stdout_log = metadata.get("stdout_log_path")
        stderr_log = metadata.get("stderr_log_path")
        log_parts = []
        if stdout_log:
            log_parts.append(f"stdout={stdout_log}")
        if stderr_log:
            log_parts.append(f"stderr={stderr_log}")
        if not log_parts:
            return message
        return f"{message} Logs: {', '.join(log_parts)}."

    def _derive_release_readiness(self, manifest: dict[str, object]) -> str:
        value = str(manifest.get("release_readiness", "")).strip()
        if value in {"release_ready", "review_only", "not_release_ready"}:
            return value
        return "not_release_ready"

    def _failure(self, message: str) -> CadExecutorResult:
        return CadExecutorResult(
            success=False,
            shaft_path=None,
            clamp_path=None,
            assembly_path=None,
            step_path=None,
            manifest_path=None,
            bom_path=None,
            package_summary_path=None,
            native_file_paths=None,
            release_readiness=None,
            error=message,
        )
