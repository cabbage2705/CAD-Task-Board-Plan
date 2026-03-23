from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from app.workers.cad_executor_worker import CadExecutorWorker


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify local SolidWorks CAD runtime on a real Windows machine"
    )
    parser.add_argument(
        "--mechanism-type",
        choices=(
            "torsion_rig",
            "slider_crank",
            "gear_train",
            "slider_crank_with_gear_train",
        ),
        default="torsion_rig",
        help="Native CAD family to smoke test.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT_DIR / "board" / "artifacts" / "runtime_verification"),
        help="Directory to store the sample CAD output",
    )
    parser.add_argument(
        "--length-mm",
        type=float,
        default=120.0,
        help="Sample shaft length for torsion runtime verification",
    )
    parser.add_argument(
        "--diameter-mm",
        type=float,
        default=20.0,
        help="Sample shaft diameter for torsion runtime verification",
    )
    parser.add_argument(
        "--crank-radius-mm",
        type=float,
        default=40.0,
        help="Sample crank radius for slider-crank runtime verification",
    )
    parser.add_argument(
        "--crank-thickness-mm",
        type=float,
        default=12.0,
        help="Sample crank thickness for slider-crank runtime verification",
    )
    parser.add_argument(
        "--bore-diameter-mm",
        type=float,
        default=8.0,
        help="Sample crank bore diameter for slider-crank runtime verification",
    )
    parser.add_argument(
        "--pin-diameter-mm",
        type=float,
        default=12.0,
        help="Sample crank pin diameter for slider-crank runtime verification",
    )
    parser.add_argument(
        "--rod-length-mm",
        type=float,
        default=140.0,
        help="Sample connecting-rod length for slider-crank runtime verification",
    )
    parser.add_argument(
        "--rod-width-mm",
        type=float,
        default=24.0,
        help="Sample connecting-rod width for slider-crank runtime verification",
    )
    parser.add_argument(
        "--rod-thickness-mm",
        type=float,
        default=12.0,
        help="Sample connecting-rod thickness for slider-crank runtime verification",
    )
    parser.add_argument(
        "--big-end-diameter-mm",
        type=float,
        default=24.0,
        help="Sample connecting-rod big-end diameter for slider-crank runtime verification",
    )
    parser.add_argument(
        "--small-end-diameter-mm",
        type=float,
        default=18.0,
        help="Sample connecting-rod small-end diameter for slider-crank runtime verification",
    )
    parser.add_argument(
        "--slider-length-mm",
        type=float,
        default=70.0,
        help="Sample slider block length for slider-crank runtime verification",
    )
    parser.add_argument(
        "--slider-width-mm",
        type=float,
        default=45.0,
        help="Sample slider block width for slider-crank runtime verification",
    )
    parser.add_argument(
        "--slider-thickness-mm",
        type=float,
        default=24.0,
        help="Sample slider block thickness for slider-crank runtime verification",
    )
    parser.add_argument(
        "--slider-hole-diameter-mm",
        type=float,
        default=12.0,
        help="Sample slider block pin-hole diameter for slider-crank runtime verification",
    )
    parser.add_argument(
        "--driver-pitch-diameter-mm",
        type=float,
        default=90.0,
        help="Sample driver gear pitch diameter for gear-train runtime verification",
    )
    parser.add_argument(
        "--driver-thickness-mm",
        type=float,
        default=12.0,
        help="Sample driver gear thickness for gear-train runtime verification",
    )
    parser.add_argument(
        "--driver-bore-diameter-mm",
        type=float,
        default=12.0,
        help="Sample driver gear bore diameter for gear-train runtime verification",
    )
    parser.add_argument(
        "--driver-tooth-count",
        type=float,
        default=30.0,
        help="Sample driver gear tooth count for gear-train runtime verification",
    )
    parser.add_argument(
        "--idler-pitch-diameter-mm",
        type=float,
        default=60.0,
        help="Sample idler gear pitch diameter for gear-train runtime verification",
    )
    parser.add_argument(
        "--idler-thickness-mm",
        type=float,
        default=12.0,
        help="Sample idler gear thickness for gear-train runtime verification",
    )
    parser.add_argument(
        "--idler-bore-diameter-mm",
        type=float,
        default=10.0,
        help="Sample idler gear bore diameter for gear-train runtime verification",
    )
    parser.add_argument(
        "--idler-tooth-count",
        type=float,
        default=20.0,
        help="Sample idler gear tooth count for gear-train runtime verification",
    )
    parser.add_argument(
        "--output-pitch-diameter-mm",
        type=float,
        default=120.0,
        help="Sample output gear pitch diameter for gear-train runtime verification",
    )
    parser.add_argument(
        "--output-thickness-mm",
        type=float,
        default=14.0,
        help="Sample output gear thickness for gear-train runtime verification",
    )
    parser.add_argument(
        "--output-bore-diameter-mm",
        type=float,
        default=14.0,
        help="Sample output gear bore diameter for gear-train runtime verification",
    )
    parser.add_argument(
        "--output-tooth-count",
        type=float,
        default=40.0,
        help="Sample output gear tooth count for gear-train runtime verification",
    )
    parser.add_argument(
        "--driver-to-idler-center-distance-mm",
        type=float,
        default=75.0,
        help="Sample driver-to-idler center distance for gear-train runtime verification",
    )
    parser.add_argument(
        "--idler-to-output-center-distance-mm",
        type=float,
        default=90.0,
        help="Sample idler-to-output center distance for gear-train runtime verification",
    )
    parser.add_argument(
        "--visible",
        action="store_true",
        help="Show the SolidWorks UI while running the sample generation",
    )
    return parser


