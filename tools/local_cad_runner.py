from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def build_run_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local SolidWorks CAD runner")
    parser.add_argument(
        "--input-json",
        help="Optional runner input payload using cad_runner_input_v2. When provided, it becomes the authoritative argument source.",
    )
    parser.add_argument(
        "--mechanism-type",
        default="torsion_rig",
        help="Requested native CAD family. Defaults to torsion_rig.",
    )
    parser.add_argument("--output", required=True, help="Target shaft .sldprt output path")
    parser.add_argument(
        "--clamp-output",
        help="Target clamp jaw .sldprt output path. Defaults beside --output.",
    )
    parser.add_argument(
        "--rod-output",
        help="Target connecting rod .sldprt output path for slider-crank runs.",
    )
    parser.add_argument(
        "--slider-output",
        help="Target slider block .sldprt output path for slider-crank runs.",
    )
    parser.add_argument(
        "--driver-output",
        help="Target driver gear .sldprt output path for combined runs.",
    )
    parser.add_argument(
        "--idler-output",
        help="Target idler gear .sldprt output path for gear-train runs.",
    )
    parser.add_argument(
        "--driven-output",
        help="Target output gear .sldprt output path for gear-train runs.",
    )
    parser.add_argument(
        "--assembly-output",
        help="Target assembly .sldasm output path. Defaults beside --output.",
    )
    parser.add_argument(
        "--step-output",
        help="Target assembly STEP output path. Defaults beside --assembly-output.",
    )
    parser.add_argument("--length-mm", type=float, help="Shaft length")
    parser.add_argument(
        "--diameter-mm",
        type=float,
        help="Shaft diameter",
    )
    parser.add_argument(
        "--jaw-length-mm",
        type=float,
        help="Clamp jaw overall length. Defaults from shaft diameter.",
    )
    parser.add_argument(
        "--jaw-width-mm",
        type=float,
        help="Clamp jaw overall width. Defaults from shaft diameter.",
    )
    parser.add_argument(
        "--jaw-thickness-mm",
        type=float,
        default=20.0,
        help="Clamp jaw thickness. Defaults to 20 mm.",
    )
    parser.add_argument(
        "--jaw-hole-diameter-mm",
        type=float,
        help="Clamp jaw hole diameter. Defaults to shaft diameter + 0.5 mm.",
    )
    parser.add_argument(
        "--crank-radius-mm",
        type=float,
        help="Slider-crank crank radius.",
    )
    parser.add_argument(
        "--crank-thickness-mm",
        type=float,
        help="Slider-crank crank thickness.",
    )
    parser.add_argument(
        "--bore-diameter-mm",
        type=float,
        help="Slider-crank crank center bore diameter.",
    )
    parser.add_argument(
        "--pin-diameter-mm",
        type=float,
        help="Slider-crank crank pin diameter.",
    )
    parser.add_argument(
        "--rod-length-mm",
        type=float,
        help="Slider-crank connecting rod length.",
    )
    parser.add_argument(
        "--rod-width-mm",
        type=float,
        help="Slider-crank connecting rod width.",
    )
    parser.add_argument(
        "--rod-thickness-mm",
        type=float,
        help="Slider-crank connecting rod thickness.",
    )
    parser.add_argument(
        "--big-end-diameter-mm",
        type=float,
        help="Slider-crank connecting rod big-end diameter.",
    )
    parser.add_argument(
        "--small-end-diameter-mm",
        type=float,
        help="Slider-crank connecting rod small-end diameter.",
    )
    parser.add_argument(
        "--slider-length-mm",
        type=float,
        help="Slider-crank slider block length.",
    )
    parser.add_argument(
        "--slider-width-mm",
        type=float,
        help="Slider-crank slider block width.",
    )
    parser.add_argument(
        "--slider-thickness-mm",
        type=float,
        help="Slider-crank slider block thickness.",
    )
    parser.add_argument(
        "--slider-hole-diameter-mm",
        type=float,
        help="Slider-crank slider block pin-hole diameter.",
    )
    parser.add_argument(
        "--driver-pitch-diameter-mm",
        type=float,
        help="Gear-train driver gear pitch diameter.",
    )
    parser.add_argument(
        "--driver-thickness-mm",
        type=float,
        help="Gear-train driver gear thickness.",
    )
    parser.add_argument(
        "--driver-bore-diameter-mm",
        type=float,
        help="Gear-train driver gear bore diameter.",
    )
    parser.add_argument(
        "--driver-tooth-count",
        type=float,
        help="Gear-train driver gear tooth count.",
    )
    parser.add_argument(
        "--idler-pitch-diameter-mm",
        type=float,
        help="Gear-train idler gear pitch diameter.",
    )
    parser.add_argument(
        "--idler-thickness-mm",
        type=float,
        help="Gear-train idler gear thickness.",
    )
    parser.add_argument(
        "--idler-bore-diameter-mm",
        type=float,
        help="Gear-train idler gear bore diameter.",
    )
    parser.add_argument(
        "--idler-tooth-count",
        type=float,
        help="Gear-train idler gear tooth count.",
    )
    parser.add_argument(
        "--driven-pitch-diameter-mm",
        type=float,
        help="Gear-train output gear pitch diameter.",
    )
    parser.add_argument(
        "--driven-thickness-mm",
        type=float,
        help="Gear-train output gear thickness.",
    )
    parser.add_argument(
        "--driven-bore-diameter-mm",
        type=float,
        help="Gear-train output gear bore diameter.",
    )
    parser.add_argument(
        "--driven-tooth-count",
        type=float,
        help="Gear-train output gear tooth count.",
    )
    parser.add_argument(
        "--driver-idler-center-distance-mm",
        type=float,
        help="Gear-train center distance between driver and idler gears.",
    )
    parser.add_argument(
        "--idler-driven-center-distance-mm",
        type=float,
        help="Gear-train center distance between idler and output gears.",
    )
    parser.add_argument(
        "--mate-strategy",
        default="basic_alignment",
        help="Requested assembly mate strategy.",
    )
    parser.add_argument(
        "--visible",
        action="store_true",
        help="Show the SolidWorks UI while running",
    )
    return parser


def resolve_output_paths(
    mechanism_type: str,
    output_path: Path,
    clamp_output: str | None,
    rod_output: str | None,
    slider_output: str | None,
    driver_output: str | None,
    idler_output: str | None,
    driven_output: str | None,
    assembly_output: str | None,
    step_output: str | None,
) -> dict[str, Path]:
    base_dir = output_path.parent
    assembly_path = (
        Path(assembly_output).resolve()
        if assembly_output
        else base_dir / "torsion_machine_assembly.sldasm"
    )
    if mechanism_type == "gear_train":
        return {
            "shaft": output_path,
            "clamp": Path(idler_output).resolve()
            if idler_output
            else base_dir / "idler_gear.sldprt",
            "output_gear": Path(driven_output).resolve()
            if driven_output
            else base_dir / "output_gear.sldprt",
            "assembly": assembly_path
            if assembly_output
            else base_dir / "gear_train_assembly.sldasm",
            "step": Path(step_output).resolve()
            if step_output
            else base_dir / "assembly.step",
        }
    if mechanism_type == "slider_crank_with_gear_train":
        return {
            "shaft": output_path,
            "clamp": Path(rod_output).resolve()
            if rod_output
            else base_dir / "connecting_rod.sldprt",
            "slider": Path(slider_output).resolve()
            if slider_output
            else base_dir / "slider_block.sldprt",
            "driver_gear": Path(driver_output).resolve()
            if driver_output
            else base_dir / "driver_gear.sldprt",
            "idler_gear": Path(idler_output).resolve()
            if idler_output
            else base_dir / "idler_gear.sldprt",
            "output_gear": Path(driven_output).resolve()
            if driven_output
            else base_dir / "output_gear.sldprt",
            "assembly": assembly_path
            if assembly_output
            else base_dir / "slider_crank_gear_train_assembly.sldasm",
            "step": Path(step_output).resolve()
            if step_output
            else base_dir / "assembly.step",
        }
    if mechanism_type == "slider_crank":
        return {
            "shaft": output_path,
            "clamp": Path(rod_output).resolve() if rod_output else base_dir / "connecting_rod.sldprt",
            "slider": Path(slider_output).resolve() if slider_output else base_dir / "slider_block.sldprt",
            "assembly": assembly_path
            if assembly_output
            else base_dir / "slider_crank_assembly.sldasm",
            "step": Path(step_output).resolve()
            if step_output
            else base_dir / "assembly.step",
        }
    return {
        "shaft": output_path,
        "clamp": Path(clamp_output).resolve()
        if clamp_output
        else base_dir / "clamp_jaw.sldprt",
        "assembly": assembly_path,
        "step": Path(step_output).resolve()
        if step_output
        else assembly_path.with_suffix(".step"),
    }


def load_runner_input_payload(path: Path) -> dict[str, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not parse runner input payload: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Runner input payload must be a JSON object.")
    if str(payload.get("schema_version", "")).strip() != "cad_runner_input_v2":
        raise ValueError(
            "Runner input payload must use schema_version cad_runner_input_v2."
        )
    return payload


def apply_runner_input_payload(
    args: argparse.Namespace,
    payload: dict[str, object],
) -> argparse.Namespace:
    argument_overrides = payload.get("command_arguments", {})
    if not isinstance(argument_overrides, dict):
        raise ValueError("Runner input payload must include command_arguments.")
    mechanism_type = str(payload.get("mechanism_type", "")).strip()
    if mechanism_type:
        args.mechanism_type = mechanism_type
    for key, value in argument_overrides.items():
        if hasattr(args, key):
            setattr(args, key, value)
    return args


def make_warning(
    code: str,
    severity: str,
    message: str,
    source: str = "local_cad_runner",
    related_artifact: str | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "code": code,
        "severity": severity,
        "message": message,
        "source": source,
    }
    if related_artifact:
        payload["related_artifact"] = related_artifact
    return payload


def warning_from_text(
    message: str,
    related_artifact: str | None = None,
    source: str = "local_cad_runner",
) -> dict[str, object]:
    normalized_message = str(message).strip()
    lowered = normalized_message.lower()
    code = "CAD_RUNTIME_WARNING"
    severity = "warning"

    if "pdf export" in lowered:
        code = "PDF_EXPORT_NOT_IMPLEMENTED"
        severity = "info"
    elif "saveas3 returned a non-success value" in lowered:
        code = "SAVE_RETURN_VALUE_WARNING"
        severity = "warning"
    elif "requested mate strategy" in lowered:
        code = "MATE_STRATEGY_FALLBACK"
        severity = "warning"
    elif "reference axis" in lowered and "rename" in lowered:
        code = "REFERENCE_AXIS_RENAME_WARNING"
        severity = "info"
    elif "reference axis" in lowered:
        code = "REFERENCE_AXIS_WARNING"
        severity = "warning"
    elif "concentric mate attempt failed" in lowered:
        code = "CONCENTRIC_MATE_WARNING"
        severity = "warning"
    elif "supplemental plane mate" in lowered:
        code = "SUPPLEMENTAL_MATE_WARNING"
        severity = "warning"
    elif "partial alignment" in lowered or "basic alignment" in lowered:
        code = "ASSEMBLY_PARTIAL_ALIGNMENT"
        severity = "warning"

    return make_warning(
        code=code,
        severity=severity,
        message=normalized_message,
        source=source,
        related_artifact=related_artifact,
    )


def normalize_warning_objects(
    warnings: list[object],
    source: str = "local_cad_runner",
) -> list[dict[str, object]]:
    normalized: list[dict[str, object]] = []
    for item in warnings:
        if isinstance(item, dict):
            code = str(item.get("code", "CAD_RUNTIME_WARNING")).strip() or "CAD_RUNTIME_WARNING"
            severity = str(item.get("severity", "warning")).strip() or "warning"
            message = str(item.get("message", "")).strip()
            warning_source = str(item.get("source", source)).strip() or source
            related_artifact = str(item.get("related_artifact", "")).strip() or None
            normalized.append(
                make_warning(
                    code=code,
                    severity=severity,
                    message=message,
                    source=warning_source,
                    related_artifact=related_artifact,
                )
            )
        else:
            normalized.append(
                warning_from_text(
                    message=str(item),
                    source=source,
                )
            )
    return normalized


def summarize_warning_severity(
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


def dedupe_strings(values: list[str]) -> list[str]:
    deduped: list[str] = []
    for item in values:
        if item and item not in deduped:
            deduped.append(item)
    return deduped


def derive_release_governance(
    assembly_status: str,
    post_mate_validation_status: str,
    warnings: list[dict[str, object]],
    floating_components_detected: int,
    repair_attempted: bool,
    repair_succeeded: bool,
) -> tuple[dict[str, object], list[str], str]:
    warning_summary = summarize_warning_severity(warnings)
    release_blockers: list[str] = []

    if warning_summary["has_blocking_warning"]:
        release_blockers.append("BLOCKING_WARNING_PRESENT")
    if assembly_status != "full_basic_mate":
        release_blockers.append("ASSEMBLY_ALIGNMENT_INCOMPLETE")
    if post_mate_validation_status == "failed":
        release_blockers.append("POST_MATE_VALIDATION_FAILED")
    elif post_mate_validation_status == "warning":
        release_blockers.append("POST_MATE_VALIDATION_WARNING")
    if floating_components_detected > 0:
        release_blockers.append("FLOATING_COMPONENTS_PRESENT")
    if repair_attempted and not repair_succeeded:
        release_blockers.append("MATE_REPAIR_FAILED")

    release_blockers = dedupe_strings(release_blockers)
    if warning_summary["has_blocking_warning"] or post_mate_validation_status == "failed":
        release_readiness = "not_release_ready"
    elif assembly_status == "full_basic_mate" and not release_blockers:
        release_readiness = "release_ready"
    elif assembly_status == "partial_alignment_only":
        release_readiness = "review_only"
    else:
        release_readiness = "not_release_ready"

    return warning_summary, release_blockers, release_readiness


def is_pdf_export_enabled() -> bool:
    enable_pdf = os.environ.get("SOLIDWORKS_ENABLE_PDF_EXPORT", "").strip().lower()
    return enable_pdf in {"1", "true", "yes", "on"}


def attempt_pdf_export(
    model,
    pdf_output_path: Path,
    description: str,
) -> dict[str, object]:
    if not is_pdf_export_enabled():
        return {
            "attempted": False,
            "succeeded": False,
            "file": "",
            "warnings": [
                make_warning(
                    code="PDF_EXPORT_NOT_AVAILABLE",
                    severity="info",
                    message=(
                        "PDF review export is not enabled in this environment; review bundle "
                        "falls back to native CAD, STEP, BOM, and packets."
                    ),
                    source="local_cad_runner",
                    related_artifact=pdf_output_path.name,
                )
            ],
            "limitations": [
                "PDF review export is optional in the current policy and is not enabled in this environment.",
            ],
            "runtime_note": (
                "Set SOLIDWORKS_ENABLE_PDF_EXPORT=1 to let the runner attempt real PDF "
                "exports on supported SolidWorks installations."
            ),
        }

    try:
        saved = model.SaveAs3(str(pdf_output_path), 0, 0)
    except Exception as exc:
        return {
            "attempted": True,
            "succeeded": False,
            "file": "",
            "warnings": [
                make_warning(
                    code="PDF_EXPORT_FAILED",
                    severity="warning",
                    message=f"SolidWorks raised an exception while exporting {description}: {exc}",
                    source="local_cad_runner",
                    related_artifact=pdf_output_path.name,
                )
            ],
            "limitations": [
                f"PDF export for {description} failed at runtime; reviewers should rely on native CAD and STEP artifacts instead.",
            ],
            "runtime_note": f"SaveAs3 exception while exporting {description}: {exc}",
        }

    if pdf_output_path.exists():
        warnings: list[dict[str, object]] = []
        runtime_note = f"SolidWorks attempted PDF export for {description}."
        if not saved:
            warnings.append(
                make_warning(
                    code="PDF_SAVE_RETURN_WARNING",
                    severity="warning",
                    message=(
                        f"SolidWorks SaveAs3 returned a non-success value for {pdf_output_path.name}, "
                        "but the PDF file exists and was accepted."
                    ),
                    source="local_cad_runner",
                    related_artifact=pdf_output_path.name,
                )
            )
            runtime_note = (
                f"SolidWorks SaveAs3 reported a non-success return value for {description}, "
                "but the generated PDF file exists."
            )
        return {
            "attempted": True,
            "succeeded": True,
            "file": pdf_output_path.name,
            "warnings": warnings,
            "limitations": [],
            "runtime_note": runtime_note,
        }

    return {
        "attempted": True,
        "succeeded": False,
        "file": "",
        "warnings": [
            make_warning(
                code="PDF_EXPORT_FAILED",
                severity="warning",
                message=f"SolidWorks did not create the expected PDF file for {description}.",
                source="local_cad_runner",
                related_artifact=pdf_output_path.name,
            )
        ],
        "limitations": [
            f"PDF export for {description} was attempted but no file was created.",
        ],
        "runtime_note": f"No PDF file was created for {description}.",
    }


def derive_pdf_export_metadata(
    pdf_results: list[dict[str, object]],
) -> tuple[
    bool,
    bool,
    list[str],
    str,
    list[dict[str, object]],
    list[str],
    list[str],
]:
    attempted = any(bool(result.get("attempted")) for result in pdf_results)
    pdf_files = [
        str(result.get("file", "")).strip()
        for result in pdf_results
        if bool(result.get("succeeded")) and str(result.get("file", "")).strip()
    ]
    warnings = normalize_warning_objects(
        [
            warning
            for result in pdf_results
            for warning in list(result.get("warnings", []))
        ],
        source="local_cad_runner",
    )
    limitations = dedupe_strings(
        [
            str(item).strip()
            for result in pdf_results
            for item in list(result.get("limitations", []))
            if str(item).strip()
        ]
    )
    runtime_notes = dedupe_strings(
        [
            str(result.get("runtime_note", "")).strip()
            for result in pdf_results
            if str(result.get("runtime_note", "")).strip()
        ]
    )

    if not attempted:
        status = "pdf_export_not_available"
    elif pdf_files and len(pdf_files) == len(pdf_results):
        status = "full_pdf_package"
    elif pdf_files:
        status = "partial_pdf_package"
    else:
        status = "pdf_export_failed"

    succeeded = status == "full_pdf_package"
    return attempted, succeeded, pdf_files, status, warnings, limitations, runtime_notes


def write_manifest(
    output_dir: Path,
    runner_name: str,
    backend_type: str,
    status: str,
    parameters_used: dict[str, object],
    shaft_file: str,
    clamp_file: str,
    assembly_file: str,
    assembly_status: str,
    mate_attempted: bool,
    mate_succeeded: bool,
    mate_count: int,
    floating_components_detected: int,
    post_mate_validation_status: str,
    release_readiness: str,
    warnings: list[dict[str, object]],
    warning_severity_summary: dict[str, object],
    failed_mate_details: list[dict[str, object]],
    floating_component_hints: list[str],
    release_blockers: list[str],
    post_mate_verification_run: bool,
    floating_component_details: list[dict[str, object]],
    underconstrained_component_hints: list[object],
    mate_attempt_summary: dict[str, object],
    mate_failure_summary: list[dict[str, object]],
    repair_attempted: bool,
    repair_succeeded: bool,
    pdf_export_attempted: bool,
    pdf_export_succeeded: bool,
    pdf_files: list[str],
    pdf_export_status: str,
    pdf_export_warnings: list[dict[str, object]],
    pdf_limitations: list[str],
    pdf_runtime_notes: list[str],
    exported_files: list[str] | None = None,
    generated_files: list[str] | None = None,
    stdout_log: str = "runner_stdout.log",
    stderr_log: str = "runner_stderr.log",
    error_message: str = "",
    extra_fields: dict[str, object] | None = None,
) -> None:
    manifest_path = output_dir / "cad_manifest.json"
    payload = {
        "runner_name": runner_name,
        "backend_type": backend_type,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "generated_files": generated_files or [shaft_file, clamp_file, assembly_file],
        "shaft_file": shaft_file,
        "clamp_file": clamp_file,
        "assembly_file": assembly_file,
        "parameters_used": parameters_used,
        "mate_attempted": mate_attempted,
        "mate_succeeded": mate_succeeded,
        "mate_count": mate_count,
        "floating_components_detected": floating_components_detected,
        "post_mate_verification_run": post_mate_verification_run,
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
        "assembly_status": assembly_status,
        "warnings": warnings,
        "warning_severity_summary": warning_severity_summary,
        "failed_mate_details": failed_mate_details,
        "floating_component_hints": floating_component_hints,
        "exported_files": exported_files or [],
        "stdout_log": stdout_log,
        "stderr_log": stderr_log,
        "output_file": shaft_file,
    }
    if error_message:
        payload["error_message"] = error_message
    if extra_fields:
        payload.update(extra_fields)
    manifest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def resolve_part_template_path() -> tuple[Path | None, str]:
    template_value = os.environ.get("SOLIDWORKS_PART_TEMPLATE", "").strip()
    if not template_value:
        return None, "SOLIDWORKS_PART_TEMPLATE is missing."
    template_path = Path(template_value).expanduser()
    if not template_path.exists():
        return None, f"SOLIDWORKS_PART_TEMPLATE does not exist: {template_path}"
    return template_path, ""


def resolve_assembly_template_path(
    part_template_path: Path | None,
) -> tuple[Path | None, str]:
    template_value = os.environ.get("SOLIDWORKS_ASSEMBLY_TEMPLATE", "").strip()
    if template_value:
        template_path = Path(template_value).expanduser()
        if not template_path.exists():
            return (
                None,
                f"SOLIDWORKS_ASSEMBLY_TEMPLATE does not exist: {template_path}",
            )
        return template_path, ""

    if part_template_path is None:
        return None, "A valid part template is required before resolving assembly template."

    parent_dir = part_template_path.parent
    preferred_names = [
        "Assembly.asmdot",
        "assembly.asmdot",
        "Assembly.ASMDOT",
        "assembly.ASMDOT",
    ]
    for name in preferred_names:
        candidate = parent_dir / name
        if candidate.exists():
            return candidate, ""

    candidates = sorted(parent_dir.glob("*.asmdot"))
    if candidates:
        return candidates[0], ""

    return (
        None,
        "Could not find an assembly template. Set SOLIDWORKS_ASSEMBLY_TEMPLATE or place an .asmdot beside the part template.",
    )


def import_solidworks_modules():
    try:
        import pythoncom  # type: ignore
        import win32com.client  # type: ignore
    except ImportError as exc:
        return None, None, f"pywin32 import failed: {exc}"
    return pythoncom, win32com.client, ""


def check_solidworks_com() -> tuple[bool, str]:
    pythoncom, win32_client, error = import_solidworks_modules()
    if error:
        return False, error

    sw_app = None
    try:  # pragma: no cover - depends on SolidWorks install
        pythoncom.CoInitialize()
        sw_app = win32_client.Dispatch("SldWorks.Application")
        if sw_app is None:
            return False, "SolidWorks COM dispatch returned no application object."
        return True, "SolidWorks COM attach/create succeeded."
    except Exception as exc:
        return False, f"SolidWorks COM attach/create failed: {exc}"
    finally:  # pragma: no cover - depends on SolidWorks install
        if sw_app is not None:
            try:
                sw_app.ExitApp()
            except Exception:
                pass
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass


def run_health_check() -> int:
    checks: list[tuple[str, bool, str]] = []

    pythoncom, _, import_error = import_solidworks_modules()
    checks.append(
        (
            "pywin32 import",
            not bool(import_error),
            import_error or "pywin32 import succeeded.",
        )
    )

    part_template_path, part_template_error = resolve_part_template_path()
    checks.append(
        (
            "template path configured",
            not bool(part_template_error),
            part_template_error or f"Template path found: {part_template_path}",
        )
    )

    assembly_template_path, assembly_template_error = resolve_assembly_template_path(
        part_template_path
    )
    checks.append(
        (
            "assembly template configured",
            not bool(assembly_template_error),
            assembly_template_error
            or f"Assembly template found: {assembly_template_path}",
        )
    )

    com_ok, com_message = check_solidworks_com()
    checks.append(("SolidWorks COM attach/create", com_ok, com_message))

    all_passed = True
    for label, passed, detail in checks:
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"[{status}] {label}: {detail}")

    if pythoncom is not None:
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass

    return 0 if all_passed else 1


def create_crank_disk_part(
    sw_app,
    template_path: Path,
    output_path: Path,
    crank_radius_mm: float,
    crank_thickness_mm: float,
    bore_diameter_mm: float,
    pin_diameter_mm: float,
    pdf_output_path: Path,
) -> tuple[list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError("SolidWorks could not create a new crank disk part document.")

    try:
        sketch_manager = model.SketchManager
        feature_manager = model.FeatureManager
        outer_radius_mm = max(crank_radius_mm * 1.35, pin_diameter_mm * 1.6, bore_diameter_mm * 1.6)
        outer_radius_m = outer_radius_mm / 2000.0
        bore_radius_m = bore_diameter_mm / 2000.0
        pin_radius_m = pin_diameter_mm / 2000.0
        crank_radius_m = crank_radius_mm / 1000.0
        thickness_m = crank_thickness_mm / 1000.0

        sketch_manager.InsertSketch(True)
        sketch_manager.CreateCircleByRadius(0.0, 0.0, 0.0, outer_radius_m)
        sketch_manager.CreateCircleByRadius(0.0, 0.0, 0.0, bore_radius_m)
        sketch_manager.CreateCircleByRadius(crank_radius_m, 0.0, 0.0, pin_radius_m)
        sketch_manager.InsertSketch(True)

        feature = feature_manager.FeatureExtrusion2(
            True,
            False,
            False,
            0,
            0,
            thickness_m,
            0.0,
            False,
            False,
            False,
            False,
            0.0,
            0.0,
            False,
            False,
            False,
            False,
            True,
            True,
            True,
            0,
            0,
            False,
        )
        if feature is None:
            raise RuntimeError("SolidWorks failed to extrude the crank disk.")

        warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="slider-crank crank disk part",
        )
        save_metadata["pdf_export"] = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="crank review PDF",
        )
        return warnings, save_metadata
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def create_gear_part(
    sw_app,
    template_path: Path,
    output_path: Path,
    pitch_diameter_mm: float,
    thickness_mm: float,
    bore_diameter_mm: float,
    tooth_count: float,
    pdf_output_path: Path,
) -> tuple[list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError(
            f"SolidWorks could not create a new gear part document for {output_path.name}."
        )

    try:
        sketch_manager = model.SketchManager
        feature_manager = model.FeatureManager
        outer_radius_mm = max(pitch_diameter_mm * 0.55, bore_diameter_mm * 1.8)
        outer_radius_m = outer_radius_mm / 2000.0
        bore_radius_m = bore_diameter_mm / 2000.0
        thickness_m = thickness_mm / 1000.0

        sketch_manager.InsertSketch(True)
        sketch_manager.CreateCircleByRadius(0.0, 0.0, 0.0, outer_radius_m)
        sketch_manager.CreateCircleByRadius(0.0, 0.0, 0.0, bore_radius_m)
        sketch_manager.InsertSketch(True)

        feature = feature_manager.FeatureExtrusion2(
            True,
            False,
            False,
            0,
            0,
            thickness_m,
            0.0,
            False,
            False,
            False,
            False,
            0.0,
            0.0,
            False,
            False,
            False,
            False,
            True,
            True,
            True,
            0,
            0,
            False,
        )
        if feature is None:
            raise RuntimeError(
                f"SolidWorks failed to extrude the placeholder gear disk for {output_path.name}."
            )

        axis_warnings = create_reference_axis(
            model=model,
            axis_name="ShaftMateAxis",
        )
        warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description=f"gear part {output_path.stem}",
        )
        save_metadata["pdf_export"] = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description=f"{output_path.stem} review PDF",
        )
        save_metadata["geometry_mode"] = "placeholder_disk_native"
        save_metadata["tooth_count"] = tooth_count
        return [
            "Gear-train native first pass uses cylindrical gear placeholders; involute tooth geometry is deferred.",
            f"{output_path.stem} preserves pitch diameter and bore metadata, but tooth mesh validation is not implemented yet.",
            *axis_warnings,
            *warnings,
        ], save_metadata
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def _create_detailed_connecting_rod_part(
    sw_app,
    template_path: Path,
    output_path: Path,
    rod_length_mm: float,
    rod_width_mm: float,
    rod_thickness_mm: float,
    big_end_diameter_mm: float,
    small_end_diameter_mm: float,
    pdf_output_path: Path,
) -> tuple[list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError("SolidWorks could not create a new connecting rod part document.")

    try:
        warnings: list[str] = []
        sketch_manager = model.SketchManager
        feature_manager = model.FeatureManager
        rod_length_m = rod_length_mm / 1000.0
        thickness_m = rod_thickness_mm / 1000.0
        big_end_hole_radius_m = big_end_diameter_mm / 2000.0
        small_end_hole_radius_m = small_end_diameter_mm / 2000.0
        requested_half_width_m = rod_width_mm / 2000.0
        clearance_m = 0.003
        half_width_m = max(
            requested_half_width_m,
            big_end_hole_radius_m + clearance_m,
            small_end_hole_radius_m + clearance_m,
        )
        left_margin_m = max(big_end_hole_radius_m * 1.5, half_width_m)
        right_margin_m = max(small_end_hole_radius_m * 1.5, half_width_m)
        body_length_m = rod_length_m + left_margin_m + right_margin_m
        left_hole_center_x_m = left_margin_m
        right_hole_center_x_m = left_margin_m + rod_length_m

        sketch_manager.InsertSketch(True)
        sketch_manager.CreateCenterRectangle(
            body_length_m / 2.0,
            0.0,
            0.0,
            body_length_m,
            half_width_m,
            0.0,
        )
        sketch_manager.CreateCircleByRadius(
            left_hole_center_x_m,
            0.0,
            0.0,
            big_end_hole_radius_m,
        )
        sketch_manager.CreateCircleByRadius(
            right_hole_center_x_m,
            0.0,
            0.0,
            small_end_hole_radius_m,
        )
        sketch_manager.InsertSketch(True)
        try:
            model.EditRebuild3()
        except Exception:
            pass

        feature = feature_manager.FeatureExtrusion2(
            True,
            False,
            False,
            0,
            0,
            thickness_m,
            0.0,
            False,
            False,
            False,
            False,
            0.0,
            0.0,
            False,
            False,
            False,
            False,
            True,
            True,
            True,
            0,
            0,
            False,
        )
        if feature is None:
            raise RuntimeError("SolidWorks failed to extrude the detailed connecting rod profile.")

        axis_warnings = create_reference_axis(
            model=model,
            axis_name="ClampMateAxis",
        )
        warnings.extend(axis_warnings)
        warnings.append(
            "Native slider-crank connecting rod used the detailed dual-hole first-pass profile."
        )
        save_warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="slider-crank connecting rod part",
        )
        warnings.extend(save_warnings)
        save_metadata["pdf_export"] = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="rod review PDF",
        )
        save_metadata["geometry_mode"] = "detailed_native"
        return warnings, save_metadata
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def create_connecting_rod_part(
    sw_app,
    template_path: Path,
    output_path: Path,
    rod_length_mm: float,
    rod_width_mm: float,
    rod_thickness_mm: float,
    big_end_diameter_mm: float,
    small_end_diameter_mm: float,
    pdf_output_path: Path,
) -> tuple[list[str], dict[str, object]]:
    try:
        return _create_detailed_connecting_rod_part(
            sw_app=sw_app,
            template_path=template_path,
            output_path=output_path,
            rod_length_mm=rod_length_mm,
            rod_width_mm=rod_width_mm,
            rod_thickness_mm=rod_thickness_mm,
            big_end_diameter_mm=big_end_diameter_mm,
            small_end_diameter_mm=small_end_diameter_mm,
            pdf_output_path=pdf_output_path,
        )
    except RuntimeError as exc:
        fallback_reason = str(exc)
    simplified_width_mm = max(
        rod_width_mm,
        big_end_diameter_mm + 6.0,
        small_end_diameter_mm + 6.0,
    )
    simplified_hole_diameter_mm = max(4.0, min(big_end_diameter_mm, small_end_diameter_mm))
    warnings, save_metadata = create_clamp_jaw_part(
        sw_app=sw_app,
        template_path=template_path,
        output_path=output_path,
        jaw_length_mm=rod_length_mm,
        jaw_width_mm=simplified_width_mm,
        jaw_thickness_mm=rod_thickness_mm,
        jaw_hole_diameter_mm=simplified_hole_diameter_mm,
        pdf_output_path=pdf_output_path,
    )
    save_metadata["geometry_mode"] = "stable_fallback"
    save_metadata["fallback_reason"] = fallback_reason
    return [
        f"Detailed connecting rod path failed and runner fell back to the stable clamp-like geometry path: {fallback_reason}",
        "Native slider-crank connecting rod currently reuses the stable clamp-like part path; big-end and small-end detail are deferred to a later geometry hardening pass.",
        *warnings,
    ], save_metadata


def create_slider_block_part(
    sw_app,
    template_path: Path,
    output_path: Path,
    slider_length_mm: float,
    slider_width_mm: float,
    slider_thickness_mm: float,
    pin_hole_diameter_mm: float,
    pdf_output_path: Path,
) -> tuple[list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError("SolidWorks could not create a new slider block part document.")

    try:
        sketch_manager = model.SketchManager
        feature_manager = model.FeatureManager
        half_length_m = slider_length_mm / 2000.0
        half_width_m = slider_width_mm / 2000.0
        thickness_m = slider_thickness_mm / 1000.0
        hole_radius_m = pin_hole_diameter_mm / 2000.0

        sketch_manager.InsertSketch(True)
        sketch_manager.CreateCenterRectangle(
            0.0,
            0.0,
            0.0,
            half_length_m,
            half_width_m,
            0.0,
        )
        sketch_manager.CreateCircleByRadius(0.0, 0.0, 0.0, hole_radius_m)
        sketch_manager.InsertSketch(True)

        feature = feature_manager.FeatureExtrusion2(
            True,
            False,
            False,
            0,
            0,
            thickness_m,
            0.0,
            False,
            False,
            False,
            False,
            0.0,
            0.0,
            False,
            False,
            False,
            False,
            True,
            True,
            True,
            0,
            0,
            False,
        )
        if feature is None:
            raise RuntimeError("SolidWorks failed to extrude the slider block.")

        warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="slider block part",
        )
        save_metadata["pdf_export"] = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="slider review PDF",
        )
        return warnings, save_metadata
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def create_shaft_part(
    sw_app,
    template_path: Path,
    output_path: Path,
    shaft_length_mm: float,
    shaft_diameter_mm: float,
    pdf_output_path: Path,
) -> tuple[list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError("SolidWorks could not create a new shaft part document.")

    try:
        sketch_manager = model.SketchManager
        feature_manager = model.FeatureManager
        radius_m = shaft_diameter_mm / 2000.0
        length_m = shaft_length_mm / 1000.0

        sketch_manager.InsertSketch(True)
        sketch_manager.CreateCircleByRadius(0.0, 0.0, 0.0, radius_m)
        sketch_manager.InsertSketch(True)

        feature = feature_manager.FeatureExtrusion2(
            True,
            False,
            False,
            0,
            0,
            length_m,
            0.0,
            False,
            False,
            False,
            False,
            0.0,
            0.0,
            False,
            False,
            False,
            False,
            True,
            True,
            True,
            0,
            0,
            False,
        )
        if feature is None:
            raise RuntimeError("SolidWorks failed to extrude the torsion shaft.")

        axis_warnings = create_reference_axis(
            model=model,
            axis_name="ShaftMateAxis",
        )
        warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="torsion shaft part",
        )
        save_metadata["pdf_export"] = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="shaft review PDF",
        )
        return [*axis_warnings, *warnings], save_metadata
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def create_clamp_jaw_part(
    sw_app,
    template_path: Path,
    output_path: Path,
    jaw_length_mm: float,
    jaw_width_mm: float,
    jaw_thickness_mm: float,
    jaw_hole_diameter_mm: float,
    pdf_output_path: Path,
) -> tuple[list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError("SolidWorks could not create a new clamp jaw part document.")

    try:
        sketch_manager = model.SketchManager
        feature_manager = model.FeatureManager

        half_length_m = jaw_length_mm / 2000.0
        half_width_m = jaw_width_mm / 2000.0
        thickness_m = jaw_thickness_mm / 1000.0
        hole_radius_m = jaw_hole_diameter_mm / 2000.0

        sketch_manager.InsertSketch(True)
        sketch_manager.CreateCenterRectangle(
            0.0,
            0.0,
            0.0,
            half_length_m,
            half_width_m,
            0.0,
        )
        sketch_manager.CreateCircleByRadius(0.0, 0.0, 0.0, hole_radius_m)
        sketch_manager.InsertSketch(True)

        feature = feature_manager.FeatureExtrusion2(
            True,
            False,
            False,
            0,
            0,
            thickness_m,
            0.0,
            False,
            False,
            False,
            False,
            0.0,
            0.0,
            False,
            False,
            False,
            False,
            True,
            True,
            True,
            0,
            0,
            False,
        )
        if feature is None:
            raise RuntimeError("SolidWorks failed to extrude the clamp jaw.")

        axis_warnings = create_reference_axis(
            model=model,
            axis_name="ClampMateAxis",
        )
        warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="clamp jaw part",
        )
        save_metadata["pdf_export"] = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="clamp review PDF",
        )
        return [*axis_warnings, *warnings], save_metadata
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def create_reference_axis(model, axis_name: str) -> list[str]:
    warnings: list[str] = []
    try:
        extension = model.Extension
        feature_manager = model.FeatureManager
        model.ClearSelection2(True)
        selected_front = _select_by_id2(extension, "Front Plane", "PLANE", False)
        selected_right = _select_by_id2(extension, "Right Plane", "PLANE", True)
        if not selected_front or not selected_right:
            return [f"Could not select planes to create reference axis {axis_name}."]
        axis_feature, signature_used, axis_error = _try_insert_reference_axis_feature(
            feature_manager
        )
        model.ClearSelection2(True)
        if axis_feature is None:
            detail = axis_error or "SolidWorks did not create the requested axis feature."
            return [f"Reference axis {axis_name} creation failed: {detail}"]
        if signature_used and signature_used not in {"InsertAxis2(1)", "InsertAxis2(True)"}:
            warnings.append(
                f"Reference axis {axis_name} was created using COM fallback signature {signature_used}."
            )
        try:
            axis_feature.Name = axis_name
        except Exception:
            warnings.append(
                f"Reference axis {axis_name} was created but could not be renamed."
            )
    except Exception as exc:
        warnings.append(f"Reference axis {axis_name} creation failed: {exc}")
    return warnings


def _try_insert_reference_axis_feature(feature_manager):
    last_error = ""
    candidate_calls: list[tuple[str, object]] = []

    if hasattr(feature_manager, "InsertAxis2"):
        candidate_calls.extend(
            [
                ("InsertAxis2(1)", lambda: feature_manager.InsertAxis2(1)),
                ("InsertAxis2(True)", lambda: feature_manager.InsertAxis2(True)),
                ("InsertAxis2()", lambda: feature_manager.InsertAxis2()),
            ]
        )
    if hasattr(feature_manager, "InsertAxis"):
        candidate_calls.append(("InsertAxis()", lambda: feature_manager.InsertAxis()))

    for label, candidate in candidate_calls:
        try:
            axis_feature = candidate()
            if axis_feature is not None:
                return axis_feature, label, ""
        except Exception as exc:
            last_error = f"{label} failed: {exc}"

    if not candidate_calls:
        last_error = "No supported reference-axis creation API was available on the current SolidWorks COM object."
    return None, "", last_error


def _build_byref_i4_holder():
    pythoncom, win32_client, error = import_solidworks_modules()
    if error:
        return None
    try:
        return win32_client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    except Exception:
        return None


def _read_holder_value(holder) -> int | None:
    if holder is None:
        return None
    value = getattr(holder, "value", None)
    if value is None:
        try:
            value = holder[0]
        except Exception:
            return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _normalize_mate_result(result):
    if isinstance(result, tuple):
        for item in result:
            if item is not None:
                return item
        return None
    return result


def _build_empty_dispatch_holder():
    pythoncom, win32_client, error = import_solidworks_modules()
    if error:
        return None
    callout = getattr(pythoncom, "Nothing", None)
    if callout is not None:
        return callout
    try:
        return win32_client.VARIANT(pythoncom.VT_DISPATCH, None)
    except Exception:
        return None


def _select_by_id2(
    extension,
    target: str,
    entity_type: str,
    append: bool,
):
    return extension.SelectByID2(
        target,
        entity_type,
        0.0,
        0.0,
        0.0,
        append,
        0,
        _build_empty_dispatch_holder(),
        0,
    )


def try_add_selected_mate(model, mate_type: int) -> tuple[bool, str]:
    last_error = ""
    candidate_calls: list[tuple[str, object, object | None]] = []

    if hasattr(model, "AddMate5"):
        byref_holder = _build_byref_i4_holder()
        if byref_holder is not None:
            candidate_calls.append(
                (
                    "AddMate5(byref_i4)",
                    lambda holder=byref_holder: model.AddMate5(
                        mate_type,
                        0,
                        0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0,
                        0,
                        0,
                        holder,
                    ),
                    byref_holder,
                )
            )
        candidate_calls.append(
            (
                "AddMate5(legacy_zero_status)",
                lambda: model.AddMate5(
                    mate_type,
                    0,
                    0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0,
                    0,
                    0,
                    0,
                ),
                None,
            )
        )

    if hasattr(model, "AddMate3"):
        byref_holder = _build_byref_i4_holder()
        if byref_holder is not None:
            candidate_calls.append(
                (
                    "AddMate3(byref_i4)",
                    lambda holder=byref_holder: model.AddMate3(
                        mate_type,
                        0,
                        0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0,
                        holder,
                    ),
                    byref_holder,
                )
            )
        candidate_calls.append(
            (
                "AddMate3(legacy_zero_status)",
                lambda: model.AddMate3(
                    mate_type,
                    0,
                    0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0,
                    0,
                ),
                None,
            )
        )

    for label, candidate, error_holder in candidate_calls:
        try:
            result = _normalize_mate_result(candidate())
            if result is not None:
                return True, ""
            error_status = _read_holder_value(error_holder)
            if error_status is not None and error_status != 0:
                last_error = f"{label} returned mate error status {error_status}."
            else:
                last_error = f"{label} did not return a mate feature."
        except Exception as exc:
            error_status = _read_holder_value(error_holder)
            if error_status is not None and error_status != 0:
                last_error = (
                    f"{label} failed with mate error status {error_status}: {exc}"
                )
            else:
                last_error = f"{label} failed: {exc}"
    return False, last_error or "SolidWorks did not return a mate feature."


def _attempt_model_rebuild(model) -> None:
    try:
        model.EditRebuild3()
    except Exception:
        pass