def print_check(name: str, passed: bool, detail: str) -> None:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}: {detail}")


def resolve_runner_command() -> tuple[list[str] | None, str]:
    raw_command = os.environ.get("CAD_RUNNER_COMMAND", "").strip()
    if not raw_command:
        return None, "CAD_RUNNER_COMMAND is missing."
    return shlex.split(raw_command, posix=False), ""


def resolve_template_path() -> tuple[Path | None, str]:
    template_value = os.environ.get("SOLIDWORKS_PART_TEMPLATE", "").strip()
    if not template_value:
        return None, "SOLIDWORKS_PART_TEMPLATE is missing."
    template_path = Path(template_value).expanduser()
    if not template_path.exists():
        return None, f"SOLIDWORKS_PART_TEMPLATE does not exist: {template_path}"
    return template_path, ""


def run_subprocess(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def build_torsion_runtime_spec(
    output_dir: Path,
    args: argparse.Namespace,
) -> dict[str, object]:
    output_path = output_dir / "main_torsion_shaft.sldprt"
    clamp_output_path = output_dir / "clamp_jaw.sldprt"
    assembly_output_path = output_dir / "torsion_machine_assembly.sldasm"
    step_output_path = output_dir / "assembly.step"
    return {
        "sample_command_args": [
            "--output",
            str(output_path),
            "--clamp-output",
            str(clamp_output_path),
            "--assembly-output",
            str(assembly_output_path),
            "--step-output",
            str(step_output_path),
            "--length-mm",
            str(args.length_mm),
            "--diameter-mm",
            str(args.diameter_mm),
        ],
        "cad_parameters": {
            "shaft": {
                "part_name": "main_torsion_shaft",
                "shaft_length_mm": args.length_mm,
                "shaft_diameter_mm": args.diameter_mm,
            },
            "clamp_jaw": {
                "part_name": "clamp_jaw",
                "jaw_length_mm": max(args.diameter_mm * 2.5, 50.0),
                "jaw_width_mm": max(args.diameter_mm * 2.0, 40.0),
                "jaw_thickness_mm": 20.0,
                "jaw_hole_diameter_mm": args.diameter_mm + 0.5,
            },
            "assembly": {
                "assembly_name": "torsion_machine_assembly",
                "mate_strategy": "basic_alignment",
            },
        },
        "generated_paths": {
            "shaft": output_path,
            "clamp": clamp_output_path,
            "assembly": assembly_output_path,
            "step": step_output_path,
            "manifest": output_dir / "cad_manifest.json",
            "native_files": [
                output_path,
                clamp_output_path,
                assembly_output_path,
            ],
        },
        "existence_checks": [
            ("output part exists", output_path),
            ("clamp part exists", clamp_output_path),
            ("assembly exists", assembly_output_path),
            ("STEP export exists", step_output_path),
        ],
    }


def build_slider_crank_runtime_spec(
    output_dir: Path,
    args: argparse.Namespace,
) -> dict[str, object]:
    crank_output_path = output_dir / "crank_disk.sldprt"
    rod_output_path = output_dir / "connecting_rod.sldprt"
    slider_output_path = output_dir / "slider_block.sldprt"
    assembly_output_path = output_dir / "slider_crank_assembly.sldasm"
    step_output_path = output_dir / "assembly.step"
    return {
        "sample_command_args": [
            "--mechanism-type",
            "slider_crank",
            "--output",
            str(crank_output_path),
            "--rod-output",
            str(rod_output_path),
            "--slider-output",
            str(slider_output_path),
            "--assembly-output",
            str(assembly_output_path),
            "--step-output",
            str(step_output_path),
            "--crank-radius-mm",
            str(args.crank_radius_mm),
            "--crank-thickness-mm",
            str(args.crank_thickness_mm),
            "--bore-diameter-mm",
            str(args.bore_diameter_mm),
            "--pin-diameter-mm",
            str(args.pin_diameter_mm),
            "--rod-length-mm",
            str(args.rod_length_mm),
            "--rod-width-mm",
            str(args.rod_width_mm),
            "--rod-thickness-mm",
            str(args.rod_thickness_mm),
            "--big-end-diameter-mm",
            str(args.big_end_diameter_mm),
            "--small-end-diameter-mm",
            str(args.small_end_diameter_mm),
            "--slider-length-mm",
            str(args.slider_length_mm),
            "--slider-width-mm",
            str(args.slider_width_mm),
            "--slider-thickness-mm",
            str(args.slider_thickness_mm),
            "--slider-hole-diameter-mm",
            str(args.slider_hole_diameter_mm),
        ],
        "cad_parameters": {
            "mechanism": {
                "mechanism_type": "slider_crank",
            },
            "crank_disk": {
                "part_name": "crank_disk",
                "crank_radius_mm": args.crank_radius_mm,
                "crank_thickness_mm": args.crank_thickness_mm,
                "bore_diameter_mm": args.bore_diameter_mm,
                "pin_diameter_mm": args.pin_diameter_mm,
            },
            "connecting_rod": {
                "part_name": "connecting_rod",
                "rod_length_mm": args.rod_length_mm,
                "rod_width_mm": args.rod_width_mm,
                "rod_thickness_mm": args.rod_thickness_mm,
                "big_end_diameter_mm": args.big_end_diameter_mm,
                "small_end_diameter_mm": args.small_end_diameter_mm,
            },
            "slider_block": {
                "part_name": "slider_block",
                "slider_length_mm": args.slider_length_mm,
                "slider_width_mm": args.slider_width_mm,
                "slider_thickness_mm": args.slider_thickness_mm,
                "pin_hole_diameter_mm": args.slider_hole_diameter_mm,
            },
            "assembly": {
                "assembly_name": "slider_crank_assembly",
                "mate_strategy": "basic_alignment",
            },
        },
        "generated_paths": {
            "shaft": crank_output_path,
            "clamp": rod_output_path,
            "slider": slider_output_path,
            "assembly": assembly_output_path,
            "step": step_output_path,
            "manifest": output_dir / "cad_manifest.json",
            "native_files": [
                crank_output_path,
                rod_output_path,
                slider_output_path,
                assembly_output_path,
            ],
        },
        "existence_checks": [
            ("crank part exists", crank_output_path),
            ("connecting rod exists", rod_output_path),
            ("slider block exists", slider_output_path),
            ("assembly exists", assembly_output_path),
            ("STEP export exists", step_output_path),
        ],
    }


def build_gear_train_runtime_spec(
    output_dir: Path,
    args: argparse.Namespace,
) -> dict[str, object]:
    driver_output_path = output_dir / "driver_gear.sldprt"
    idler_output_path = output_dir / "idler_gear.sldprt"
    output_gear_path = output_dir / "output_gear.sldprt"
    assembly_output_path = output_dir / "gear_train_assembly.sldasm"
    step_output_path = output_dir / "assembly.step"
    return {
        "sample_command_args": [
            "--mechanism-type",
            "gear_train",
            "--output",
            str(driver_output_path),
            "--idler-output",
            str(idler_output_path),
            "--driven-output",
            str(output_gear_path),
            "--assembly-output",
            str(assembly_output_path),
            "--step-output",
            str(step_output_path),
            "--driver-pitch-diameter-mm",
            str(args.driver_pitch_diameter_mm),
            "--driver-thickness-mm",
            str(args.driver_thickness_mm),
            "--driver-bore-diameter-mm",
            str(args.driver_bore_diameter_mm),
            "--driver-tooth-count",
            str(args.driver_tooth_count),
            "--idler-pitch-diameter-mm",
            str(args.idler_pitch_diameter_mm),
            "--idler-thickness-mm",
            str(args.idler_thickness_mm),
            "--idler-bore-diameter-mm",
            str(args.idler_bore_diameter_mm),
            "--idler-tooth-count",
            str(args.idler_tooth_count),
            "--driven-pitch-diameter-mm",
            str(args.output_pitch_diameter_mm),
            "--driven-thickness-mm",
            str(args.output_thickness_mm),
            "--driven-bore-diameter-mm",
            str(args.output_bore_diameter_mm),
            "--driven-tooth-count",
            str(args.output_tooth_count),
            "--driver-idler-center-distance-mm",
            str(args.driver_to_idler_center_distance_mm),
            "--idler-driven-center-distance-mm",
            str(args.idler_to_output_center_distance_mm),
        ],
        "cad_parameters": {
            "mechanism": {
                "mechanism_type": "gear_train",
            },
            "driver_gear": {
                "part_name": "driver_gear",
                "pitch_diameter_mm": args.driver_pitch_diameter_mm,
                "thickness_mm": args.driver_thickness_mm,
                "bore_diameter_mm": args.driver_bore_diameter_mm,
                "tooth_count": args.driver_tooth_count,
            },
            "idler_gear": {
                "part_name": "idler_gear",
                "pitch_diameter_mm": args.idler_pitch_diameter_mm,
                "thickness_mm": args.idler_thickness_mm,
                "bore_diameter_mm": args.idler_bore_diameter_mm,
                "tooth_count": args.idler_tooth_count,
            },
            "output_gear": {
                "part_name": "output_gear",
                "pitch_diameter_mm": args.output_pitch_diameter_mm,
                "thickness_mm": args.output_thickness_mm,
                "bore_diameter_mm": args.output_bore_diameter_mm,
                "tooth_count": args.output_tooth_count,
            },
            "assembly": {
                "assembly_name": "gear_train_assembly",
                "mate_strategy": "basic_alignment",
                "driver_to_idler_center_distance_mm": args.driver_to_idler_center_distance_mm,
                "idler_to_output_center_distance_mm": args.idler_to_output_center_distance_mm,
            },
        },
        "generated_paths": {
            "shaft": driver_output_path,
            "clamp": idler_output_path,
            "output_gear": output_gear_path,
            "assembly": assembly_output_path,
            "step": step_output_path,
            "manifest": output_dir / "cad_manifest.json",
            "native_files": [
                driver_output_path,
                idler_output_path,
                output_gear_path,
                assembly_output_path,
            ],
        },
        "existence_checks": [
            ("driver gear exists", driver_output_path),
            ("idler gear exists", idler_output_path),
            ("output gear exists", output_gear_path),
            ("assembly exists", assembly_output_path),
            ("STEP export exists", step_output_path),
        ],
    }


def build_slider_crank_with_gear_train_runtime_spec(
    output_dir: Path,
    args: argparse.Namespace,
) -> dict[str, object]:
    crank_output_path = output_dir / "crank_disk.sldprt"
    rod_output_path = output_dir / "connecting_rod.sldprt"
    slider_output_path = output_dir / "slider_block.sldprt"
    driver_output_path = output_dir / "driver_gear.sldprt"
    idler_output_path = output_dir / "idler_gear.sldprt"
    output_gear_path = output_dir / "output_gear.sldprt"
    assembly_output_path = output_dir / "slider_crank_gear_train_assembly.sldasm"
    step_output_path = output_dir / "assembly.step"
    return {
        "sample_command_args": [
            "--mechanism-type",
            "slider_crank_with_gear_train",
            "--output",
            str(crank_output_path),
            "--rod-output",
            str(rod_output_path),
            "--slider-output",
            str(slider_output_path),
            "--driver-output",
            str(driver_output_path),
            "--idler-output",
            str(idler_output_path),
            "--driven-output",
            str(output_gear_path),
            "--assembly-output",
            str(assembly_output_path),
            "--step-output",
            str(step_output_path),
            "--crank-radius-mm",
            str(args.crank_radius_mm),
            "--crank-thickness-mm",
            str(args.crank_thickness_mm),
            "--bore-diameter-mm",
            str(args.bore_diameter_mm),
            "--pin-diameter-mm",
            str(args.pin_diameter_mm),
            "--rod-length-mm",
            str(args.rod_length_mm),
            "--rod-width-mm",
            str(args.rod_width_mm),
            "--rod-thickness-mm",
            str(args.rod_thickness_mm),
            "--big-end-diameter-mm",
            str(args.big_end_diameter_mm),
            "--small-end-diameter-mm",
            str(args.small_end_diameter_mm),
            "--slider-length-mm",
            str(args.slider_length_mm),
            "--slider-width-mm",
            str(args.slider_width_mm),
            "--slider-thickness-mm",
            str(args.slider_thickness_mm),
            "--slider-hole-diameter-mm",
            str(args.slider_hole_diameter_mm),
            "--driver-pitch-diameter-mm",
            str(args.driver_pitch_diameter_mm),
            "--driver-thickness-mm",
            str(args.driver_thickness_mm),
            "--driver-bore-diameter-mm",
            str(args.driver_bore_diameter_mm),
            "--driver-tooth-count",
            str(args.driver_tooth_count),
            "--idler-pitch-diameter-mm",
            str(args.idler_pitch_diameter_mm),
            "--idler-thickness-mm",
            str(args.idler_thickness_mm),
            "--idler-bore-diameter-mm",
            str(args.idler_bore_diameter_mm),
            "--idler-tooth-count",
            str(args.idler_tooth_count),
            "--driven-pitch-diameter-mm",
            str(args.output_pitch_diameter_mm),
            "--driven-thickness-mm",
            str(args.output_thickness_mm),
            "--driven-bore-diameter-mm",
            str(args.output_bore_diameter_mm),
            "--driven-tooth-count",
            str(args.output_tooth_count),
            "--driver-idler-center-distance-mm",
            str(args.driver_to_idler_center_distance_mm),
            "--idler-driven-center-distance-mm",
            str(args.idler_to_output_center_distance_mm),
        ],
        "cad_parameters": {
            "mechanism": {
                "mechanism_type": "slider_crank_with_gear_train",
            },
            "crank_disk": {
                "part_name": "crank_disk",
                "crank_radius_mm": args.crank_radius_mm,
                "crank_thickness_mm": args.crank_thickness_mm,
                "bore_diameter_mm": args.bore_diameter_mm,
                "pin_diameter_mm": args.pin_diameter_mm,
            },
            "connecting_rod": {
                "part_name": "connecting_rod",
                "rod_length_mm": args.rod_length_mm,
                "rod_width_mm": args.rod_width_mm,
                "rod_thickness_mm": args.rod_thickness_mm,
                "big_end_diameter_mm": args.big_end_diameter_mm,
                "small_end_diameter_mm": args.small_end_diameter_mm,
            },
            "slider_block": {
                "part_name": "slider_block",
                "slider_length_mm": args.slider_length_mm,
                "slider_width_mm": args.slider_width_mm,
                "slider_thickness_mm": args.slider_thickness_mm,
                "pin_hole_diameter_mm": args.slider_hole_diameter_mm,
            },
            "driver_gear": {
                "part_name": "driver_gear",
                "pitch_diameter_mm": args.driver_pitch_diameter_mm,
                "thickness_mm": args.driver_thickness_mm,
                "bore_diameter_mm": args.driver_bore_diameter_mm,
                "tooth_count": args.driver_tooth_count,
            },
            "idler_gear": {
                "part_name": "idler_gear",
                "pitch_diameter_mm": args.idler_pitch_diameter_mm,
                "thickness_mm": args.idler_thickness_mm,
                "bore_diameter_mm": args.idler_bore_diameter_mm,
                "tooth_count": args.idler_tooth_count,
            },
            "output_gear": {
                "part_name": "output_gear",
                "pitch_diameter_mm": args.output_pitch_diameter_mm,
                "thickness_mm": args.output_thickness_mm,
                "bore_diameter_mm": args.output_bore_diameter_mm,
                "tooth_count": args.output_tooth_count,
            },
            "assembly": {
                "assembly_name": "slider_crank_gear_train_assembly",
                "mate_strategy": "basic_alignment",
                "driver_to_idler_center_distance_mm": args.driver_to_idler_center_distance_mm,
                "idler_to_output_center_distance_mm": args.idler_to_output_center_distance_mm,
            },
        },
        "generated_paths": {
            "shaft": crank_output_path,
            "clamp": rod_output_path,
            "slider": slider_output_path,
            "driver_gear": driver_output_path,
            "idler_gear": idler_output_path,
            "output_gear": output_gear_path,
            "assembly": assembly_output_path,
            "step": step_output_path,
            "manifest": output_dir / "cad_manifest.json",
            "native_files": [
                crank_output_path,
                rod_output_path,
                slider_output_path,
                driver_output_path,
                idler_output_path,
                output_gear_path,
                assembly_output_path,
            ],
        },
        "existence_checks": [
            ("crank part exists", crank_output_path),
            ("connecting rod exists", rod_output_path),
            ("slider block exists", slider_output_path),
            ("driver gear exists", driver_output_path),
            ("idler gear exists", idler_output_path),
            ("output gear exists", output_gear_path),
            ("assembly exists", assembly_output_path),
            ("STEP export exists", step_output_path),
        ],
    }


def build_runtime_spec(
    output_dir: Path,
    args: argparse.Namespace,
) -> dict[str, object]:
    if args.mechanism_type == "slider_crank_with_gear_train":
        return build_slider_crank_with_gear_train_runtime_spec(output_dir, args)
    if args.mechanism_type == "gear_train":
        return build_gear_train_runtime_spec(output_dir, args)
    if args.mechanism_type == "slider_crank":
        return build_slider_crank_runtime_spec(output_dir, args)
    return build_torsion_runtime_spec(output_dir, args)


def verify_runtime(args: argparse.Namespace) -> int:
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    runner_command, runner_error = resolve_runner_command()
    template_path, template_error = resolve_template_path()

    all_passed = True
    print_check(
        "CAD_RUNNER_COMMAND configured",
        not bool(runner_error),
        runner_error or "Runner command is configured.",
    )
    if runner_error:
        all_passed = False

    print_check(
        "SOLIDWORKS_PART_TEMPLATE configured",
        not bool(template_error),
        template_error or f"Template path found: {template_path}",
    )
    if template_error:
        all_passed = False

    if runner_error:
        return 1

    health_command = [*runner_command, "health-check"]
    health_completed = run_subprocess(health_command, cwd=ROOT_DIR)
    health_stdout = health_completed.stdout.strip()
    health_stderr = health_completed.stderr.strip()
    print_check(
        "local_cad_runner health-check",
        health_completed.returncode == 0,
        health_stdout or health_stderr or "No output returned.",
    )
    if health_completed.returncode != 0:
        all_passed = False

    runtime_spec = build_runtime_spec(output_dir, args)
    sample_command = [*runner_command, *runtime_spec["sample_command_args"]]
    if args.visible:
        sample_command.append("--visible")
    sample_completed = run_subprocess(sample_command, cwd=ROOT_DIR)

    stdout_log_path = output_dir / "runner_stdout.log"
    stderr_log_path = output_dir / "runner_stderr.log"
    stdout_log_path.write_text(sample_completed.stdout or "", encoding="utf-8")
    stderr_log_path.write_text(sample_completed.stderr or "", encoding="utf-8")

    manifest_path = runtime_spec["generated_paths"]["manifest"]
    manifest: dict[str, object] | None = None
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest = None

    worker = CadExecutorWorker()
    manifest_valid = bool(
        manifest
        and worker.validate_manifest(
            manifest=manifest,
            generated_paths=runtime_spec["generated_paths"],
            cad_parameters=runtime_spec["cad_parameters"],
        )
    )

    print_check(
        "sample CAD generation command",
        sample_completed.returncode == 0,
        sample_completed.stdout.strip()
        or sample_completed.stderr.strip()
        or "Sample generation finished.",
    )
    if sample_completed.returncode != 0:
        all_passed = False

    for label, path in runtime_spec["existence_checks"]:
        print_check(label, path.exists(), str(path))
        if not path.exists():
            all_passed = False

    print_check(
        "cad_manifest.json valid",
        manifest_valid,
        str(manifest_path),
    )
    if not manifest_valid:
        all_passed = False

    print(f"runner_stdout.log: {stdout_log_path}")
    print(f"runner_stderr.log: {stderr_log_path}")
    return 0 if all_passed else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return verify_runtime(args)


if __name__ == "__main__":
    raise SystemExit(main())