def _resolve_component_selection_id(
    component,
    fallback_component_name: str,
    assembly_name: str,
) -> str:
    candidate_values: list[str] = []
    for attribute_name in ("Name2", "Name"):
        value = str(getattr(component, attribute_name, "")).strip()
        if value:
            candidate_values.append(value)

    for method_name in ("GetSelectByIDString", "GetSelectByIDString2"):
        selector = getattr(component, method_name, None)
        if callable(selector):
            try:
                value = str(selector()).strip()
            except Exception:
                value = ""
            if value:
                candidate_values.append(value)

    for candidate in candidate_values:
        if "@" in candidate:
            return candidate
        return f"{candidate}@{assembly_name}"

    if "@" in fallback_component_name:
        return fallback_component_name
    return f"{fallback_component_name}@{assembly_name}"


def _build_component_selection_id_candidates(
    primary_selection_id: str,
    fallback_component_name: str,
    assembly_name: str,
) -> list[str]:
    candidates: list[str] = []

    def add_candidate(value: str) -> None:
        normalized = str(value).strip()
        if normalized and normalized not in candidates:
            candidates.append(normalized)

    def add_component_name_variants(component_name: str, assembly_suffix: str) -> None:
        normalized_component_name = str(component_name).strip()
        normalized_assembly_suffix = str(assembly_suffix).strip() or assembly_name
        if not normalized_component_name:
            return
        add_candidate(normalized_component_name)
        add_candidate(f"{normalized_component_name}@{normalized_assembly_suffix}")
        if normalized_component_name.endswith("-1"):
            angle_variant = f"{normalized_component_name[:-2]}<1>"
            add_candidate(angle_variant)
            add_candidate(f"{angle_variant}@{normalized_assembly_suffix}")
        if normalized_component_name.endswith("<1>"):
            dash_variant = f"{normalized_component_name[:-3]}-1"
            add_candidate(dash_variant)
            add_candidate(f"{dash_variant}@{normalized_assembly_suffix}")

    if "@" in primary_selection_id:
        component_name, _, assembly_suffix = primary_selection_id.partition("@")
        add_component_name_variants(component_name, assembly_suffix)
    else:
        add_component_name_variants(primary_selection_id, assembly_name)

    if "@" in fallback_component_name:
        component_name, _, assembly_suffix = fallback_component_name.partition("@")
        add_component_name_variants(component_name, assembly_suffix)
    else:
        add_component_name_variants(fallback_component_name, assembly_name)

    return candidates


def _select_first_valid_entity(
    extension,
    model,
    entity_name: str,
    entity_type: str,
    component_selection_candidates: list[str],
) -> tuple[bool, str, str]:
    last_error = ""
    for component_selection_id in component_selection_candidates:
        target = f"{entity_name}@{component_selection_id}"
        try:
            model.ClearSelection2(True)
            selected = _select_by_id2(extension, target, entity_type, False)
            if selected:
                model.ClearSelection2(True)
                return True, target, ""
            last_error = f"{target}: returned False"
        except Exception as exc:
            last_error = f"{target}: {exc}"
    try:
        model.ClearSelection2(True)
    except Exception:
        pass
    return False, "", last_error


def _build_failed_mate_detail(
    mate_type: str,
    target_entities: list[str],
    stage: str,
    error_message: str,
    retry_attempted: bool = False,
    retry_result: str | None = None,
    repair_strategy_used: str | None = None,
) -> dict[str, object]:
    return {
        "mate_type": mate_type,
        "target_entities": target_entities,
        "stage": stage,
        "error_message": error_message,
        "retry_attempted": retry_attempted,
        "retry_result": retry_result,
        "repair_strategy_used": repair_strategy_used,
    }


def _attempt_concentric_mate_with_single_retry(
    model,
    extension,
    shaft_component_selection_candidates: list[str],
    clamp_component_selection_candidates: list[str],
) -> tuple[bool, int, list[str], dict[str, object], bool, bool]:
    warnings: list[str] = []
    repair_attempted = False
    repair_succeeded = False
    target_entities = [
        f"ShaftMateAxis@{shaft_component_selection_candidates[0]}",
        f"ClampMateAxis@{clamp_component_selection_candidates[0]}",
    ]

    def select_axes() -> bool:
        selected_shaft_axis, selected_shaft_target, shaft_error = _select_first_valid_entity(
            extension=extension,
            model=model,
            entity_name="ShaftMateAxis",
            entity_type="AXIS",
            component_selection_candidates=shaft_component_selection_candidates,
        )
        if selected_shaft_axis:
            target_entities[0] = selected_shaft_target
        selected_clamp_axis, selected_clamp_target, clamp_error = _select_first_valid_entity(
            extension=extension,
            model=model,
            entity_name="ClampMateAxis",
            entity_type="AXIS",
            component_selection_candidates=clamp_component_selection_candidates,
        )
        if selected_clamp_axis:
            target_entities[1] = selected_clamp_target
        if not selected_shaft_axis and shaft_error:
            warnings.append(
                f"Concentric mate axis selection failed for shaft reference axis: {shaft_error}"
            )
        if not selected_clamp_axis and clamp_error:
            warnings.append(
                f"Concentric mate axis selection failed for clamp reference axis: {clamp_error}"
            )
        if not selected_shaft_axis or not selected_clamp_axis:
            return False
        model.ClearSelection2(True)
        final_shaft_selected = _select_by_id2(
            extension,
            target_entities[0],
            "AXIS",
            False,
        )
        final_clamp_selected = _select_by_id2(
            extension,
            target_entities[1],
            "AXIS",
            True,
        )
        return bool(final_shaft_selected and final_clamp_selected)

    retry_result = "not_attempted"
    repair_strategy_used = "reselect_reference_axes_after_rebuild"
    try:
        if select_axes():
            succeeded, mate_error = try_add_selected_mate(model, mate_type=1)
            if succeeded:
                return True, 1, warnings, {}, repair_attempted, repair_succeeded
            warnings.append(f"Concentric mate attempt failed: {mate_error}")
            repair_attempted = True
            _attempt_model_rebuild(model)
            if select_axes():
                retry_succeeded, retry_error = try_add_selected_mate(model, mate_type=1)
                if retry_succeeded:
                    repair_succeeded = True
                    warnings.append(
                        "Concentric mate succeeded after a single rebuild-and-reselect retry."
                    )
                    return True, 1, warnings, {}, repair_attempted, repair_succeeded
                retry_result = f"failed:{retry_error}"
                return (
                    False,
                    0,
                    warnings,
                    _build_failed_mate_detail(
                        mate_type="concentric",
                        target_entities=target_entities,
                        stage="mate_creation",
                        error_message=mate_error,
                        retry_attempted=True,
                        retry_result=retry_result,
                        repair_strategy_used=repair_strategy_used,
                    ),
                    repair_attempted,
                    repair_succeeded,
                )
            retry_result = "selection_failed"
            return (
                False,
                0,
                warnings,
                _build_failed_mate_detail(
                    mate_type="concentric",
                    target_entities=target_entities,
                    stage="retry_selection",
                    error_message=mate_error,
                    retry_attempted=True,
                    retry_result=retry_result,
                    repair_strategy_used=repair_strategy_used,
                ),
                repair_attempted,
                repair_succeeded,
            )

        warnings.append(
            "Concentric mate attempt failed because reference axes could not be selected in the assembly."
        )
        repair_attempted = True
        _attempt_model_rebuild(model)
        if select_axes():
            retry_succeeded, retry_error = try_add_selected_mate(model, mate_type=1)
            if retry_succeeded:
                repair_succeeded = True
                warnings.append(
                    "Concentric mate succeeded after retrying axis selection following a rebuild."
                )
                return True, 1, warnings, {}, repair_attempted, repair_succeeded
            retry_result = f"failed:{retry_error}"
            return (
                False,
                0,
                warnings,
                _build_failed_mate_detail(
                    mate_type="concentric",
                    target_entities=target_entities,
                    stage="selection",
                    error_message="Required assembly axes were not selectable.",
                    retry_attempted=True,
                    retry_result=retry_result,
                    repair_strategy_used=repair_strategy_used,
                ),
                repair_attempted,
                repair_succeeded,
            )
        retry_result = "selection_failed"
        return (
            False,
            0,
            warnings,
            _build_failed_mate_detail(
                mate_type="concentric",
                target_entities=target_entities,
                stage="selection",
                error_message="Required assembly axes were not selectable.",
                retry_attempted=True,
                retry_result=retry_result,
                repair_strategy_used=repair_strategy_used,
            ),
            repair_attempted,
            repair_succeeded,
        )
    except Exception as exc:
        warnings.append(f"Concentric mate attempt raised an exception: {exc}")
        return (
            False,
            0,
            warnings,
            _build_failed_mate_detail(
                mate_type="concentric",
                target_entities=target_entities,
                stage="exception",
                error_message=str(exc),
                retry_attempted=repair_attempted,
                retry_result=retry_result if repair_attempted else None,
                repair_strategy_used=repair_strategy_used if repair_attempted else None,
            ),
            repair_attempted,
            repair_succeeded,
        )
    finally:
        try:
            model.ClearSelection2(True)
        except Exception:
            pass


def _attempt_named_plane_mate_with_single_retry(
    model,
    extension,
    shaft_component_selection_candidates: list[str],
    clamp_component_selection_candidates: list[str],
    primary_plane_name: str,
    retry_plane_name: str,
    mate_label: str,
) -> tuple[bool, int, list[str], dict[str, object], bool, bool]:
    warnings: list[str] = []
    repair_attempted = False
    repair_succeeded = False
    primary_targets = [
        f"{primary_plane_name}@{shaft_component_selection_candidates[0]}",
        f"{primary_plane_name}@{clamp_component_selection_candidates[0]}",
    ]
    retry_targets = [
        f"{retry_plane_name}@{shaft_component_selection_candidates[0]}",
        f"{retry_plane_name}@{clamp_component_selection_candidates[0]}",
    ]

    def select_planes(
        plane_name: str,
        first_candidates: list[str],
        second_candidates: list[str],
        target_list: list[str],
    ) -> bool:
        selected_first, selected_first_target, first_error = _select_first_valid_entity(
            extension=extension,
            model=model,
            entity_name=plane_name,
            entity_type="PLANE",
            component_selection_candidates=first_candidates,
        )
        selected_second, selected_second_target, second_error = _select_first_valid_entity(
            extension=extension,
            model=model,
            entity_name=plane_name,
            entity_type="PLANE",
            component_selection_candidates=second_candidates,
        )
        if selected_first:
            target_list[0] = selected_first_target
        if selected_second:
            target_list[1] = selected_second_target
        if not selected_first and first_error:
            warnings.append(
                f"{mate_label} selection failed for first component on {plane_name}: {first_error}"
            )
        if not selected_second and second_error:
            warnings.append(
                f"{mate_label} selection failed for second component on {plane_name}: {second_error}"
            )
        if not selected_first or not selected_second:
            return False
        model.ClearSelection2(True)
        final_first_selected = _select_by_id2(
            extension,
            target_list[0],
            "PLANE",
            False,
        )
        final_second_selected = _select_by_id2(
            extension,
            target_list[1],
            "PLANE",
            True,
        )
        return bool(final_first_selected and final_second_selected)

    retry_result = "not_attempted"
    repair_strategy_used = "alternate_plane_selection"
    try:
        if select_planes(
            primary_plane_name,
            shaft_component_selection_candidates,
            clamp_component_selection_candidates,
            primary_targets,
        ):
            succeeded, mate_error = try_add_selected_mate(model, mate_type=0)
            if succeeded:
                return True, 1, warnings, {}, repair_attempted, repair_succeeded
            warnings.append(f"{mate_label} failed: {mate_error}")
            repair_attempted = True
            _attempt_model_rebuild(model)
            if select_planes(
                retry_plane_name,
                shaft_component_selection_candidates,
                clamp_component_selection_candidates,
                retry_targets,
            ):
                retry_succeeded, retry_error = try_add_selected_mate(model, mate_type=0)
                if retry_succeeded:
                    repair_succeeded = True
                    warnings.append(
                        f"{mate_label} succeeded after retrying with alternate plane selection."
                    )
                    return True, 1, warnings, {}, repair_attempted, repair_succeeded
                retry_result = f"failed:{retry_error}"
                return (
                    False,
                    0,
                    warnings,
                    _build_failed_mate_detail(
                        mate_type="coincident_plane",
                        target_entities=primary_targets,
                        stage="mate_creation",
                        error_message=mate_error,
                        retry_attempted=True,
                        retry_result=retry_result,
                        repair_strategy_used=repair_strategy_used,
                    ),
                    repair_attempted,
                    repair_succeeded,
                )
            retry_result = "selection_failed"
            return (
                False,
                0,
                warnings,
                _build_failed_mate_detail(
                    mate_type="coincident_plane",
                    target_entities=primary_targets,
                    stage="retry_selection",
                    error_message=mate_error,
                    retry_attempted=True,
                    retry_result=retry_result,
                    repair_strategy_used=repair_strategy_used,
                ),
                repair_attempted,
                repair_succeeded,
            )

        warnings.append(
            f"{mate_label} could not be attempted because the requested assembly planes were not selectable."
        )
        repair_attempted = True
        _attempt_model_rebuild(model)
        if select_planes(
            retry_plane_name,
            shaft_component_selection_candidates,
            clamp_component_selection_candidates,
            retry_targets,
        ):
            retry_succeeded, retry_error = try_add_selected_mate(model, mate_type=0)
            if retry_succeeded:
                repair_succeeded = True
                warnings.append(
                    f"{mate_label} succeeded after retrying with alternate plane selection."
                )
                return True, 1, warnings, {}, repair_attempted, repair_succeeded
            retry_result = f"failed:{retry_error}"
            return (
                False,
                0,
                warnings,
                _build_failed_mate_detail(
                    mate_type="coincident_plane",
                    target_entities=primary_targets,
                    stage="selection",
                    error_message="Required assembly planes were not selectable.",
                    retry_attempted=True,
                    retry_result=retry_result,
                    repair_strategy_used=repair_strategy_used,
                ),
                repair_attempted,
                repair_succeeded,
            )
        retry_result = "selection_failed"
        return (
            False,
            0,
            warnings,
            _build_failed_mate_detail(
                mate_type="coincident_plane",
                target_entities=primary_targets,
                stage="selection",
                error_message="Required assembly planes were not selectable.",
                retry_attempted=True,
                retry_result=retry_result,
                repair_strategy_used=repair_strategy_used,
            ),
            repair_attempted,
            repair_succeeded,
        )
    except Exception as exc:
        warnings.append(f"Supplemental plane mate attempt raised an exception: {exc}")
        return (
            False,
            0,
            warnings,
            _build_failed_mate_detail(
                mate_type="coincident_plane",
                target_entities=primary_targets,
                stage="exception",
                error_message=str(exc),
                retry_attempted=repair_attempted,
                retry_result=retry_result if repair_attempted else None,
                repair_strategy_used=repair_strategy_used if repair_attempted else None,
            ),
            repair_attempted,
            repair_succeeded,
        )
    finally:
        try:
            model.ClearSelection2(True)
        except Exception:
            pass


def _attempt_plane_mate_with_single_retry(
    model,
    extension,
    shaft_component_selection_candidates: list[str],
    clamp_component_selection_candidates: list[str],
) -> tuple[bool, int, list[str], dict[str, object], bool, bool]:
    return _attempt_named_plane_mate_with_single_retry(
        model=model,
        extension=extension,
        shaft_component_selection_candidates=shaft_component_selection_candidates,
        clamp_component_selection_candidates=clamp_component_selection_candidates,
        primary_plane_name="Front Plane",
        retry_plane_name="Right Plane",
        mate_label="Supplemental plane mate",
    )


def attempt_basic_mates(
    model,
    assembly_name: str,
    shaft_component,
    clamp_component,
) -> tuple[
    bool,
    bool,
    int,
    str,
    list[str],
    list[dict[str, object]],
    bool,
    bool,
]:
    warnings: list[str] = []
    failed_mate_details: list[dict[str, object]] = []
    mate_attempted = True
    mate_count = 0
    concentric_succeeded = False
    repair_attempted = False
    repair_succeeded = False

    shaft_component_selection_id = _resolve_component_selection_id(
        component=shaft_component,
        fallback_component_name="main_torsion_shaft-1",
        assembly_name=assembly_name,
    )
    shaft_component_selection_candidates = _build_component_selection_id_candidates(
        primary_selection_id=shaft_component_selection_id,
        fallback_component_name="main_torsion_shaft-1",
        assembly_name=assembly_name,
    )
    clamp_component_selection_id = _resolve_component_selection_id(
        component=clamp_component,
        fallback_component_name="clamp_jaw-1",
        assembly_name=assembly_name,
    )
    clamp_component_selection_candidates = _build_component_selection_id_candidates(
        primary_selection_id=clamp_component_selection_id,
        fallback_component_name="clamp_jaw-1",
        assembly_name=assembly_name,
    )

    extension = model.Extension

    (
        concentric_succeeded,
        concentric_count,
        concentric_warnings,
        concentric_failure,
        concentric_repair_attempted,
        concentric_repair_succeeded,
    ) = _attempt_concentric_mate_with_single_retry(
        model=model,
        extension=extension,
        shaft_component_selection_candidates=shaft_component_selection_candidates,
        clamp_component_selection_candidates=clamp_component_selection_candidates,
    )
    warnings.extend(concentric_warnings)
    mate_count += concentric_count
    repair_attempted = repair_attempted or concentric_repair_attempted
    repair_succeeded = repair_succeeded or concentric_repair_succeeded
    if concentric_failure:
        failed_mate_details.append(concentric_failure)

    (
        plane_succeeded,
        plane_count,
        plane_warnings,
        plane_failure,
        plane_repair_attempted,
        plane_repair_succeeded,
    ) = _attempt_plane_mate_with_single_retry(
        model=model,
        extension=extension,
        shaft_component_selection_candidates=shaft_component_selection_candidates,
        clamp_component_selection_candidates=clamp_component_selection_candidates,
    )
    warnings.extend(plane_warnings)
    mate_count += plane_count
    repair_attempted = repair_attempted or plane_repair_attempted
    repair_succeeded = repair_succeeded or plane_repair_succeeded
    if plane_failure:
        failed_mate_details.append(plane_failure)

    if concentric_succeeded and mate_count >= 2:
        assembly_status = "full_basic_mate"
    elif mate_count > 0:
        assembly_status = "partial_alignment_only"
    else:
        assembly_status = "mate_attempt_failed"

    return (
        mate_attempted,
        concentric_succeeded,
        mate_count,
        assembly_status,
        warnings,
        failed_mate_details,
        repair_attempted,
        repair_succeeded,
    )


def derive_post_mate_diagnostics(
    assembly_status: str,
    mate_attempted: bool,
    mate_succeeded: bool,
    mate_count: int,
    failed_mate_details: list[dict[str, object]],
    repair_attempted: bool,
    repair_succeeded: bool,
    floating_component_name: str = "clamp_jaw",
    assembly_label: str = "torsion_machine_assembly",
    reference_component_name: str = "main_torsion_shaft",
    expected_mate_attempts: int = 2,
    fully_anchored_basic_alignment: bool = False,
) -> dict[str, object]:
    floating_component_details: list[dict[str, object]] = []
    underconstrained_component_hints: list[object] = []
    floating_component_hints: list[str] = []
    post_mate_validation_status = "passed"
    floating_components_detected = 0

    if assembly_status == "partial_alignment_only":
        post_mate_validation_status = "warning"
        if fully_anchored_basic_alignment:
            floating_components_detected = 0
            underconstrained_component_hints.extend(
                [
                    f"{assembly_label} achieved full basic spatial anchoring for review, but kinematic validation is still incomplete.",
                    {
                        "component_name": assembly_label,
                        "hint": "Assembly is spatially anchored for review, but motion-defining joints or meshing mates are not implemented yet.",
                    },
                ]
            )
            floating_component_hints = []
        else:
            floating_components_detected = 1
            floating_component_details.append(
                {
                    "component_name": floating_component_name,
                    "reason": "Only a subset of planned mates succeeded.",
                    "evidence": (
                        f"Assembly {assembly_label} reached partial_alignment_only and "
                        "review package remains constrained only by basic alignment."
                    ),
                    "suggested_fix": "Inspect plane/concentric references and rerun a controlled mate repair attempt.",
                }
            )
            underconstrained_component_hints.extend(
                [
                    f"{floating_component_name} may remain partially floating because only a subset of mates succeeded.",
                    {
                        "component_name": assembly_label,
                        "hint": "Assembly may still allow limited motion during review because only basic alignment was achieved.",
                    },
                ]
            )
            floating_component_hints = [
                f"{floating_component_name} may remain partially floating because only a subset of mates succeeded.",
                f"{assembly_label} may still allow limited component motion during review.",
            ]
    elif assembly_status == "mate_attempt_failed":
        floating_components_detected = 1
        post_mate_validation_status = "failed"
        floating_component_details.append(
            {
                "component_name": floating_component_name,
                "reason": "No reliable mate set was established.",
                "evidence": "Assembly remained in mate_attempt_failed after the single repair strategy.",
                "suggested_fix": "Inspect reference axis/plane availability and confirm entity selection is valid before retrying.",
            }
        )
        underconstrained_component_hints.extend(
            [
                f"{floating_component_name} is likely still floating because basic mates could not be completed.",
                {
                    "component_name": reference_component_name,
                    "hint": "Shaft alignment could not be fully validated in the assembly.",
                },
            ]
        )
        floating_component_hints = [
            f"{floating_component_name} is likely still floating because basic mates could not be completed.",
            f"{reference_component_name} alignment could not be fully validated in the assembly.",
        ]

    mate_attempt_summary = {
        "attempted": expected_mate_attempts if mate_attempted else 0,
        "succeeded": mate_count,
        "failed": max(0, (expected_mate_attempts if mate_attempted else 0) - mate_count),
    }
    mate_failure_summary = [
        {
            "mate_type": item.get("mate_type"),
            "stage": item.get("stage"),
            "error_message": item.get("error_message"),
            "retry_attempted": item.get("retry_attempted"),
            "retry_result": item.get("retry_result"),
            "repair_strategy_used": item.get("repair_strategy_used"),
        }
        for item in failed_mate_details
    ]

    return {
        "post_mate_verification_run": bool(mate_attempted),
        "post_mate_validation_status": post_mate_validation_status,
        "floating_components_detected": floating_components_detected,
        "floating_component_details": floating_component_details,
        "underconstrained_component_hints": underconstrained_component_hints,
        "floating_component_hints": floating_component_hints,
        "mate_attempt_summary": mate_attempt_summary,
        "mate_failure_summary": mate_failure_summary,
        "repair_attempted": repair_attempted,
        "repair_succeeded": repair_succeeded,
    }


def create_basic_assembly(
    sw_app,
    assembly_template_path: Path,
    output_path: Path,
    step_output_path: Path,
    shaft_path: Path,
    clamp_path: Path,
    mate_strategy: str,
    pdf_output_path: Path,
) -> tuple[str, list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(assembly_template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError("SolidWorks could not create a new assembly document.")

    warnings: list[str] = []
    try:
        shaft_component = model.AddComponent5(
            str(shaft_path),
            0,
            "",
            False,
            "",
            0.0,
            0.0,
            0.0,
        )
        if shaft_component is None:
            raise RuntimeError("SolidWorks failed to insert main_torsion_shaft.sldprt into the assembly.")

        clamp_component = model.AddComponent5(
            str(clamp_path),
            0,
            "",
            False,
            "",
            0.0,
            0.0,
            0.0,
        )
        if clamp_component is None:
            raise RuntimeError("SolidWorks failed to insert clamp_jaw.sldprt into the assembly.")

        (
            mate_attempted,
            mate_succeeded,
            mate_count,
            assembly_status,
            mate_warnings,
            failed_mate_details,
            repair_attempted,
            repair_succeeded,
        ) = attempt_basic_mates(
            model=model,
            assembly_name=output_path.stem,
            shaft_component=shaft_component,
            clamp_component=clamp_component,
        )
        warnings.extend(mate_warnings)
        if mate_strategy and mate_strategy != "basic_alignment":
            warnings.append(
                f"Requested mate strategy '{mate_strategy}' is not fully implemented yet; runner used partial alignment only."
            )

        if assembly_status == "mate_attempt_failed":
            warnings.append(
                "Initial in-memory mate pass did not produce a reliable selection context; runner will attempt a save-and-reopen repair."
            )
            checkpoint_warnings, _ = save_document(
                model=model,
                output_path=output_path,
                description="assembly repair checkpoint",
            )
            warnings.extend(checkpoint_warnings)
            close_document(sw_app, model)
            model = open_document(sw_app, output_path, 2)
            (
                reopened_mate_attempted,
                reopened_mate_succeeded,
                reopened_mate_count,
                reopened_assembly_status,
                reopened_mate_warnings,
                reopened_failed_mate_details,
                reopened_repair_attempted,
                reopened_repair_succeeded,
            ) = attempt_basic_mates(
                model=model,
                assembly_name=output_path.stem,
                shaft_component=None,
                clamp_component=None,
            )
            warnings.extend(reopened_mate_warnings)
            warnings.append(
                f"Save-and-reopen repair produced assembly status {reopened_assembly_status} with mate_count={reopened_mate_count}."
            )
            mate_attempted = mate_attempted or reopened_mate_attempted
            mate_succeeded = mate_succeeded or reopened_mate_succeeded
            mate_count = max(mate_count, reopened_mate_count)
            failed_mate_details = (
                reopened_failed_mate_details
                if reopened_mate_count >= mate_count
                else failed_mate_details
            )
            repair_attempted = True
            repair_succeeded = repair_succeeded or reopened_repair_succeeded
            if reopened_mate_count >= mate_count:
                assembly_status = reopened_assembly_status

        save_warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="torsion machine assembly",
        )
        warnings.extend(save_warnings)
        step_warnings, step_metadata = save_document(
            model=model,
            output_path=step_output_path,
            description="assembly STEP export",
        )
        warnings.extend(step_warnings)
        pdf_export = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="assembly review PDF",
        )
        return assembly_status, warnings, {
            "mate_attempted": mate_attempted,
            "mate_succeeded": mate_succeeded,
            "mate_count": mate_count,
            "failed_mate_details": failed_mate_details,
            "repair_attempted": repair_attempted,
            "repair_succeeded": repair_succeeded,
            "mate_execution_mode": "plane_only_with_save_reopen_repair",
            "assembly_file": save_metadata,
            "step_file": step_metadata,
            "pdf_export": pdf_export,
        }
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def create_slider_crank_assembly(
    sw_app,
    assembly_template_path: Path,
    output_path: Path,
    step_output_path: Path,
    crank_path: Path,
    rod_path: Path,
    slider_path: Path,
    mate_strategy: str,
    crank_radius_mm: float,
    rod_length_mm: float,
    pdf_output_path: Path,
) -> tuple[str, list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(assembly_template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError("SolidWorks could not create a new slider-crank assembly document.")

    warnings: list[str] = []
    try:
        crank_component = model.AddComponent5(
            str(crank_path),
            0,
            "",
            False,
            "",
            0.0,
            0.0,
            0.0,
        )
        if crank_component is None:
            raise RuntimeError("SolidWorks failed to insert crank_disk.sldprt into the slider-crank assembly.")

        rod_component = model.AddComponent5(
            str(rod_path),
            0,
            "",
            False,
            "",
            crank_radius_mm / 1000.0,
            0.0,
            0.0,
        )
        if rod_component is None:
            raise RuntimeError("SolidWorks failed to insert connecting_rod.sldprt into the slider-crank assembly.")

        slider_component = model.AddComponent5(
            str(slider_path),
            0,
            "",
            False,
            "",
            (crank_radius_mm + rod_length_mm) / 1000.0,
            0.0,
            0.0,
        )
        if slider_component is None:
            raise RuntimeError("SolidWorks failed to insert slider_block.sldprt into the slider-crank assembly.")

        mate_attempted = True
        mate_count = 0
        failed_mate_details: list[dict[str, object]] = []
        repair_attempted = False
        repair_succeeded = False

        crank_selection_candidates = _build_component_selection_id_candidates(
            primary_selection_id=_resolve_component_selection_id(
                component=crank_component,
                fallback_component_name=f"{crank_path.stem}-1",
                assembly_name=output_path.stem,
            ),
            fallback_component_name=f"{crank_path.stem}-1",
            assembly_name=output_path.stem,
        )
        rod_selection_candidates = _build_component_selection_id_candidates(
            primary_selection_id=_resolve_component_selection_id(
                component=rod_component,
                fallback_component_name=f"{rod_path.stem}-1",
                assembly_name=output_path.stem,
            ),
            fallback_component_name=f"{rod_path.stem}-1",
            assembly_name=output_path.stem,
        )
        slider_selection_candidates = _build_component_selection_id_candidates(
            primary_selection_id=_resolve_component_selection_id(
                component=slider_component,
                fallback_component_name=f"{slider_path.stem}-1",
                assembly_name=output_path.stem,
            ),
            fallback_component_name=f"{slider_path.stem}-1",
            assembly_name=output_path.stem,
        )

        def run_plane_alignment_pass(
            model_to_use,
        ) -> tuple[bool, int, list[str], list[dict[str, object]], bool, bool]:
            extension = model_to_use.Extension
            pass_warnings: list[str] = []
            pass_failed_details: list[dict[str, object]] = []
            pass_mate_count = 0
            pass_repair_attempted = False
            pass_repair_succeeded = False

            (
                crank_to_rod_succeeded,
                crank_to_rod_count,
                crank_to_rod_warnings,
                crank_to_rod_failure,
                crank_to_rod_repair_attempted,
                crank_to_rod_repair_succeeded,
            ) = _attempt_plane_mate_with_single_retry(
                model=model_to_use,
                extension=extension,
                shaft_component_selection_candidates=crank_selection_candidates,
                clamp_component_selection_candidates=rod_selection_candidates,
            )
            pass_warnings.extend(crank_to_rod_warnings)
            pass_mate_count += crank_to_rod_count
            pass_repair_attempted = (
                pass_repair_attempted or crank_to_rod_repair_attempted
            )
            pass_repair_succeeded = (
                pass_repair_succeeded or crank_to_rod_repair_succeeded
            )
            if crank_to_rod_failure:
                pass_failed_details.append(crank_to_rod_failure)

            (
                rod_to_slider_succeeded,
                rod_to_slider_count,
                rod_to_slider_warnings,
                rod_to_slider_failure,
                rod_to_slider_repair_attempted,
                rod_to_slider_repair_succeeded,
            ) = _attempt_plane_mate_with_single_retry(
                model=model_to_use,
                extension=extension,
                shaft_component_selection_candidates=rod_selection_candidates,
                clamp_component_selection_candidates=slider_selection_candidates,
            )
            pass_warnings.extend(rod_to_slider_warnings)
            pass_mate_count += rod_to_slider_count
            pass_repair_attempted = (
                pass_repair_attempted or rod_to_slider_repair_attempted
            )
            pass_repair_succeeded = (
                pass_repair_succeeded or rod_to_slider_repair_succeeded
            )
            if rod_to_slider_failure:
                pass_failed_details.append(rod_to_slider_failure)

            return (
                bool(crank_to_rod_succeeded or rod_to_slider_succeeded),
                pass_mate_count,
                pass_warnings,
                pass_failed_details,
                pass_repair_attempted,
                pass_repair_succeeded,
            )

        (
            mate_succeeded,
            mate_count,
            initial_plane_warnings,
            failed_mate_details,
            initial_repair_attempted,
            initial_repair_succeeded,
        ) = run_plane_alignment_pass(model)
        warnings.extend(initial_plane_warnings)
        repair_attempted = repair_attempted or initial_repair_attempted
        repair_succeeded = repair_succeeded or initial_repair_succeeded
        assembly_status = "partial_alignment_only" if mate_count > 0 else "mate_attempt_failed"

        if assembly_status == "mate_attempt_failed":
            warnings.append(
                "Initial slider-crank in-memory mate pass did not produce a usable selection context; runner will attempt a save-and-reopen repair."
            )
            checkpoint_warnings, _ = save_document(
                model=model,
                output_path=output_path,
                description="slider-crank assembly repair checkpoint",
            )
            warnings.extend(checkpoint_warnings)
            close_document(sw_app, model)
            model = open_document(sw_app, output_path, 2)
            (
                reopened_mate_succeeded,
                reopened_mate_count,
                reopened_plane_warnings,
                reopened_failed_mate_details,
                reopened_repair_attempted,
                reopened_repair_succeeded,
            ) = run_plane_alignment_pass(model)
            warnings.extend(reopened_plane_warnings)
            warnings.append(
                f"Slider-crank save-and-reopen repair produced assembly status {'partial_alignment_only' if reopened_mate_count > 0 else 'mate_attempt_failed'} with mate_count={reopened_mate_count}."
            )
            repair_attempted = True
            repair_succeeded = repair_succeeded or reopened_repair_succeeded
            if reopened_repair_attempted:
                repair_attempted = True
            if reopened_mate_count >= mate_count:
                mate_count = reopened_mate_count
                mate_succeeded = mate_succeeded or reopened_mate_succeeded
                failed_mate_details = reopened_failed_mate_details
                assembly_status = (
                    "partial_alignment_only"
                    if reopened_mate_count > 0
                    else "mate_attempt_failed"
                )

        warnings.append(
            "Native slider-crank generator currently uses conservative plane-only assembly mates; kinematic crank-pin and slider-guide joints are not fully implemented yet."
        )
        if mate_strategy and mate_strategy != "basic_alignment":
            warnings.append(
                f"Requested mate strategy '{mate_strategy}' is not fully implemented yet; runner used conservative slider-crank alignment only."
            )

        save_warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="slider-crank assembly",
        )
        warnings.extend(save_warnings)
        step_warnings, step_metadata = save_document(
            model=model,
            output_path=step_output_path,
            description="slider-crank STEP export",
        )
        warnings.extend(step_warnings)
        pdf_export = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="slider-crank assembly review PDF",
        )
        return assembly_status, warnings, {
            "mate_attempted": mate_attempted,
            "mate_succeeded": mate_succeeded,
            "mate_count": mate_count,
            "failed_mate_details": failed_mate_details,
            "repair_attempted": repair_attempted,
            "repair_succeeded": repair_succeeded,
            "assembly_file": save_metadata,
            "step_file": step_metadata,
            "pdf_export": pdf_export,
        }
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def create_gear_train_assembly(
    sw_app,
    assembly_template_path: Path,
    output_path: Path,
    step_output_path: Path,
    driver_path: Path,
    idler_path: Path,
    output_gear_path: Path,
    mate_strategy: str,
    driver_to_idler_center_distance_mm: float,
    idler_to_output_center_distance_mm: float,
    pdf_output_path: Path,
) -> tuple[str, list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(assembly_template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError("SolidWorks could not create a new gear-train assembly document.")

    warnings: list[str] = []
    try:
        driver_component = model.AddComponent5(
            str(driver_path),
            0,
            "",
            False,
            "",
            0.0,
            0.0,
            0.0,
        )
        if driver_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert driver_gear.sldprt into the gear-train assembly."
            )

        idler_component = model.AddComponent5(
            str(idler_path),
            0,
            "",
            False,
            "",
            driver_to_idler_center_distance_mm / 1000.0,
            0.0,
            0.0,
        )
        if idler_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert idler_gear.sldprt into the gear-train assembly."
            )

        output_component = model.AddComponent5(
            str(output_gear_path),
            0,
            "",
            False,
            "",
            (driver_to_idler_center_distance_mm + idler_to_output_center_distance_mm)
            / 1000.0,
            0.0,
            0.0,
        )
        if output_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert output_gear.sldprt into the gear-train assembly."
            )

        mate_attempted = True
        mate_count = 0
        failed_mate_details: list[dict[str, object]] = []
        repair_attempted = False
        repair_succeeded = False

        def build_candidates(component, stem: str) -> list[str]:
            return _build_component_selection_id_candidates(
                primary_selection_id=_resolve_component_selection_id(
                    component=component,
                    fallback_component_name=f"{stem}-1",
                    assembly_name=output_path.stem,
                ),
                fallback_component_name=f"{stem}-1",
                assembly_name=output_path.stem,
            )

        def run_alignment_pass(
            model_to_use,
            current_driver_component,
            current_idler_component,
            current_output_component,
        ) -> tuple[bool, int, list[str], list[dict[str, object]], bool, bool]:
            extension = model_to_use.Extension
            pass_warnings: list[str] = []
            pass_failed_details: list[dict[str, object]] = []
            pass_mate_count = 0
            pass_repair_attempted = False
            pass_repair_succeeded = False

            driver_candidates = build_candidates(current_driver_component, driver_path.stem)
            idler_candidates = build_candidates(current_idler_component, idler_path.stem)
            output_candidates = build_candidates(current_output_component, output_gear_path.stem)

            (
                driver_to_idler_succeeded,
                driver_to_idler_count,
                driver_to_idler_warnings,
                driver_to_idler_failure,
                driver_to_idler_repair_attempted,
                driver_to_idler_repair_succeeded,
            ) = _attempt_named_plane_mate_with_single_retry(
                model=model_to_use,
                extension=extension,
                shaft_component_selection_candidates=driver_candidates,
                clamp_component_selection_candidates=idler_candidates,
                primary_plane_name="Top Plane",
                retry_plane_name="Front Plane",
                mate_label="Driver-idler alignment mate",
            )
            pass_warnings.extend(driver_to_idler_warnings)
            pass_mate_count += driver_to_idler_count
            pass_repair_attempted = (
                pass_repair_attempted or driver_to_idler_repair_attempted
            )
            pass_repair_succeeded = (
                pass_repair_succeeded or driver_to_idler_repair_succeeded
            )
            if driver_to_idler_failure:
                pass_failed_details.append(driver_to_idler_failure)

            (
                idler_to_output_succeeded,
                idler_to_output_count,
                idler_to_output_warnings,
                idler_to_output_failure,
                idler_to_output_repair_attempted,
                idler_to_output_repair_succeeded,
            ) = _attempt_named_plane_mate_with_single_retry(
                model=model_to_use,
                extension=extension,
                shaft_component_selection_candidates=idler_candidates,
                clamp_component_selection_candidates=output_candidates,
                primary_plane_name="Top Plane",
                retry_plane_name="Front Plane",
                mate_label="Idler-output alignment mate",
            )
            pass_warnings.extend(idler_to_output_warnings)
            pass_mate_count += idler_to_output_count
            pass_repair_attempted = (
                pass_repair_attempted or idler_to_output_repair_attempted
            )
            pass_repair_succeeded = (
                pass_repair_succeeded or idler_to_output_repair_succeeded
            )
            if idler_to_output_failure:
                pass_failed_details.append(idler_to_output_failure)

            return (
                bool(driver_to_idler_succeeded or idler_to_output_succeeded),
                pass_mate_count,
                pass_warnings,
                pass_failed_details,
                pass_repair_attempted,
                pass_repair_succeeded,
            )

        (
            mate_succeeded,
            mate_count,
            initial_alignment_warnings,
            failed_mate_details,
            initial_repair_attempted,
            initial_repair_succeeded,
        ) = run_alignment_pass(model, driver_component, idler_component, output_component)
        warnings.extend(initial_alignment_warnings)
        repair_attempted = repair_attempted or initial_repair_attempted
        repair_succeeded = repair_succeeded or initial_repair_succeeded
        assembly_status = "partial_alignment_only" if mate_count > 0 else "mate_attempt_failed"

        if assembly_status == "mate_attempt_failed":
            warnings.append(
                "Initial gear-train in-memory mate pass did not produce a usable selection context; runner will attempt a save-and-reopen repair."
            )
            checkpoint_warnings, _ = save_document(
                model=model,
                output_path=output_path,
                description="gear-train assembly repair checkpoint",
            )
            warnings.extend(checkpoint_warnings)
            close_document(sw_app, model)
            model = open_document(sw_app, output_path, 2)
            (
                reopened_mate_succeeded,
                reopened_mate_count,
                reopened_alignment_warnings,
                reopened_failed_mate_details,
                reopened_repair_attempted,
                reopened_repair_succeeded,
            ) = run_alignment_pass(model, None, None, None)
            warnings.extend(reopened_alignment_warnings)
            warnings.append(
                f"Gear-train save-and-reopen repair produced assembly status {'partial_alignment_only' if reopened_mate_count > 0 else 'mate_attempt_failed'} with mate_count={reopened_mate_count}."
            )
            repair_attempted = True
            repair_succeeded = repair_succeeded or reopened_repair_succeeded
            if reopened_repair_attempted:
                repair_attempted = True
            if reopened_mate_count >= mate_count:
                mate_count = reopened_mate_count
                mate_succeeded = mate_succeeded or reopened_mate_succeeded
                failed_mate_details = reopened_failed_mate_details
                assembly_status = (
                    "partial_alignment_only"
                    if reopened_mate_count > 0
                    else "mate_attempt_failed"
                )

        warnings.append(
            "Native gear-train generator currently uses cylindrical gear placeholders; involute teeth and tooth-mesh validation are deferred."
        )
        warnings.append(
            "Native gear-train assembly currently uses conservative top-plane/front-plane alignment only; rotational gear meshing mates are not implemented yet."
        )
        if mate_strategy and mate_strategy != "basic_alignment":
            warnings.append(
                f"Requested mate strategy '{mate_strategy}' is not fully implemented for gear_train; runner used conservative alignment only."
            )

        save_warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="gear-train assembly",
        )
        warnings.extend(save_warnings)
        step_warnings, step_metadata = save_document(
            model=model,
            output_path=step_output_path,
            description="gear-train STEP export",
        )
        warnings.extend(step_warnings)
        pdf_export = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="gear-train assembly review PDF",
        )
        return assembly_status, warnings, {
            "mate_attempted": mate_attempted,
            "mate_succeeded": mate_succeeded,
            "mate_count": mate_count,
            "failed_mate_details": failed_mate_details,
            "repair_attempted": repair_attempted,
            "repair_succeeded": repair_succeeded,
            "mate_execution_mode": "gear_train_plane_alignment_with_save_reopen_repair",
            "assembly_file": save_metadata,
            "step_file": step_metadata,
            "pdf_export": pdf_export,
        }
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def create_slider_crank_with_gear_train_assembly(
    sw_app,
    assembly_template_path: Path,
    output_path: Path,
    step_output_path: Path,
    crank_path: Path,
    rod_path: Path,
    slider_path: Path,
    driver_gear_path: Path,
    idler_gear_path: Path,
    output_gear_path: Path,
    mate_strategy: str,
    crank_radius_mm: float,
    rod_length_mm: float,
    driver_to_idler_center_distance_mm: float,
    idler_to_output_center_distance_mm: float,
    pdf_output_path: Path,
) -> tuple[str, list[str], dict[str, object]]:
    model = sw_app.NewDocument(str(assembly_template_path), 0, 0.0, 0.0)
    if model is None:
        raise RuntimeError(
            "SolidWorks could not create a new combined slider-crank + gear-train assembly document."
        )

    warnings: list[str] = []
    gear_train_offset_y_mm = 160.0
    planned_mate_attempts = 6
    try:
        crank_component = model.AddComponent5(
            str(crank_path), 0, "", False, "", 0.0, 0.0, 0.0
        )
        if crank_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert crank_disk.sldprt into the combined assembly."
            )
        rod_component = model.AddComponent5(
            str(rod_path),
            0,
            "",
            False,
            "",
            crank_radius_mm / 1000.0,
            0.0,
            0.0,
        )
        if rod_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert connecting_rod.sldprt into the combined assembly."
            )
        slider_component = model.AddComponent5(
            str(slider_path),
            0,
            "",
            False,
            "",
            (crank_radius_mm + rod_length_mm) / 1000.0,
            0.0,
            0.0,
        )
        if slider_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert slider_block.sldprt into the combined assembly."
            )
        driver_component = model.AddComponent5(
            str(driver_gear_path),
            0,
            "",
            False,
            "",
            0.0,
            gear_train_offset_y_mm / 1000.0,
            0.0,
        )
        if driver_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert driver_gear.sldprt into the combined assembly."
            )
        idler_component = model.AddComponent5(
            str(idler_gear_path),
            0,
            "",
            False,
            "",
            driver_to_idler_center_distance_mm / 1000.0,
            gear_train_offset_y_mm / 1000.0,
            0.0,
        )
        if idler_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert idler_gear.sldprt into the combined assembly."
            )
        output_component = model.AddComponent5(
            str(output_gear_path),
            0,
            "",
            False,
            "",
            (driver_to_idler_center_distance_mm + idler_to_output_center_distance_mm)
            / 1000.0,
            gear_train_offset_y_mm / 1000.0,
            0.0,
        )
        if output_component is None:
            raise RuntimeError(
                "SolidWorks failed to insert output_gear.sldprt into the combined assembly."
            )

        mate_attempted = True
        mate_count = 0
        failed_mate_details: list[dict[str, object]] = []
        repair_attempted = False
        repair_succeeded = False

        def build_candidates(component, stem: str) -> list[str]:
            return _build_component_selection_id_candidates(
                primary_selection_id=_resolve_component_selection_id(
                    component=component,
                    fallback_component_name=f"{stem}-1",
                    assembly_name=output_path.stem,
                ),
                fallback_component_name=f"{stem}-1",
                assembly_name=output_path.stem,
            )

        def run_alignment_pass(
            model_to_use,
            current_crank_component,
            current_rod_component,
            current_slider_component,
            current_driver_component,
            current_idler_component,
            current_output_component,
        ) -> tuple[bool, int, list[str], list[dict[str, object]], bool, bool]:
            extension = model_to_use.Extension
            pass_warnings: list[str] = []
            pass_failed_details: list[dict[str, object]] = []
            pass_mate_count = 0
            pass_repair_attempted = False
            pass_repair_succeeded = False

            mate_pairs = [
                (
                    build_candidates(current_crank_component, crank_path.stem),
                    build_candidates(current_rod_component, rod_path.stem),
                    "Crank-rod alignment mate",
                    "Top Plane",
                    "Front Plane",
                ),
                (
                    build_candidates(current_rod_component, rod_path.stem),
                    build_candidates(current_slider_component, slider_path.stem),
                    "Rod-slider alignment mate",
                    "Top Plane",
                    "Front Plane",
                ),
                (
                    build_candidates(current_driver_component, driver_gear_path.stem),
                    build_candidates(current_idler_component, idler_gear_path.stem),
                    "Driver-idler alignment mate",
                    "Top Plane",
                    "Front Plane",
                ),
                (
                    build_candidates(current_idler_component, idler_gear_path.stem),
                    build_candidates(current_output_component, output_gear_path.stem),
                    "Idler-output alignment mate",
                    "Top Plane",
                    "Front Plane",
                ),
                (
                    build_candidates(current_crank_component, crank_path.stem),
                    build_candidates(current_driver_component, driver_gear_path.stem),
                    "Crank-driver cross-anchor mate",
                    "Front Plane",
                    "Right Plane",
                ),
                (
                    build_candidates(current_slider_component, slider_path.stem),
                    build_candidates(current_output_component, output_gear_path.stem),
                    "Slider-output cross-anchor mate",
                    "Front Plane",
                    "Right Plane",
                ),
            ]

            any_succeeded = False
            for (
                first_candidates,
                second_candidates,
                mate_label,
                primary_plane_name,
                retry_plane_name,
            ) in mate_pairs:
                (
                    pair_succeeded,
                    pair_count,
                    pair_warnings,
                    pair_failure,
                    pair_repair_attempted,
                    pair_repair_succeeded,
                ) = _attempt_named_plane_mate_with_single_retry(
                    model=model_to_use,
                    extension=extension,
                    shaft_component_selection_candidates=first_candidates,
                    clamp_component_selection_candidates=second_candidates,
                    primary_plane_name=primary_plane_name,
                    retry_plane_name=retry_plane_name,
                    mate_label=mate_label,
                )
                any_succeeded = any_succeeded or pair_succeeded
                pass_mate_count += pair_count
                pass_warnings.extend(pair_warnings)
                pass_repair_attempted = (
                    pass_repair_attempted or pair_repair_attempted
                )
                pass_repair_succeeded = (
                    pass_repair_succeeded or pair_repair_succeeded
                )
                if pair_failure:
                    pass_failed_details.append(pair_failure)

            return (
                any_succeeded,
                pass_mate_count,
                pass_warnings,
                pass_failed_details,
                pass_repair_attempted,
                pass_repair_succeeded,
            )

        (
            mate_succeeded,
            mate_count,
            initial_alignment_warnings,
            failed_mate_details,
            initial_repair_attempted,
            initial_repair_succeeded,
        ) = run_alignment_pass(
            model,
            crank_component,
            rod_component,
            slider_component,
            driver_component,
            idler_component,
            output_component,
        )
        warnings.extend(initial_alignment_warnings)
        repair_attempted = repair_attempted or initial_repair_attempted
        repair_succeeded = repair_succeeded or initial_repair_succeeded
        fully_anchored_basic_alignment = (
            mate_count >= planned_mate_attempts and not failed_mate_details
        )
        assembly_status = (
            "full_basic_mate"
            if fully_anchored_basic_alignment
            else "partial_alignment_only"
            if mate_count > 0
            else "mate_attempt_failed"
        )

        if assembly_status == "mate_attempt_failed":
            warnings.append(
                "Initial combined in-memory mate pass did not produce a usable selection context; runner will attempt a save-and-reopen repair."
            )
            checkpoint_warnings, _ = save_document(
                model=model,
                output_path=output_path,
                description="combined assembly repair checkpoint",
            )
            warnings.extend(checkpoint_warnings)
            close_document(sw_app, model)
            model = open_document(sw_app, output_path, 2)
            (
                reopened_mate_succeeded,
                reopened_mate_count,
                reopened_alignment_warnings,
                reopened_failed_mate_details,
                reopened_repair_attempted,
                reopened_repair_succeeded,
            ) = run_alignment_pass(
                model,
                None,
                None,
                None,
                None,
                None,
                None,
            )
            warnings.extend(reopened_alignment_warnings)
            warnings.append(
                f"Combined save-and-reopen repair produced assembly status {'full_basic_mate' if reopened_mate_count >= planned_mate_attempts and not reopened_failed_mate_details else 'partial_alignment_only' if reopened_mate_count > 0 else 'mate_attempt_failed'} with mate_count={reopened_mate_count}."
            )
            repair_attempted = True
            if reopened_mate_count > mate_count:
                repair_succeeded = True
                warnings.append(
                    f"Combined save-and-reopen repair improved basic alignment coverage from {mate_count} to {reopened_mate_count} mates."
                )
            repair_succeeded = repair_succeeded or reopened_repair_succeeded
            if reopened_repair_attempted:
                repair_attempted = True
            if reopened_mate_count >= mate_count:
                mate_count = reopened_mate_count
                mate_succeeded = mate_succeeded or reopened_mate_succeeded
                failed_mate_details = reopened_failed_mate_details
                fully_anchored_basic_alignment = (
                    reopened_mate_count >= planned_mate_attempts
                    and not reopened_failed_mate_details
                )
                assembly_status = (
                    "full_basic_mate"
                    if fully_anchored_basic_alignment
                    else "partial_alignment_only"
                    if reopened_mate_count > 0
                    else "mate_attempt_failed"
                )

        if fully_anchored_basic_alignment:
            warnings.append(
                "Combined native assembly achieved full basic mate coverage across the slider-crank and gear-train subgroups, but torque-transfer coupling and motion-defining kinematic mates are not implemented yet."
            )
        else:
            warnings.append(
                "Native combined generator currently lays out the slider-crank loop and three-gear train in one review assembly, but torque-transfer coupling between the two submechanisms is not implemented yet."
            )
            warnings.append(
                "Native combined assembly currently uses conservative plane-only subgroup alignment; crank-pin joints, slider-guide joints, and rotational gear meshing mates are not implemented yet."
            )
        if mate_strategy and mate_strategy != "basic_alignment":
            warnings.append(
                f"Requested mate strategy '{mate_strategy}' is not fully implemented for slider_crank_with_gear_train; runner used conservative combined alignment only."
            )

        save_warnings, save_metadata = save_document(
            model=model,
            output_path=output_path,
            description="combined slider-crank + gear-train assembly",
        )
        warnings.extend(save_warnings)
        step_warnings, step_metadata = save_document(
            model=model,
            output_path=step_output_path,
            description="combined slider-crank + gear-train STEP export",
        )
        warnings.extend(step_warnings)
        pdf_export = attempt_pdf_export(
            model=model,
            pdf_output_path=pdf_output_path,
            description="combined mechanism assembly review PDF",
        )
        return assembly_status, warnings, {
            "mate_attempted": mate_attempted,
            "mate_succeeded": mate_succeeded,
            "mate_count": mate_count,
            "failed_mate_details": failed_mate_details,
            "repair_attempted": repair_attempted,
            "repair_succeeded": repair_succeeded,
            "mate_execution_mode": "combined_cross_anchor_plane_alignment_with_save_reopen_repair",
            "planned_mate_attempts": planned_mate_attempts,
            "fully_anchored_basic_alignment": fully_anchored_basic_alignment,
            "assembly_file": save_metadata,
            "step_file": step_metadata,
            "pdf_export": pdf_export,
        }
    finally:  # pragma: no cover - depends on SolidWorks install
        close_document(sw_app, model)


def save_document(
    model,
    output_path: Path,
    description: str,
) -> tuple[list[str], dict[str, object]]:
    saved = model.SaveAs3(str(output_path), 0, 0)
    if not output_path.exists():
        raise RuntimeError(f"SolidWorks did not create the {description} file.")
    warnings: list[str] = []
    if not saved:
        warnings.append(
            f"SolidWorks SaveAs3 returned a non-success value for {output_path.name}, but the file exists and was accepted."
        )
    return warnings, {
        "save_return_value": bool(saved),
        "output_size_bytes": output_path.stat().st_size,
    }


def open_document(sw_app, path: Path, doc_type: int):
    error_holder = _build_byref_i4_holder()
    warning_holder = _build_byref_i4_holder()
    try:
        if error_holder is not None and warning_holder is not None:
            model = sw_app.OpenDoc6(
                str(path),
                doc_type,
                0,
                "",
                error_holder,
                warning_holder,
            )
        else:
            model = sw_app.OpenDoc6(str(path), doc_type, 0, "", 0, 0)
    except Exception as exc:
        raise RuntimeError(f"SolidWorks could not reopen {path.name}: {exc}") from exc
    if model is None:
        error_code = _read_holder_value(error_holder)
        warning_code = _read_holder_value(warning_holder)
        raise RuntimeError(
            f"SolidWorks reopened {path.name} with no document object (errors={error_code}, warnings={warning_code})."
        )
    return model


def close_document(sw_app, model) -> None:
    try:  # pragma: no cover - depends on SolidWorks install
        sw_app.CloseDoc(model.GetTitle())
    except Exception:
        pass


def run_slider_crank_with_gear_train_solidworks(
    crank_output_path: Path,
    rod_output_path: Path,
    slider_output_path: Path,
    driver_gear_output_path: Path,
    idler_gear_output_path: Path,
    output_gear_output_path: Path,
    assembly_output_path: Path,
    step_output_path: Path,
    crank_radius_mm: float,
    crank_thickness_mm: float,
    bore_diameter_mm: float,
    pin_diameter_mm: float,
    rod_length_mm: float,
    rod_width_mm: float,
    rod_thickness_mm: float,
    big_end_diameter_mm: float,
    small_end_diameter_mm: float,
    slider_length_mm: float,
    slider_width_mm: float,
    slider_thickness_mm: float,
    slider_hole_diameter_mm: float,
    driver_pitch_diameter_mm: float,
    driver_thickness_mm: float,
    driver_bore_diameter_mm: float,
    driver_tooth_count: float,
    idler_pitch_diameter_mm: float,
    idler_thickness_mm: float,
    idler_bore_diameter_mm: float,
    idler_tooth_count: float,
    output_pitch_diameter_mm: float,
    output_thickness_mm: float,
    output_bore_diameter_mm: float,
    output_tooth_count: float,
    driver_to_idler_center_distance_mm: float,
    idler_to_output_center_distance_mm: float,
    mate_strategy: str,
    visible: bool = False,
) -> int:
    part_template_path, part_template_error = resolve_part_template_path()
    assembly_template_path, assembly_template_error = resolve_assembly_template_path(
        part_template_path
    )
    parameters_used = {
        "mechanism": {"mechanism_type": "slider_crank_with_gear_train"},
        "crank_disk": {
            "part_name": crank_output_path.stem,
            "crank_radius_mm": crank_radius_mm,
            "crank_thickness_mm": crank_thickness_mm,
            "bore_diameter_mm": bore_diameter_mm,
            "pin_diameter_mm": pin_diameter_mm,
        },
        "connecting_rod": {
            "part_name": rod_output_path.stem,
            "rod_length_mm": rod_length_mm,
            "rod_width_mm": rod_width_mm,
            "rod_thickness_mm": rod_thickness_mm,
            "big_end_diameter_mm": big_end_diameter_mm,
            "small_end_diameter_mm": small_end_diameter_mm,
        },
        "slider_block": {
            "part_name": slider_output_path.stem,
            "slider_length_mm": slider_length_mm,
            "slider_width_mm": slider_width_mm,
            "slider_thickness_mm": slider_thickness_mm,
            "pin_hole_diameter_mm": slider_hole_diameter_mm,
        },
        "driver_gear": {
            "part_name": driver_gear_output_path.stem,
            "pitch_diameter_mm": driver_pitch_diameter_mm,
            "thickness_mm": driver_thickness_mm,
            "bore_diameter_mm": driver_bore_diameter_mm,
            "tooth_count": driver_tooth_count,
        },
        "idler_gear": {
            "part_name": idler_gear_output_path.stem,
            "pitch_diameter_mm": idler_pitch_diameter_mm,
            "thickness_mm": idler_thickness_mm,
            "bore_diameter_mm": idler_bore_diameter_mm,
            "tooth_count": idler_tooth_count,
        },
        "output_gear": {
            "part_name": output_gear_output_path.stem,
            "pitch_diameter_mm": output_pitch_diameter_mm,
            "thickness_mm": output_thickness_mm,
            "bore_diameter_mm": output_bore_diameter_mm,
            "tooth_count": output_tooth_count,
        },
        "assembly": {
            "assembly_name": assembly_output_path.stem,
            "mate_strategy": mate_strategy,
            "driver_to_idler_center_distance_mm": driver_to_idler_center_distance_mm,
            "idler_to_output_center_distance_mm": idler_to_output_center_distance_mm,
        },
    }
    warnings: list[object] = []
    generated_files = [
        crank_output_path.name,
        rod_output_path.name,
        slider_output_path.name,
        driver_gear_output_path.name,
        idler_gear_output_path.name,
        output_gear_output_path.name,
        assembly_output_path.name,
    ]
    pdf_output_paths = {
        "crank": crank_output_path.parent / "crank_review.pdf",
        "rod": crank_output_path.parent / "rod_review.pdf",
        "slider": crank_output_path.parent / "slider_review.pdf",
        "driver_gear": crank_output_path.parent / "driver_gear_review.pdf",
        "idler_gear": crank_output_path.parent / "idler_gear_review.pdf",
        "output_gear": crank_output_path.parent / "output_gear_review.pdf",
        "assembly": crank_output_path.parent / "assembly_review.pdf",
    }

    def write_failed_manifest(error_message: str) -> int:
        diagnostics = derive_post_mate_diagnostics(
            assembly_status="mate_attempt_failed",
            mate_attempted=False,
            mate_succeeded=False,
            mate_count=0,
            failed_mate_details=[],
            repair_attempted=False,
            repair_succeeded=False,
            floating_component_name=output_gear_output_path.stem,
            assembly_label=assembly_output_path.stem,
            reference_component_name=crank_output_path.stem,
        )
        failed_warning = make_warning(
            code="CAD_RUNNER_FAILED",
            severity="blocking_warning",
            message=error_message,
            source="local_cad_runner",
            related_artifact=assembly_output_path.name,
        )
        normalized_warnings = normalize_warning_objects(
            [*warnings, failed_warning],
            source="local_cad_runner",
        )
        warning_severity_summary, release_blockers, release_readiness = (
            derive_release_governance(
                assembly_status="mate_attempt_failed",
                post_mate_validation_status=str(
                    diagnostics["post_mate_validation_status"]
                ),
                warnings=normalized_warnings,
                floating_components_detected=int(
                    diagnostics["floating_components_detected"]
                ),
                repair_attempted=bool(diagnostics["repair_attempted"]),
                repair_succeeded=bool(diagnostics["repair_succeeded"]),
            )
        )
        write_manifest(
            output_dir=crank_output_path.parent,
            runner_name="local_cad_runner",
            backend_type="solidworks_pywin32",
            status="FAILED",
            parameters_used=parameters_used,
            shaft_file=crank_output_path.name,
            clamp_file=rod_output_path.name,
            assembly_file=assembly_output_path.name,
            assembly_status="mate_attempt_failed",
            mate_attempted=False,
            mate_succeeded=False,
            mate_count=0,
            floating_components_detected=int(
                diagnostics["floating_components_detected"]
            ),
            post_mate_validation_status=str(
                diagnostics["post_mate_validation_status"]
            ),
            release_readiness=release_readiness,
            warnings=normalized_warnings,
            warning_severity_summary=warning_severity_summary,
            failed_mate_details=[],
            floating_component_hints=list(diagnostics["floating_component_hints"]),
            release_blockers=release_blockers,
            post_mate_verification_run=bool(
                diagnostics["post_mate_verification_run"]
            ),
            floating_component_details=list(
                diagnostics["floating_component_details"]
            ),
            underconstrained_component_hints=list(
                diagnostics["underconstrained_component_hints"]
            ),
            mate_attempt_summary=dict(diagnostics["mate_attempt_summary"]),
            mate_failure_summary=list(diagnostics["mate_failure_summary"]),
            repair_attempted=bool(diagnostics["repair_attempted"]),
            repair_succeeded=bool(diagnostics["repair_succeeded"]),
            pdf_export_attempted=False,
            pdf_export_succeeded=False,
            pdf_files=[],
            pdf_export_status="pdf_export_not_available",
            pdf_export_warnings=normalize_warning_objects(
                [
                    make_warning(
                        code="PDF_EXPORT_NOT_AVAILABLE",
                        severity="info",
                        message="PDF review export is not available because CAD execution failed before any PDF export stage could run.",
                        source="local_cad_runner",
                    )
                ]
            ),
            pdf_limitations=[
                "PDF review export could not be attempted because CAD execution failed before any PDF stage ran."
            ],
            pdf_runtime_notes=[
                "No PDF runtime attempt was made because CAD execution failed before the PDF export stage."
            ],
            exported_files=[step_output_path.name] if step_output_path.exists() else [],
            generated_files=generated_files,
            error_message=error_message,
            extra_fields={
                "mechanism_type": "slider_crank_with_gear_train",
                "generated_file_roles": {
                    "primary_part": crank_output_path.name,
                    "secondary_part": rod_output_path.name,
                    "additional_part_files": [
                        slider_output_path.name,
                        driver_gear_output_path.name,
                        idler_gear_output_path.name,
                        output_gear_output_path.name,
                    ],
                    "assembly": assembly_output_path.name,
                },
            },
        )
        print(error_message, file=sys.stderr)
        return 1

    if part_template_error:
        return write_failed_manifest(part_template_error)
    if assembly_template_error:
        return write_failed_manifest(assembly_template_error)

    pythoncom, win32_client, import_error = import_solidworks_modules()
    if import_error:
        return write_failed_manifest(import_error)

    for directory in {
        crank_output_path.parent,
        rod_output_path.parent,
        slider_output_path.parent,
        driver_gear_output_path.parent,
        idler_gear_output_path.parent,
        output_gear_output_path.parent,
        assembly_output_path.parent,
        step_output_path.parent,
    }:
        directory.mkdir(parents=True, exist_ok=True)

    sw_app = None
    try:  # pragma: no cover - depends on SolidWorks install
        pythoncom.CoInitialize()
        sw_app = win32_client.Dispatch("SldWorks.Application")
        sw_app.Visible = visible

        crank_warnings, crank_metadata = create_crank_disk_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=crank_output_path,
            crank_radius_mm=crank_radius_mm,
            crank_thickness_mm=crank_thickness_mm,
            bore_diameter_mm=bore_diameter_mm,
            pin_diameter_mm=pin_diameter_mm,
            pdf_output_path=pdf_output_paths["crank"],
        )
        warnings.extend(crank_warnings)

        rod_warnings, rod_metadata = create_connecting_rod_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=rod_output_path,
            rod_length_mm=rod_length_mm,
            rod_width_mm=rod_width_mm,
            rod_thickness_mm=rod_thickness_mm,
            big_end_diameter_mm=big_end_diameter_mm,
            small_end_diameter_mm=small_end_diameter_mm,
            pdf_output_path=pdf_output_paths["rod"],
        )
        warnings.extend(rod_warnings)

        slider_warnings, slider_metadata = create_slider_block_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=slider_output_path,
            slider_length_mm=slider_length_mm,
            slider_width_mm=slider_width_mm,
            slider_thickness_mm=slider_thickness_mm,
            pin_hole_diameter_mm=slider_hole_diameter_mm,
            pdf_output_path=pdf_output_paths["slider"],
        )
        warnings.extend(slider_warnings)

        driver_warnings, driver_metadata = create_gear_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=driver_gear_output_path,
            pitch_diameter_mm=driver_pitch_diameter_mm,
            thickness_mm=driver_thickness_mm,
            bore_diameter_mm=driver_bore_diameter_mm,
            tooth_count=driver_tooth_count,
            pdf_output_path=pdf_output_paths["driver_gear"],
        )
        warnings.extend(driver_warnings)

        idler_warnings, idler_metadata = create_gear_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=idler_gear_output_path,
            pitch_diameter_mm=idler_pitch_diameter_mm,
            thickness_mm=idler_thickness_mm,
            bore_diameter_mm=idler_bore_diameter_mm,
            tooth_count=idler_tooth_count,
            pdf_output_path=pdf_output_paths["idler_gear"],
        )
        warnings.extend(idler_warnings)

        output_warnings, output_metadata = create_gear_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=output_gear_output_path,
            pitch_diameter_mm=output_pitch_diameter_mm,
            thickness_mm=output_thickness_mm,
            bore_diameter_mm=output_bore_diameter_mm,
            tooth_count=output_tooth_count,
            pdf_output_path=pdf_output_paths["output_gear"],
        )
        warnings.extend(output_warnings)

        assembly_status, assembly_warnings, assembly_metadata = (
            create_slider_crank_with_gear_train_assembly(
                sw_app=sw_app,
                assembly_template_path=assembly_template_path,
                output_path=assembly_output_path,
                step_output_path=step_output_path,
                crank_path=crank_output_path,
                rod_path=rod_output_path,
                slider_path=slider_output_path,
                driver_gear_path=driver_gear_output_path,
                idler_gear_path=idler_gear_output_path,
                output_gear_path=output_gear_output_path,
                mate_strategy=mate_strategy,
                crank_radius_mm=crank_radius_mm,
                rod_length_mm=rod_length_mm,
                driver_to_idler_center_distance_mm=driver_to_idler_center_distance_mm,
                idler_to_output_center_distance_mm=idler_to_output_center_distance_mm,
                pdf_output_path=pdf_output_paths["assembly"],
            )
        )
        warnings.extend(assembly_warnings)
        mate_attempted = bool(assembly_metadata.get("mate_attempted"))
        mate_succeeded = bool(assembly_metadata.get("mate_succeeded"))
        mate_count = int(assembly_metadata.get("mate_count", 0))
        failed_mate_details = list(assembly_metadata.get("failed_mate_details", []))
        repair_attempted = bool(assembly_metadata.get("repair_attempted", False))
        repair_succeeded = bool(assembly_metadata.get("repair_succeeded", False))
        diagnostics = derive_post_mate_diagnostics(
            assembly_status=assembly_status,
            mate_attempted=mate_attempted,
            mate_succeeded=mate_succeeded,
            mate_count=mate_count,
            failed_mate_details=failed_mate_details,
            repair_attempted=repair_attempted,
            repair_succeeded=repair_succeeded,
            floating_component_name=output_gear_output_path.stem,
            assembly_label=assembly_output_path.stem,
            reference_component_name=crank_output_path.stem,
            expected_mate_attempts=int(
                assembly_metadata.get("planned_mate_attempts", 6)
            ),
            fully_anchored_basic_alignment=bool(
                assembly_metadata.get("fully_anchored_basic_alignment", False)
            ),
        )

        fully_anchored_basic_alignment = bool(
            assembly_metadata.get("fully_anchored_basic_alignment", False)
        )
        governance_warnings: list[object] = [
            make_warning(
                code="COMBINED_MECHANISM_LAYOUT_ONLY",
                severity="warning",
                message="Combined native runtime currently lays out the slider-crank loop and three-gear train in one review assembly, but torque-transfer coupling between the two submechanisms is not implemented yet.",
                related_artifact=assembly_output_path.name,
            ),
            make_warning(
                code="GEAR_PLACEHOLDER_NATIVE",
                severity="info",
                message="Combined native runtime currently uses cylindrical gear placeholders; involute tooth detail is deferred.",
                related_artifact=assembly_output_path.name,
            ),
            make_warning(
                code="COMBINED_KINEMATIC_VALIDATION_NOT_IMPLEMENTED",
                severity="warning",
                message=(
                    "Combined assembly achieved full basic spatial anchoring for review, "
                    "but crank-pin joints, slider-guide joints, and rotational gear meshing mates are not implemented yet."
                    if fully_anchored_basic_alignment
                    else "Combined assembly uses subgroup plane alignment only; crank-pin joints, slider-guide joints, and rotational gear meshing mates are not implemented yet."
                ),
                related_artifact=assembly_output_path.name,
            ),
        ]
        if assembly_status == "partial_alignment_only":
            governance_warnings.append(
                make_warning(
                    code="ASSEMBLY_PARTIAL_ALIGNMENT",
                    severity="warning",
                    message="Combined assembly created but only partial alignment was achieved.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if assembly_status == "mate_attempt_failed":
            governance_warnings.append(
                make_warning(
                    code="ASSEMBLY_MATE_FAILED",
                    severity="blocking_warning",
                    message="Combined assembly was created but basic mate creation failed.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if int(diagnostics["floating_components_detected"]) > 0:
            governance_warnings.append(
                make_warning(
                    code="FLOATING_COMPONENTS_PRESENT",
                    severity="warning",
                    message="Combined diagnostics suggest one or more components may still be floating or under-constrained.",
                    related_artifact=assembly_output_path.name,
                )
            )

        normalized_warnings = normalize_warning_objects(
            [*warnings, *governance_warnings],
            source="local_cad_runner",
        )
        pdf_results = [
            crank_metadata.get("pdf_export", {}),
            rod_metadata.get("pdf_export", {}),
            slider_metadata.get("pdf_export", {}),
            driver_metadata.get("pdf_export", {}),
            idler_metadata.get("pdf_export", {}),
            output_metadata.get("pdf_export", {}),
            assembly_metadata.get("pdf_export", {}),
        ]
        (
            pdf_export_attempted,
            pdf_export_succeeded,
            pdf_files,
            pdf_export_status,
            normalized_pdf_warnings,
            pdf_limitations,
            pdf_runtime_notes,
        ) = derive_pdf_export_metadata(pdf_results)
        normalized_warnings = normalize_warning_objects(
            [*normalized_warnings, *normalized_pdf_warnings],
            source="local_cad_runner",
        )
        warning_severity_summary, release_blockers, release_readiness = (
            derive_release_governance(
                assembly_status=assembly_status,
                post_mate_validation_status=str(
                    diagnostics["post_mate_validation_status"]
                ),
                warnings=normalized_warnings,
                floating_components_detected=int(
                    diagnostics["floating_components_detected"]
                ),
                repair_attempted=repair_attempted,
                repair_succeeded=repair_succeeded,
            )
        )

        write_manifest(
            output_dir=crank_output_path.parent,
            runner_name="local_cad_runner",
            backend_type="solidworks_pywin32",
            status="SUCCESS",
            parameters_used=parameters_used,
            shaft_file=crank_output_path.name,
            clamp_file=rod_output_path.name,
            assembly_file=assembly_output_path.name,
            assembly_status=assembly_status,
            mate_attempted=mate_attempted,
            mate_succeeded=mate_succeeded,
            mate_count=mate_count,
            floating_components_detected=int(
                diagnostics["floating_components_detected"]
            ),
            post_mate_validation_status=str(
                diagnostics["post_mate_validation_status"]
            ),
            release_readiness=release_readiness,
            warnings=normalized_warnings,
            warning_severity_summary=warning_severity_summary,
            failed_mate_details=failed_mate_details,
            floating_component_hints=list(diagnostics["floating_component_hints"]),
            release_blockers=release_blockers,
            post_mate_verification_run=bool(
                diagnostics["post_mate_verification_run"]
            ),
            floating_component_details=list(
                diagnostics["floating_component_details"]
            ),
            underconstrained_component_hints=list(
                diagnostics["underconstrained_component_hints"]
            ),
            mate_attempt_summary=dict(diagnostics["mate_attempt_summary"]),
            mate_failure_summary=list(diagnostics["mate_failure_summary"]),
            repair_attempted=repair_attempted,
            repair_succeeded=repair_succeeded,
            pdf_export_attempted=pdf_export_attempted,
            pdf_export_succeeded=pdf_export_succeeded,
            pdf_files=pdf_files,
            pdf_export_status=pdf_export_status,
            pdf_export_warnings=normalized_pdf_warnings,
            pdf_limitations=pdf_limitations,
            pdf_runtime_notes=pdf_runtime_notes,
            exported_files=[step_output_path.name],
            generated_files=generated_files,
            extra_fields={
                "mechanism_type": "slider_crank_with_gear_train",
                "save_results": {
                    "crank_disk": crank_metadata,
                    "connecting_rod": rod_metadata,
                    "slider_block": slider_metadata,
                    "driver_gear": driver_metadata,
                    "idler_gear": idler_metadata,
                    "output_gear": output_metadata,
                    "assembly": assembly_metadata,
                },
                "geometry_modes": {
                    "connecting_rod": rod_metadata.get("geometry_mode", "unknown"),
                    "driver_gear": driver_metadata.get("geometry_mode", "unknown"),
                    "idler_gear": idler_metadata.get("geometry_mode", "unknown"),
                    "output_gear": output_metadata.get("geometry_mode", "unknown"),
                },
                "assembly_repair_summary": {
                    "mate_execution_mode": assembly_metadata.get(
                        "mate_execution_mode",
                        "combined_cross_anchor_plane_alignment_with_save_reopen_repair",
                    ),
                    "repair_attempted": repair_attempted,
                    "repair_succeeded": repair_succeeded,
                    "planned_mate_attempts": assembly_metadata.get(
                        "planned_mate_attempts",
                        6,
                    ),
                    "fully_anchored_basic_alignment": assembly_metadata.get(
                        "fully_anchored_basic_alignment",
                        False,
                    ),
                },
                "generated_file_roles": {
                    "primary_part": crank_output_path.name,
                    "secondary_part": rod_output_path.name,
                    "additional_part_files": [
                        slider_output_path.name,
                        driver_gear_output_path.name,
                        idler_gear_output_path.name,
                        output_gear_output_path.name,
                    ],
                    "assembly": assembly_output_path.name,
                },
            },
        )
        for warning in normalized_warnings:
            print(str(warning.get("message", "")), file=sys.stderr)
        return 0
    except Exception as exc:
        return write_failed_manifest(str(exc))
    finally:  # pragma: no cover - depends on SolidWorks install
        if sw_app is not None:
            try:
                sw_app.ExitApp()
            except Exception:
                pass
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass


def run_gear_train_solidworks(
    driver_output_path: Path,
    idler_output_path: Path,
    output_gear_output_path: Path,
    assembly_output_path: Path,
    step_output_path: Path,
    driver_pitch_diameter_mm: float,
    driver_thickness_mm: float,
    driver_bore_diameter_mm: float,
    driver_tooth_count: float,
    idler_pitch_diameter_mm: float,
    idler_thickness_mm: float,
    idler_bore_diameter_mm: float,
    idler_tooth_count: float,
    output_pitch_diameter_mm: float,
    output_thickness_mm: float,
    output_bore_diameter_mm: float,
    output_tooth_count: float,
    driver_to_idler_center_distance_mm: float,
    idler_to_output_center_distance_mm: float,
    mate_strategy: str,
    visible: bool = False,
) -> int:
    part_template_path, part_template_error = resolve_part_template_path()
    assembly_template_path, assembly_template_error = resolve_assembly_template_path(
        part_template_path
    )
    parameters_used = {
        "mechanism": {"mechanism_type": "gear_train"},
        "driver_gear": {
            "part_name": driver_output_path.stem,
            "pitch_diameter_mm": driver_pitch_diameter_mm,
            "thickness_mm": driver_thickness_mm,
            "bore_diameter_mm": driver_bore_diameter_mm,
            "tooth_count": driver_tooth_count,
        },
        "idler_gear": {
            "part_name": idler_output_path.stem,
            "pitch_diameter_mm": idler_pitch_diameter_mm,
            "thickness_mm": idler_thickness_mm,
            "bore_diameter_mm": idler_bore_diameter_mm,
            "tooth_count": idler_tooth_count,
        },
        "output_gear": {
            "part_name": output_gear_output_path.stem,
            "pitch_diameter_mm": output_pitch_diameter_mm,
            "thickness_mm": output_thickness_mm,
            "bore_diameter_mm": output_bore_diameter_mm,
            "tooth_count": output_tooth_count,
        },
        "assembly": {
            "assembly_name": assembly_output_path.stem,
            "mate_strategy": mate_strategy,
            "driver_to_idler_center_distance_mm": driver_to_idler_center_distance_mm,
            "idler_to_output_center_distance_mm": idler_to_output_center_distance_mm,
        },
    }
    warnings: list[object] = []
    generated_files = [
        driver_output_path.name,
        idler_output_path.name,
        output_gear_output_path.name,
        assembly_output_path.name,
    ]
    pdf_output_paths = {
        "driver": driver_output_path.parent / "driver_gear_review.pdf",
        "idler": driver_output_path.parent / "idler_gear_review.pdf",
        "output": driver_output_path.parent / "output_gear_review.pdf",
        "assembly": driver_output_path.parent / "assembly_review.pdf",
    }

    def write_failed_manifest(error_message: str) -> int:
        diagnostics = derive_post_mate_diagnostics(
            assembly_status="mate_attempt_failed",
            mate_attempted=False,
            mate_succeeded=False,
            mate_count=0,
            failed_mate_details=[],
            repair_attempted=False,
            repair_succeeded=False,
            floating_component_name=output_gear_output_path.stem,
            assembly_label=assembly_output_path.stem,
            reference_component_name=driver_output_path.stem,
        )
        failed_warning = make_warning(
            code="CAD_RUNNER_FAILED",
            severity="blocking_warning",
            message=error_message,
            source="local_cad_runner",
            related_artifact=assembly_output_path.name,
        )
        normalized_warnings = normalize_warning_objects(
            [*warnings, failed_warning],
            source="local_cad_runner",
        )
        warning_severity_summary, release_blockers, release_readiness = (
            derive_release_governance(
                assembly_status="mate_attempt_failed",
                post_mate_validation_status=str(
                    diagnostics["post_mate_validation_status"]
                ),
                warnings=normalized_warnings,
                floating_components_detected=int(
                    diagnostics["floating_components_detected"]
                ),
                repair_attempted=bool(diagnostics["repair_attempted"]),
                repair_succeeded=bool(diagnostics["repair_succeeded"]),
            )
        )
        write_manifest(
            output_dir=driver_output_path.parent,
            runner_name="local_cad_runner",
            backend_type="solidworks_pywin32",
            status="FAILED",
            parameters_used=parameters_used,
            shaft_file=driver_output_path.name,
            clamp_file=idler_output_path.name,
            assembly_file=assembly_output_path.name,
            assembly_status="mate_attempt_failed",
            mate_attempted=False,
            mate_succeeded=False,
            mate_count=0,
            floating_components_detected=int(
                diagnostics["floating_components_detected"]
            ),
            post_mate_validation_status=str(
                diagnostics["post_mate_validation_status"]
            ),
            release_readiness=release_readiness,
            warnings=normalized_warnings,
            warning_severity_summary=warning_severity_summary,
            failed_mate_details=[],
            floating_component_hints=list(diagnostics["floating_component_hints"]),
            release_blockers=release_blockers,
            post_mate_verification_run=bool(
                diagnostics["post_mate_verification_run"]
            ),
            floating_component_details=list(
                diagnostics["floating_component_details"]
            ),
            underconstrained_component_hints=list(
                diagnostics["underconstrained_component_hints"]
            ),
            mate_attempt_summary=dict(diagnostics["mate_attempt_summary"]),
            mate_failure_summary=list(diagnostics["mate_failure_summary"]),
            repair_attempted=bool(diagnostics["repair_attempted"]),
            repair_succeeded=bool(diagnostics["repair_succeeded"]),
            pdf_export_attempted=False,
            pdf_export_succeeded=False,
            pdf_files=[],
            pdf_export_status="pdf_export_not_available",
            pdf_export_warnings=normalize_warning_objects(
                [
                    make_warning(
                        code="PDF_EXPORT_NOT_AVAILABLE",
                        severity="info",
                        message="PDF review export is not available because CAD execution failed before any PDF export stage could run.",
                        source="local_cad_runner",
                    )
                ]
            ),
            pdf_limitations=[
                "PDF review export could not be attempted because CAD execution failed before any PDF stage ran."
            ],
            pdf_runtime_notes=[
                "No PDF runtime attempt was made because CAD execution failed before the PDF export stage."
            ],
            exported_files=[step_output_path.name] if step_output_path.exists() else [],
            generated_files=generated_files,
            error_message=error_message,
            extra_fields={
                "mechanism_type": "gear_train",
                "generated_file_roles": {
                    "primary_part": driver_output_path.name,
                    "secondary_part": idler_output_path.name,
                    "additional_part_files": [output_gear_output_path.name],
                    "assembly": assembly_output_path.name,
                },
            },
        )
        print(error_message, file=sys.stderr)
        return 1

    if part_template_error:
        return write_failed_manifest(part_template_error)
    if assembly_template_error:
        return write_failed_manifest(assembly_template_error)

    pythoncom, win32_client, import_error = import_solidworks_modules()
    if import_error:
        return write_failed_manifest(import_error)

    for directory in {
        driver_output_path.parent,
        idler_output_path.parent,
        output_gear_output_path.parent,
        assembly_output_path.parent,
        step_output_path.parent,
    }:
        directory.mkdir(parents=True, exist_ok=True)

    sw_app = None
    try:  # pragma: no cover - depends on SolidWorks install
        pythoncom.CoInitialize()
        sw_app = win32_client.Dispatch("SldWorks.Application")
        sw_app.Visible = visible

        driver_warnings, driver_metadata = create_gear_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=driver_output_path,
            pitch_diameter_mm=driver_pitch_diameter_mm,
            thickness_mm=driver_thickness_mm,
            bore_diameter_mm=driver_bore_diameter_mm,
            tooth_count=driver_tooth_count,
            pdf_output_path=pdf_output_paths["driver"],
        )
        warnings.extend(driver_warnings)

        idler_warnings, idler_metadata = create_gear_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=idler_output_path,
            pitch_diameter_mm=idler_pitch_diameter_mm,
            thickness_mm=idler_thickness_mm,
            bore_diameter_mm=idler_bore_diameter_mm,
            tooth_count=idler_tooth_count,
            pdf_output_path=pdf_output_paths["idler"],
        )
        warnings.extend(idler_warnings)

        output_warnings, output_metadata = create_gear_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=output_gear_output_path,
            pitch_diameter_mm=output_pitch_diameter_mm,
            thickness_mm=output_thickness_mm,
            bore_diameter_mm=output_bore_diameter_mm,
            tooth_count=output_tooth_count,
            pdf_output_path=pdf_output_paths["output"],
        )
        warnings.extend(output_warnings)

        assembly_status, assembly_warnings, assembly_metadata = create_gear_train_assembly(
            sw_app=sw_app,
            assembly_template_path=assembly_template_path,
            output_path=assembly_output_path,
            step_output_path=step_output_path,
            driver_path=driver_output_path,
            idler_path=idler_output_path,
            output_gear_path=output_gear_output_path,
            mate_strategy=mate_strategy,
            driver_to_idler_center_distance_mm=driver_to_idler_center_distance_mm,
            idler_to_output_center_distance_mm=idler_to_output_center_distance_mm,
            pdf_output_path=pdf_output_paths["assembly"],
        )
        warnings.extend(assembly_warnings)
        mate_attempted = bool(assembly_metadata.get("mate_attempted"))
        mate_succeeded = bool(assembly_metadata.get("mate_succeeded"))
        mate_count = int(assembly_metadata.get("mate_count", 0))
        failed_mate_details = list(assembly_metadata.get("failed_mate_details", []))
        repair_attempted = bool(assembly_metadata.get("repair_attempted", False))
        repair_succeeded = bool(assembly_metadata.get("repair_succeeded", False))
        diagnostics = derive_post_mate_diagnostics(
            assembly_status=assembly_status,
            mate_attempted=mate_attempted,
            mate_succeeded=mate_succeeded,
            mate_count=mate_count,
            failed_mate_details=failed_mate_details,
            repair_attempted=repair_attempted,
            repair_succeeded=repair_succeeded,
            floating_component_name=output_gear_output_path.stem,
            assembly_label=assembly_output_path.stem,
            reference_component_name=driver_output_path.stem,
        )

        governance_warnings: list[object] = [
            make_warning(
                code="GEAR_PLACEHOLDER_NATIVE",
                severity="info",
                message="Gear-train native runtime currently uses cylindrical gear placeholders; involute tooth detail is deferred.",
                related_artifact=assembly_output_path.name,
            ),
            make_warning(
                code="GEAR_MESH_VALIDATION_NOT_IMPLEMENTED",
                severity="warning",
                message="Gear-train assembly uses center-distance placement and plane alignment only; tooth mesh validation is not implemented yet.",
                related_artifact=assembly_output_path.name,
            ),
        ]
        if assembly_status == "partial_alignment_only":
            governance_warnings.append(
                make_warning(
                    code="ASSEMBLY_PARTIAL_ALIGNMENT",
                    severity="warning",
                    message="Gear-train assembly created but only partial alignment was achieved.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if assembly_status == "mate_attempt_failed":
            governance_warnings.append(
                make_warning(
                    code="ASSEMBLY_MATE_FAILED",
                    severity="blocking_warning",
                    message="Gear-train assembly was created but basic mate creation failed.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if int(diagnostics["floating_components_detected"]) > 0:
            governance_warnings.append(
                make_warning(
                    code="FLOATING_COMPONENTS_PRESENT",
                    severity="warning",
                    message="Gear-train diagnostics suggest one or more components may still be floating or under-constrained.",
                    related_artifact=assembly_output_path.name,
                )
            )
        normalized_warnings = normalize_warning_objects(
            [*warnings, *governance_warnings],
            source="local_cad_runner",
        )
        pdf_results = [
            driver_metadata.get("pdf_export", {}),
            idler_metadata.get("pdf_export", {}),
            output_metadata.get("pdf_export", {}),
            assembly_metadata.get("pdf_export", {}),
        ]
        (
            pdf_export_attempted,
            pdf_export_succeeded,
            pdf_files,
            pdf_export_status,
            normalized_pdf_warnings,
            pdf_limitations,
            pdf_runtime_notes,
        ) = derive_pdf_export_metadata(pdf_results)
        normalized_warnings = normalize_warning_objects(
            [*normalized_warnings, *normalized_pdf_warnings],
            source="local_cad_runner",
        )
        warning_severity_summary, release_blockers, release_readiness = (
            derive_release_governance(
                assembly_status=assembly_status,
                post_mate_validation_status=str(
                    diagnostics["post_mate_validation_status"]
                ),
                warnings=normalized_warnings,
                floating_components_detected=int(
                    diagnostics["floating_components_detected"]
                ),
                repair_attempted=repair_attempted,
                repair_succeeded=repair_succeeded,
            )
        )

        write_manifest(
            output_dir=driver_output_path.parent,
            runner_name="local_cad_runner",
            backend_type="solidworks_pywin32",
            status="SUCCESS",
            parameters_used=parameters_used,
            shaft_file=driver_output_path.name,
            clamp_file=idler_output_path.name,
            assembly_file=assembly_output_path.name,
            assembly_status=assembly_status,
            mate_attempted=mate_attempted,
            mate_succeeded=mate_succeeded,
            mate_count=mate_count,
            floating_components_detected=int(
                diagnostics["floating_components_detected"]
            ),
            post_mate_validation_status=str(
                diagnostics["post_mate_validation_status"]
            ),
            release_readiness=release_readiness,
            warnings=normalized_warnings,
            warning_severity_summary=warning_severity_summary,
            failed_mate_details=failed_mate_details,
            floating_component_hints=list(diagnostics["floating_component_hints"]),
            release_blockers=release_blockers,
            post_mate_verification_run=bool(
                diagnostics["post_mate_verification_run"]
            ),
            floating_component_details=list(
                diagnostics["floating_component_details"]
            ),
            underconstrained_component_hints=list(
                diagnostics["underconstrained_component_hints"]
            ),
            mate_attempt_summary=dict(diagnostics["mate_attempt_summary"]),
            mate_failure_summary=list(diagnostics["mate_failure_summary"]),
            repair_attempted=repair_attempted,
            repair_succeeded=repair_succeeded,
            pdf_export_attempted=pdf_export_attempted,
            pdf_export_succeeded=pdf_export_succeeded,
            pdf_files=pdf_files,
            pdf_export_status=pdf_export_status,
            pdf_export_warnings=normalized_pdf_warnings,
            pdf_limitations=pdf_limitations,
            pdf_runtime_notes=pdf_runtime_notes,
            exported_files=[step_output_path.name],
            generated_files=generated_files,
            extra_fields={
                "mechanism_type": "gear_train",
                "save_results": {
                    "driver_gear": driver_metadata,
                    "idler_gear": idler_metadata,
                    "output_gear": output_metadata,
                    "assembly": assembly_metadata,
                },
                "geometry_modes": {
                    "driver_gear": driver_metadata.get("geometry_mode", "unknown"),
                    "idler_gear": idler_metadata.get("geometry_mode", "unknown"),
                    "output_gear": output_metadata.get("geometry_mode", "unknown"),
                },
                "assembly_repair_summary": {
                    "mate_execution_mode": assembly_metadata.get(
                        "mate_execution_mode",
                        "gear_train_plane_alignment_with_save_reopen_repair",
                    ),
                    "repair_attempted": repair_attempted,
                    "repair_succeeded": repair_succeeded,
                },
                "generated_file_roles": {
                    "primary_part": driver_output_path.name,
                    "secondary_part": idler_output_path.name,
                    "additional_part_files": [output_gear_output_path.name],
                    "assembly": assembly_output_path.name,
                },
            },
        )
        for warning in normalized_warnings:
            print(str(warning.get("message", "")), file=sys.stderr)
        return 0
    except Exception as exc:
        return write_failed_manifest(str(exc))
    finally:  # pragma: no cover - depends on SolidWorks install
        if sw_app is not None:
            try:
                sw_app.ExitApp()
            except Exception:
                pass
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass


def run_solidworks(
    output_path: Path,
    clamp_output_path: Path,
    assembly_output_path: Path,
    step_output_path: Path,
    shaft_length_mm: float,
    shaft_diameter_mm: float,
    jaw_length_mm: float,
    jaw_width_mm: float,
    jaw_thickness_mm: float,
    jaw_hole_diameter_mm: float,
    mate_strategy: str,
    visible: bool = False,
) -> int:
    part_template_path, part_template_error = resolve_part_template_path()
    assembly_template_path, assembly_template_error = resolve_assembly_template_path(
        part_template_path
    )
    parameters_used = {
        "shaft": {
            "part_name": output_path.stem,
            "shaft_length_mm": shaft_length_mm,
            "shaft_diameter_mm": shaft_diameter_mm,
        },
        "clamp_jaw": {
            "part_name": clamp_output_path.stem,
            "jaw_length_mm": jaw_length_mm,
            "jaw_width_mm": jaw_width_mm,
            "jaw_thickness_mm": jaw_thickness_mm,
            "jaw_hole_diameter_mm": jaw_hole_diameter_mm,
        },
        "assembly": {
            "assembly_name": assembly_output_path.stem,
            "mate_strategy": mate_strategy,
        },
    }
    warnings: list[object] = []
    pdf_output_paths = {
        "shaft": output_path.parent / "shaft_review.pdf",
        "clamp": output_path.parent / "clamp_review.pdf",
        "assembly": output_path.parent / "assembly_review.pdf",
    }

    def write_failed_manifest(error_message: str) -> int:
        diagnostics = derive_post_mate_diagnostics(
            assembly_status="mate_attempt_failed",
            mate_attempted=False,
            mate_succeeded=False,
            mate_count=0,
            failed_mate_details=[],
            repair_attempted=False,
            repair_succeeded=False,
        )
        failed_warning = make_warning(
            code="CAD_RUNNER_FAILED",
            severity="blocking_warning",
            message=error_message,
            source="local_cad_runner",
            related_artifact=assembly_output_path.name,
        )
        normalized_warnings = normalize_warning_objects(
            [*warnings, failed_warning],
            source="local_cad_runner",
        )
        warning_severity_summary, release_blockers, release_readiness = (
            derive_release_governance(
                assembly_status="mate_attempt_failed",
                post_mate_validation_status=str(
                    diagnostics["post_mate_validation_status"]
                ),
                warnings=normalized_warnings,
                floating_components_detected=int(
                    diagnostics["floating_components_detected"]
                ),
                repair_attempted=bool(diagnostics["repair_attempted"]),
                repair_succeeded=bool(diagnostics["repair_succeeded"]),
            )
        )
        write_manifest(
            output_dir=output_path.parent,
            runner_name="local_cad_runner",
            backend_type="solidworks_pywin32",
            status="FAILED",
            parameters_used=parameters_used,
            shaft_file=output_path.name,
            clamp_file=clamp_output_path.name,
            assembly_file=assembly_output_path.name,
            assembly_status="mate_attempt_failed",
            mate_attempted=False,
            mate_succeeded=False,
            mate_count=0,
            floating_components_detected=int(
                diagnostics["floating_components_detected"]
            ),
            post_mate_validation_status=str(
                diagnostics["post_mate_validation_status"]
            ),
            release_readiness=release_readiness,
            warnings=normalized_warnings,
            warning_severity_summary=warning_severity_summary,
            failed_mate_details=[],
            floating_component_hints=list(diagnostics["floating_component_hints"]),
            release_blockers=release_blockers,
            post_mate_verification_run=bool(
                diagnostics["post_mate_verification_run"]
            ),
            floating_component_details=list(
                diagnostics["floating_component_details"]
            ),
            underconstrained_component_hints=list(
                diagnostics["underconstrained_component_hints"]
            ),
            mate_attempt_summary=dict(diagnostics["mate_attempt_summary"]),
            mate_failure_summary=list(diagnostics["mate_failure_summary"]),
            repair_attempted=bool(diagnostics["repair_attempted"]),
            repair_succeeded=bool(diagnostics["repair_succeeded"]),
            pdf_export_attempted=False,
            pdf_export_succeeded=False,
            pdf_files=[],
            pdf_export_status="pdf_export_not_available",
            pdf_export_warnings=normalize_warning_objects(
                [
                    make_warning(
                        code="PDF_EXPORT_NOT_AVAILABLE",
                        severity="info",
                        message="PDF review export is not available because CAD execution failed before any PDF export stage could run.",
                        source="local_cad_runner",
                    )
                ]
            ),
            pdf_limitations=[
                "PDF review export could not be attempted because CAD execution failed before any PDF stage ran."
            ],
            pdf_runtime_notes=[
                "No PDF runtime attempt was made because CAD execution failed before the PDF export stage."
            ],
            exported_files=[step_output_path.name] if step_output_path.exists() else [],
            error_message=error_message,
        )
        print(error_message, file=sys.stderr)
        return 1

    if part_template_error:
        return write_failed_manifest(part_template_error)
    if assembly_template_error:
        return write_failed_manifest(assembly_template_error)

    pythoncom, win32_client, import_error = import_solidworks_modules()
    if import_error:
        return write_failed_manifest(import_error)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    clamp_output_path.parent.mkdir(parents=True, exist_ok=True)
    assembly_output_path.parent.mkdir(parents=True, exist_ok=True)
    step_output_path.parent.mkdir(parents=True, exist_ok=True)

    sw_app = None
    try:  # pragma: no cover - depends on SolidWorks install
        pythoncom.CoInitialize()
        sw_app = win32_client.Dispatch("SldWorks.Application")
        sw_app.Visible = visible

        shaft_warnings, shaft_metadata = create_shaft_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=output_path,
            shaft_length_mm=shaft_length_mm,
            shaft_diameter_mm=shaft_diameter_mm,
            pdf_output_path=pdf_output_paths["shaft"],
        )
        warnings.extend(shaft_warnings)

        clamp_warnings, clamp_metadata = create_clamp_jaw_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=clamp_output_path,
            jaw_length_mm=jaw_length_mm,
            jaw_width_mm=jaw_width_mm,
            jaw_thickness_mm=jaw_thickness_mm,
            jaw_hole_diameter_mm=jaw_hole_diameter_mm,
            pdf_output_path=pdf_output_paths["clamp"],
        )
        warnings.extend(clamp_warnings)

        assembly_status, assembly_warnings, assembly_metadata = create_basic_assembly(
            sw_app=sw_app,
            assembly_template_path=assembly_template_path,
            output_path=assembly_output_path,
            step_output_path=step_output_path,
            shaft_path=output_path,
            clamp_path=clamp_output_path,
            mate_strategy=mate_strategy,
            pdf_output_path=pdf_output_paths["assembly"],
        )
        warnings.extend(assembly_warnings)
        mate_attempted = bool(assembly_metadata.get("mate_attempted"))
        mate_succeeded = bool(assembly_metadata.get("mate_succeeded"))
        mate_count = int(assembly_metadata.get("mate_count", 0))
        failed_mate_details = list(assembly_metadata.get("failed_mate_details", []))
        repair_attempted = bool(assembly_metadata.get("repair_attempted", False))
        repair_succeeded = bool(assembly_metadata.get("repair_succeeded", False))
        diagnostics = derive_post_mate_diagnostics(
            assembly_status=assembly_status,
            mate_attempted=mate_attempted,
            mate_succeeded=mate_succeeded,
            mate_count=mate_count,
            failed_mate_details=failed_mate_details,
            repair_attempted=repair_attempted,
            repair_succeeded=repair_succeeded,
        )
        governance_warnings: list[object] = []
        if assembly_status == "partial_alignment_only":
            governance_warnings.append(
                make_warning(
                    code="ASSEMBLY_PARTIAL_ALIGNMENT",
                    severity="warning",
                    message="Assembly created but only partial alignment was achieved.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if assembly_status == "mate_attempt_failed":
            governance_warnings.append(
                make_warning(
                    code="ASSEMBLY_MATE_FAILED",
                    severity="blocking_warning",
                    message="Assembly was created but basic mate creation failed.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if int(diagnostics["floating_components_detected"]) > 0:
            governance_warnings.append(
                make_warning(
                    code="FLOATING_COMPONENTS_PRESENT",
                    severity="warning",
                    message="Assembly diagnostics suggest one or more components may still be floating or under-constrained.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if repair_attempted and not repair_succeeded:
            governance_warnings.append(
                make_warning(
                    code="MATE_REPAIR_FAILED",
                    severity="warning",
                    message="The local runner attempted one safe mate repair strategy but the assembly still did not reach full basic mate quality.",
                    related_artifact=assembly_output_path.name,
                )
            )
        normalized_warnings = normalize_warning_objects(
            [*warnings, *governance_warnings],
            source="local_cad_runner",
        )
        pdf_results = [
            shaft_metadata.get("pdf_export", {}),
            clamp_metadata.get("pdf_export", {}),
            assembly_metadata.get("pdf_export", {}),
        ]
        (
            pdf_export_attempted,
            pdf_export_succeeded,
            pdf_files,
            pdf_export_status,
            normalized_pdf_warnings,
            pdf_limitations,
            pdf_runtime_notes,
        ) = derive_pdf_export_metadata(pdf_results)
        normalized_warnings = normalize_warning_objects(
            [*normalized_warnings, *normalized_pdf_warnings],
            source="local_cad_runner",
        )
        warning_severity_summary, release_blockers, release_readiness = (
            derive_release_governance(
                assembly_status=assembly_status,
                post_mate_validation_status=str(
                    diagnostics["post_mate_validation_status"]
                ),
                warnings=normalized_warnings,
                floating_components_detected=int(
                    diagnostics["floating_components_detected"]
                ),
                repair_attempted=repair_attempted,
                repair_succeeded=repair_succeeded,
            )
        )

        write_manifest(
            output_dir=output_path.parent,
            runner_name="local_cad_runner",
            backend_type="solidworks_pywin32",
            status="SUCCESS",
            parameters_used=parameters_used,
            shaft_file=output_path.name,
            clamp_file=clamp_output_path.name,
            assembly_file=assembly_output_path.name,
            assembly_status=assembly_status,
            mate_attempted=mate_attempted,
            mate_succeeded=mate_succeeded,
            mate_count=mate_count,
            floating_components_detected=int(
                diagnostics["floating_components_detected"]
            ),
            post_mate_validation_status=str(
                diagnostics["post_mate_validation_status"]
            ),
            release_readiness=release_readiness,
            warnings=normalized_warnings,
            warning_severity_summary=warning_severity_summary,
            failed_mate_details=failed_mate_details,
            floating_component_hints=list(diagnostics["floating_component_hints"]),
            release_blockers=release_blockers,
            post_mate_verification_run=bool(
                diagnostics["post_mate_verification_run"]
            ),
            floating_component_details=list(
                diagnostics["floating_component_details"]
            ),
            underconstrained_component_hints=list(
                diagnostics["underconstrained_component_hints"]
            ),
            mate_attempt_summary=dict(diagnostics["mate_attempt_summary"]),
            mate_failure_summary=list(diagnostics["mate_failure_summary"]),
            repair_attempted=repair_attempted,
            repair_succeeded=repair_succeeded,
            pdf_export_attempted=pdf_export_attempted,
            pdf_export_succeeded=pdf_export_succeeded,
            pdf_files=pdf_files,
            pdf_export_status=pdf_export_status,
            pdf_export_warnings=normalized_pdf_warnings,
            pdf_limitations=pdf_limitations,
            pdf_runtime_notes=pdf_runtime_notes,
            exported_files=[step_output_path.name],
            extra_fields={
                "save_results": {
                    "shaft": shaft_metadata,
                    "clamp_jaw": clamp_metadata,
                    "assembly": assembly_metadata,
                }
            },
        )
        for warning in normalized_warnings:
            print(str(warning.get("message", "")), file=sys.stderr)
        return 0
    except Exception as exc:
        return write_failed_manifest(str(exc))
    finally:  # pragma: no cover - depends on SolidWorks install
        if sw_app is not None:
            try:
                sw_app.ExitApp()
            except Exception:
                pass
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass


def run_slider_crank_solidworks(
    crank_output_path: Path,
    rod_output_path: Path,
    slider_output_path: Path,
    assembly_output_path: Path,
    step_output_path: Path,
    crank_radius_mm: float,
    crank_thickness_mm: float,
    bore_diameter_mm: float,
    pin_diameter_mm: float,
    rod_length_mm: float,
    rod_width_mm: float,
    rod_thickness_mm: float,
    big_end_diameter_mm: float,
    small_end_diameter_mm: float,
    slider_length_mm: float,
    slider_width_mm: float,
    slider_thickness_mm: float,
    slider_hole_diameter_mm: float,
    mate_strategy: str,
    visible: bool = False,
) -> int:
    part_template_path, part_template_error = resolve_part_template_path()
    assembly_template_path, assembly_template_error = resolve_assembly_template_path(
        part_template_path
    )
    parameters_used = {
        "mechanism": {"mechanism_type": "slider_crank"},
        "crank_disk": {
            "part_name": crank_output_path.stem,
            "crank_radius_mm": crank_radius_mm,
            "crank_thickness_mm": crank_thickness_mm,
            "bore_diameter_mm": bore_diameter_mm,
            "pin_diameter_mm": pin_diameter_mm,
        },
        "connecting_rod": {
            "part_name": rod_output_path.stem,
            "rod_length_mm": rod_length_mm,
            "rod_width_mm": rod_width_mm,
            "rod_thickness_mm": rod_thickness_mm,
            "big_end_diameter_mm": big_end_diameter_mm,
            "small_end_diameter_mm": small_end_diameter_mm,
        },
        "slider_block": {
            "part_name": slider_output_path.stem,
            "slider_length_mm": slider_length_mm,
            "slider_width_mm": slider_width_mm,
            "slider_thickness_mm": slider_thickness_mm,
            "pin_hole_diameter_mm": slider_hole_diameter_mm,
        },
        "assembly": {
            "assembly_name": assembly_output_path.stem,
            "mate_strategy": mate_strategy,
        },
    }
    warnings: list[object] = []
    generated_files = [
        crank_output_path.name,
        rod_output_path.name,
        slider_output_path.name,
        assembly_output_path.name,
    ]
    pdf_output_paths = {
        "crank": crank_output_path.parent / "crank_review.pdf",
        "rod": crank_output_path.parent / "rod_review.pdf",
        "slider": crank_output_path.parent / "slider_review.pdf",
        "assembly": crank_output_path.parent / "assembly_review.pdf",
    }

    def write_failed_manifest(error_message: str) -> int:
        diagnostics = derive_post_mate_diagnostics(
            assembly_status="mate_attempt_failed",
            mate_attempted=False,
            mate_succeeded=False,
            mate_count=0,
            failed_mate_details=[],
            repair_attempted=False,
            repair_succeeded=False,
            floating_component_name=rod_output_path.stem,
            assembly_label=assembly_output_path.stem,
            reference_component_name=slider_output_path.stem,
        )
        failed_warning = make_warning(
            code="CAD_RUNNER_FAILED",
            severity="blocking_warning",
            message=error_message,
            source="local_cad_runner",
            related_artifact=assembly_output_path.name,
        )
        normalized_warnings = normalize_warning_objects(
            [*warnings, failed_warning],
            source="local_cad_runner",
        )
        warning_severity_summary, release_blockers, release_readiness = (
            derive_release_governance(
                assembly_status="mate_attempt_failed",
                post_mate_validation_status=str(
                    diagnostics["post_mate_validation_status"]
                ),
                warnings=normalized_warnings,
                floating_components_detected=int(
                    diagnostics["floating_components_detected"]
                ),
                repair_attempted=bool(diagnostics["repair_attempted"]),
                repair_succeeded=bool(diagnostics["repair_succeeded"]),
            )
        )
        write_manifest(
            output_dir=crank_output_path.parent,
            runner_name="local_cad_runner",
            backend_type="solidworks_pywin32",
            status="FAILED",
            parameters_used=parameters_used,
            shaft_file=crank_output_path.name,
            clamp_file=rod_output_path.name,
            assembly_file=assembly_output_path.name,
            assembly_status="mate_attempt_failed",
            mate_attempted=False,
            mate_succeeded=False,
            mate_count=0,
            floating_components_detected=int(
                diagnostics["floating_components_detected"]
            ),
            post_mate_validation_status=str(
                diagnostics["post_mate_validation_status"]
            ),
            release_readiness=release_readiness,
            warnings=normalized_warnings,
            warning_severity_summary=warning_severity_summary,
            failed_mate_details=[],
            floating_component_hints=list(diagnostics["floating_component_hints"]),
            release_blockers=release_blockers,
            post_mate_verification_run=bool(
                diagnostics["post_mate_verification_run"]
            ),
            floating_component_details=list(
                diagnostics["floating_component_details"]
            ),
            underconstrained_component_hints=list(
                diagnostics["underconstrained_component_hints"]
            ),
            mate_attempt_summary=dict(diagnostics["mate_attempt_summary"]),
            mate_failure_summary=list(diagnostics["mate_failure_summary"]),
            repair_attempted=bool(diagnostics["repair_attempted"]),
            repair_succeeded=bool(diagnostics["repair_succeeded"]),
            pdf_export_attempted=False,
            pdf_export_succeeded=False,
            pdf_files=[],
            pdf_export_status="pdf_export_not_available",
            pdf_export_warnings=normalize_warning_objects(
                [
                    make_warning(
                        code="PDF_EXPORT_NOT_AVAILABLE",
                        severity="info",
                        message="PDF review export is not available because CAD execution failed before any PDF export stage could run.",
                        source="local_cad_runner",
                    )
                ]
            ),
            pdf_limitations=[
                "PDF review export could not be attempted because CAD execution failed before any PDF stage ran."
            ],
            pdf_runtime_notes=[
                "No PDF runtime attempt was made because CAD execution failed before the PDF export stage."
            ],
            exported_files=[step_output_path.name] if step_output_path.exists() else [],
            generated_files=generated_files,
            error_message=error_message,
            extra_fields={"mechanism_type": "slider_crank"},
        )
        print(error_message, file=sys.stderr)
        return 1

    if part_template_error:
        return write_failed_manifest(part_template_error)
    if assembly_template_error:
        return write_failed_manifest(assembly_template_error)

    pythoncom, win32_client, import_error = import_solidworks_modules()
    if import_error:
        return write_failed_manifest(import_error)

    for directory in {
        crank_output_path.parent,
        rod_output_path.parent,
        slider_output_path.parent,
        assembly_output_path.parent,
        step_output_path.parent,
    }:
        directory.mkdir(parents=True, exist_ok=True)

    sw_app = None
    try:  # pragma: no cover - depends on SolidWorks install
        pythoncom.CoInitialize()
        sw_app = win32_client.Dispatch("SldWorks.Application")
        sw_app.Visible = visible

        crank_warnings, crank_metadata = create_crank_disk_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=crank_output_path,
            crank_radius_mm=crank_radius_mm,
            crank_thickness_mm=crank_thickness_mm,
            bore_diameter_mm=bore_diameter_mm,
            pin_diameter_mm=pin_diameter_mm,
            pdf_output_path=pdf_output_paths["crank"],
        )
        warnings.extend(crank_warnings)

        rod_warnings, rod_metadata = create_connecting_rod_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=rod_output_path,
            rod_length_mm=rod_length_mm,
            rod_width_mm=rod_width_mm,
            rod_thickness_mm=rod_thickness_mm,
            big_end_diameter_mm=big_end_diameter_mm,
            small_end_diameter_mm=small_end_diameter_mm,
            pdf_output_path=pdf_output_paths["rod"],
        )
        warnings.extend(rod_warnings)

        slider_warnings, slider_metadata = create_slider_block_part(
            sw_app=sw_app,
            template_path=part_template_path,
            output_path=slider_output_path,
            slider_length_mm=slider_length_mm,
            slider_width_mm=slider_width_mm,
            slider_thickness_mm=slider_thickness_mm,
            pin_hole_diameter_mm=slider_hole_diameter_mm,
            pdf_output_path=pdf_output_paths["slider"],
        )
        warnings.extend(slider_warnings)

        assembly_status, assembly_warnings, assembly_metadata = create_slider_crank_assembly(
            sw_app=sw_app,
            assembly_template_path=assembly_template_path,
            output_path=assembly_output_path,
            step_output_path=step_output_path,
            crank_path=crank_output_path,
            rod_path=rod_output_path,
            slider_path=slider_output_path,
            mate_strategy=mate_strategy,
            crank_radius_mm=crank_radius_mm,
            rod_length_mm=rod_length_mm,
            pdf_output_path=pdf_output_paths["assembly"],
        )
        warnings.extend(assembly_warnings)
        mate_attempted = bool(assembly_metadata.get("mate_attempted"))
        mate_succeeded = bool(assembly_metadata.get("mate_succeeded"))
        mate_count = int(assembly_metadata.get("mate_count", 0))
        failed_mate_details = list(assembly_metadata.get("failed_mate_details", []))
        repair_attempted = bool(assembly_metadata.get("repair_attempted", False))
        repair_succeeded = bool(assembly_metadata.get("repair_succeeded", False))
        diagnostics = derive_post_mate_diagnostics(
            assembly_status=assembly_status,
            mate_attempted=mate_attempted,
            mate_succeeded=mate_succeeded,
            mate_count=mate_count,
            failed_mate_details=failed_mate_details,
            repair_attempted=repair_attempted,
            repair_succeeded=repair_succeeded,
            floating_component_name=rod_output_path.stem,
            assembly_label=assembly_output_path.stem,
            reference_component_name=slider_output_path.stem,
        )

        governance_warnings: list[object] = []
        if assembly_status == "partial_alignment_only":
            governance_warnings.append(
                make_warning(
                    code="ASSEMBLY_PARTIAL_ALIGNMENT",
                    severity="warning",
                    message="Slider-crank assembly created but only partial alignment was achieved.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if assembly_status == "mate_attempt_failed":
            governance_warnings.append(
                make_warning(
                    code="ASSEMBLY_MATE_FAILED",
                    severity="blocking_warning",
                    message="Slider-crank assembly was created but basic mate creation failed.",
                    related_artifact=assembly_output_path.name,
                )
            )
        if int(diagnostics["floating_components_detected"]) > 0:
            governance_warnings.append(
                make_warning(
                    code="FLOATING_COMPONENTS_PRESENT",
                    severity="warning",
                    message="Slider-crank diagnostics suggest one or more components may still be floating or under-constrained.",
                    related_artifact=assembly_output_path.name,
                )
            )
        normalized_warnings = normalize_warning_objects(
            [*warnings, *governance_warnings],
            source="local_cad_runner",
        )
        pdf_results = [
            crank_metadata.get("pdf_export", {}),
            rod_metadata.get("pdf_export", {}),
            slider_metadata.get("pdf_export", {}),
            assembly_metadata.get("pdf_export", {}),
        ]
        (
            pdf_export_attempted,
            pdf_export_succeeded,
            pdf_files,
            pdf_export_status,
            normalized_pdf_warnings,
            pdf_limitations,
            pdf_runtime_notes,
        ) = derive_pdf_export_metadata(pdf_results)
        normalized_warnings = normalize_warning_objects(
            [*normalized_warnings, *normalized_pdf_warnings],
            source="local_cad_runner",
        )
        warning_severity_summary, release_blockers, release_readiness = (
            derive_release_governance(
                assembly_status=assembly_status,
                post_mate_validation_status=str(
                    diagnostics["post_mate_validation_status"]
                ),
                warnings=normalized_warnings,
                floating_components_detected=int(
                    diagnostics["floating_components_detected"]
                ),
                repair_attempted=repair_attempted,
                repair_succeeded=repair_succeeded,
            )
        )

        write_manifest(
            output_dir=crank_output_path.parent,
            runner_name="local_cad_runner",
            backend_type="solidworks_pywin32",
            status="SUCCESS",
            parameters_used=parameters_used,
            shaft_file=crank_output_path.name,
            clamp_file=rod_output_path.name,
            assembly_file=assembly_output_path.name,
            assembly_status=assembly_status,
            mate_attempted=mate_attempted,
            mate_succeeded=mate_succeeded,
            mate_count=mate_count,
            floating_components_detected=int(
                diagnostics["floating_components_detected"]
            ),
            post_mate_validation_status=str(
                diagnostics["post_mate_validation_status"]
            ),
            release_readiness=release_readiness,
            warnings=normalized_warnings,
            warning_severity_summary=warning_severity_summary,
            failed_mate_details=failed_mate_details,
            floating_component_hints=list(diagnostics["floating_component_hints"]),
            release_blockers=release_blockers,
            post_mate_verification_run=bool(
                diagnostics["post_mate_verification_run"]
            ),
            floating_component_details=list(
                diagnostics["floating_component_details"]
            ),
            underconstrained_component_hints=list(
                diagnostics["underconstrained_component_hints"]
            ),
            mate_attempt_summary=dict(diagnostics["mate_attempt_summary"]),
            mate_failure_summary=list(diagnostics["mate_failure_summary"]),
            repair_attempted=repair_attempted,
            repair_succeeded=repair_succeeded,
            pdf_export_attempted=pdf_export_attempted,
            pdf_export_succeeded=pdf_export_succeeded,
            pdf_files=pdf_files,
            pdf_export_status=pdf_export_status,
            pdf_export_warnings=normalized_pdf_warnings,
            pdf_limitations=pdf_limitations,
            pdf_runtime_notes=pdf_runtime_notes,
            exported_files=[step_output_path.name],
            generated_files=generated_files,
            extra_fields={
                "mechanism_type": "slider_crank",
                "save_results": {
                    "crank_disk": crank_metadata,
                    "connecting_rod": rod_metadata,
                    "slider_block": slider_metadata,
                    "assembly": assembly_metadata,
                },
                "geometry_modes": {
                    "crank_disk": "detailed_native",
                    "connecting_rod": rod_metadata.get("geometry_mode", "unknown"),
                    "slider_block": "detailed_native",
                },
                "assembly_repair_summary": {
                    "mate_execution_mode": assembly_metadata.get(
                        "mate_execution_mode",
                        "plane_only_with_save_reopen_repair",
                    ),
                    "repair_attempted": repair_attempted,
                    "repair_succeeded": repair_succeeded,
                },
                "generated_file_roles": {
                    "primary_part": crank_output_path.name,
                    "secondary_part": rod_output_path.name,
                    "additional_part_files": [slider_output_path.name],
                    "assembly": assembly_output_path.name,
                },
            },
        )
        for warning in normalized_warnings:
            print(str(warning.get("message", "")), file=sys.stderr)
        return 0
    except Exception as exc:
        return write_failed_manifest(str(exc))
    finally:  # pragma: no cover - depends on SolidWorks install
        if sw_app is not None:
            try:
                sw_app.ExitApp()
            except Exception:
                pass
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    argv = list(argv or sys.argv[1:])
    if argv and argv[0] == "health-check":
        return run_health_check()

    parser = build_run_parser()
    args = parser.parse_args(argv)
    if args.input_json:
        try:
            runner_input_payload = load_runner_input_payload(
                Path(args.input_json).resolve()
            )
        except ValueError as exc:
            parser.error(str(exc))
        args = apply_runner_input_payload(args, runner_input_payload)
    mechanism_type = str(args.mechanism_type or "torsion_rig").strip().lower()
    output_paths = resolve_output_paths(
        mechanism_type=mechanism_type,
        output_path=Path(args.output).resolve(),
        clamp_output=args.clamp_output,
        rod_output=args.rod_output,
        slider_output=args.slider_output,
        driver_output=args.driver_output,
        idler_output=args.idler_output,
        driven_output=args.driven_output,
        assembly_output=args.assembly_output,
        step_output=args.step_output,
    )
    if mechanism_type == "slider_crank_with_gear_train":
        required_values = {
            "crank_radius_mm": args.crank_radius_mm,
            "crank_thickness_mm": args.crank_thickness_mm,
            "bore_diameter_mm": args.bore_diameter_mm,
            "pin_diameter_mm": args.pin_diameter_mm,
            "rod_length_mm": args.rod_length_mm,
            "rod_width_mm": args.rod_width_mm,
            "rod_thickness_mm": args.rod_thickness_mm,
            "big_end_diameter_mm": args.big_end_diameter_mm,
            "small_end_diameter_mm": args.small_end_diameter_mm,
            "slider_length_mm": args.slider_length_mm,
            "slider_width_mm": args.slider_width_mm,
            "slider_thickness_mm": args.slider_thickness_mm,
            "slider_hole_diameter_mm": args.slider_hole_diameter_mm,
            "driver_pitch_diameter_mm": args.driver_pitch_diameter_mm,
            "driver_thickness_mm": args.driver_thickness_mm,
            "driver_bore_diameter_mm": args.driver_bore_diameter_mm,
            "driver_tooth_count": args.driver_tooth_count,
            "idler_pitch_diameter_mm": args.idler_pitch_diameter_mm,
            "idler_thickness_mm": args.idler_thickness_mm,
            "idler_bore_diameter_mm": args.idler_bore_diameter_mm,
            "idler_tooth_count": args.idler_tooth_count,
            "driven_pitch_diameter_mm": args.driven_pitch_diameter_mm,
            "driven_thickness_mm": args.driven_thickness_mm,
            "driven_bore_diameter_mm": args.driven_bore_diameter_mm,
            "driven_tooth_count": args.driven_tooth_count,
            "driver_idler_center_distance_mm": args.driver_idler_center_distance_mm,
            "idler_driven_center_distance_mm": args.idler_driven_center_distance_mm,
        }
        missing = [name for name, value in required_values.items() if value is None]
        if missing:
            parser.error(
                "slider_crank_with_gear_train runs require: " + ", ".join(missing)
            )
        return run_slider_crank_with_gear_train_solidworks(
            crank_output_path=output_paths["shaft"],
            rod_output_path=output_paths["clamp"],
            slider_output_path=output_paths["slider"],
            driver_gear_output_path=output_paths["driver_gear"],
            idler_gear_output_path=output_paths["idler_gear"],
            output_gear_output_path=output_paths["output_gear"],
            assembly_output_path=output_paths["assembly"],
            step_output_path=output_paths["step"],
            crank_radius_mm=float(args.crank_radius_mm),
            crank_thickness_mm=float(args.crank_thickness_mm),
            bore_diameter_mm=float(args.bore_diameter_mm),
            pin_diameter_mm=float(args.pin_diameter_mm),
            rod_length_mm=float(args.rod_length_mm),
            rod_width_mm=float(args.rod_width_mm),
            rod_thickness_mm=float(args.rod_thickness_mm),
            big_end_diameter_mm=float(args.big_end_diameter_mm),
            small_end_diameter_mm=float(args.small_end_diameter_mm),
            slider_length_mm=float(args.slider_length_mm),
            slider_width_mm=float(args.slider_width_mm),
            slider_thickness_mm=float(args.slider_thickness_mm),
            slider_hole_diameter_mm=float(args.slider_hole_diameter_mm),
            driver_pitch_diameter_mm=float(args.driver_pitch_diameter_mm),
            driver_thickness_mm=float(args.driver_thickness_mm),
            driver_bore_diameter_mm=float(args.driver_bore_diameter_mm),
            driver_tooth_count=float(args.driver_tooth_count),
            idler_pitch_diameter_mm=float(args.idler_pitch_diameter_mm),
            idler_thickness_mm=float(args.idler_thickness_mm),
            idler_bore_diameter_mm=float(args.idler_bore_diameter_mm),
            idler_tooth_count=float(args.idler_tooth_count),
            output_pitch_diameter_mm=float(args.driven_pitch_diameter_mm),
            output_thickness_mm=float(args.driven_thickness_mm),
            output_bore_diameter_mm=float(args.driven_bore_diameter_mm),
            output_tooth_count=float(args.driven_tooth_count),
            driver_to_idler_center_distance_mm=float(
                args.driver_idler_center_distance_mm
            ),
            idler_to_output_center_distance_mm=float(
                args.idler_driven_center_distance_mm
            ),
            mate_strategy=args.mate_strategy,
            visible=args.visible,
        )
    if mechanism_type == "gear_train":
        required_values = {
            "driver_pitch_diameter_mm": args.driver_pitch_diameter_mm,
            "driver_thickness_mm": args.driver_thickness_mm,
            "driver_bore_diameter_mm": args.driver_bore_diameter_mm,
            "driver_tooth_count": args.driver_tooth_count,
            "idler_pitch_diameter_mm": args.idler_pitch_diameter_mm,
            "idler_thickness_mm": args.idler_thickness_mm,
            "idler_bore_diameter_mm": args.idler_bore_diameter_mm,
            "idler_tooth_count": args.idler_tooth_count,
            "driven_pitch_diameter_mm": args.driven_pitch_diameter_mm,
            "driven_thickness_mm": args.driven_thickness_mm,
            "driven_bore_diameter_mm": args.driven_bore_diameter_mm,
            "driven_tooth_count": args.driven_tooth_count,
            "driver_idler_center_distance_mm": args.driver_idler_center_distance_mm,
            "idler_driven_center_distance_mm": args.idler_driven_center_distance_mm,
        }
        missing = [name for name, value in required_values.items() if value is None]
        if missing:
            parser.error("gear_train runs require: " + ", ".join(missing))
        return run_gear_train_solidworks(
            driver_output_path=output_paths["shaft"],
            idler_output_path=output_paths["clamp"],
            output_gear_output_path=output_paths["output_gear"],
            assembly_output_path=output_paths["assembly"],
            step_output_path=output_paths["step"],
            driver_pitch_diameter_mm=float(args.driver_pitch_diameter_mm),
            driver_thickness_mm=float(args.driver_thickness_mm),
            driver_bore_diameter_mm=float(args.driver_bore_diameter_mm),
            driver_tooth_count=float(args.driver_tooth_count),
            idler_pitch_diameter_mm=float(args.idler_pitch_diameter_mm),
            idler_thickness_mm=float(args.idler_thickness_mm),
            idler_bore_diameter_mm=float(args.idler_bore_diameter_mm),
            idler_tooth_count=float(args.idler_tooth_count),
            output_pitch_diameter_mm=float(args.driven_pitch_diameter_mm),
            output_thickness_mm=float(args.driven_thickness_mm),
            output_bore_diameter_mm=float(args.driven_bore_diameter_mm),
            output_tooth_count=float(args.driven_tooth_count),
            driver_to_idler_center_distance_mm=float(
                args.driver_idler_center_distance_mm
            ),
            idler_to_output_center_distance_mm=float(
                args.idler_driven_center_distance_mm
            ),
            mate_strategy=args.mate_strategy,
            visible=args.visible,
        )
    if mechanism_type == "slider_crank":
        required_values = {
            "crank_radius_mm": args.crank_radius_mm,
            "crank_thickness_mm": args.crank_thickness_mm,
            "bore_diameter_mm": args.bore_diameter_mm,
            "pin_diameter_mm": args.pin_diameter_mm,
            "rod_length_mm": args.rod_length_mm,
            "rod_width_mm": args.rod_width_mm,
            "rod_thickness_mm": args.rod_thickness_mm,
            "big_end_diameter_mm": args.big_end_diameter_mm,
            "small_end_diameter_mm": args.small_end_diameter_mm,
            "slider_length_mm": args.slider_length_mm,
            "slider_width_mm": args.slider_width_mm,
            "slider_thickness_mm": args.slider_thickness_mm,
            "slider_hole_diameter_mm": args.slider_hole_diameter_mm,
        }
        missing = [name for name, value in required_values.items() if value is None]
        if missing:
            parser.error(
                "slider_crank runs require: " + ", ".join(missing)
            )
        return run_slider_crank_solidworks(
            crank_output_path=output_paths["shaft"],
            rod_output_path=output_paths["clamp"],
            slider_output_path=output_paths["slider"],
            assembly_output_path=output_paths["assembly"],
            step_output_path=output_paths["step"],
            crank_radius_mm=float(args.crank_radius_mm),
            crank_thickness_mm=float(args.crank_thickness_mm),
            bore_diameter_mm=float(args.bore_diameter_mm),
            pin_diameter_mm=float(args.pin_diameter_mm),
            rod_length_mm=float(args.rod_length_mm),
            rod_width_mm=float(args.rod_width_mm),
            rod_thickness_mm=float(args.rod_thickness_mm),
            big_end_diameter_mm=float(args.big_end_diameter_mm),
            small_end_diameter_mm=float(args.small_end_diameter_mm),
            slider_length_mm=float(args.slider_length_mm),
            slider_width_mm=float(args.slider_width_mm),
            slider_thickness_mm=float(args.slider_thickness_mm),
            slider_hole_diameter_mm=float(args.slider_hole_diameter_mm),
            mate_strategy=args.mate_strategy,
            visible=args.visible,
        )
    if args.length_mm is None or args.diameter_mm is None:
        parser.error("torsion_rig runs require --length-mm and --diameter-mm.")
    jaw_length_mm = args.jaw_length_mm or max(args.diameter_mm * 2.5, 50.0)
    jaw_width_mm = args.jaw_width_mm or max(args.diameter_mm * 2.0, 40.0)
    jaw_hole_diameter_mm = args.jaw_hole_diameter_mm or (args.diameter_mm + 0.5)
    return run_solidworks(
        output_path=output_paths["shaft"],
        clamp_output_path=output_paths["clamp"],
        assembly_output_path=output_paths["assembly"],
        step_output_path=output_paths["step"],
        shaft_length_mm=args.length_mm,
        shaft_diameter_mm=args.diameter_mm,
        jaw_length_mm=jaw_length_mm,
        jaw_width_mm=jaw_width_mm,
        jaw_thickness_mm=args.jaw_thickness_mm,
        jaw_hole_diameter_mm=jaw_hole_diameter_mm,
        mate_strategy=args.mate_strategy,
        visible=args.visible,
    )


if __name__ == "__main__":
    raise SystemExit(main())
