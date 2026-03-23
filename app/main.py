from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.manager import BoardManager


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local-first CAD task board CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser("create-task", help="Create a new task")
    create_parser.add_argument("--title", required=True, help="Task title")
    create_parser.add_argument("--goal", required=True, help="User goal")
    create_parser.add_argument(
        "--required-input",
        action="append",
        default=[],
        help="Input expected by the workflow. Repeat to add more.",
    )
    create_parser.add_argument(
        "--missing-input",
        action="append",
        default=[],
        help="Input still missing from the user. Repeat to add more.",
    )
    create_parser.add_argument(
        "--approval-required",
        action="store_true",
        help="Pause at QA and wait for explicit approval.",
    )

    route_parser = subparsers.add_parser("route-task", help="Route a task forward")
    route_parser.add_argument("task_id", help="Task id")
    route_parser.add_argument(
        "--until-blocked",
        action="store_true",
        help="Keep routing until clarification, approval, or done.",
    )

    run_parser = subparsers.add_parser(
        "run-task",
        help="Run the automated worker loop for a task",
    )
    run_parser.add_argument("task_id", help="Task id")

    verify_parser = subparsers.add_parser(
        "verify-cad-runtime",
        help="Run SolidWorks runtime verification on a real Windows machine",
    )
    verify_parser.add_argument(
        "--output-dir",
        default=str(Path(__file__).resolve().parent.parent / "board" / "artifacts" / "runtime_verification"),
        help="Directory to store the sample CAD output",
    )
    verify_parser.add_argument(
        "--length-mm",
        type=float,
        default=120.0,
        help="Sample shaft length for runtime verification",
    )
    verify_parser.add_argument(
        "--diameter-mm",
        type=float,
        default=20.0,
        help="Sample shaft diameter for runtime verification",
    )
    verify_parser.add_argument(
        "--visible",
        action="store_true",
        help="Show SolidWorks during the sample generation",
    )

    verify_slider_parser = subparsers.add_parser(
        "verify-slider-crank-runtime",
        help="Run native slider-crank SolidWorks runtime verification on a real Windows machine",
    )
    verify_slider_parser.add_argument(
        "--output-dir",
        default=str(Path(__file__).resolve().parent.parent / "board" / "artifacts" / "slider_crank_runtime_verification"),
        help="Directory to store the sample slider-crank CAD output",
    )
    verify_slider_parser.add_argument(
        "--crank-radius-mm",
        type=float,
        default=40.0,
        help="Sample crank radius for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--crank-thickness-mm",
        type=float,
        default=12.0,
        help="Sample crank thickness for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--bore-diameter-mm",
        type=float,
        default=8.0,
        help="Sample crank bore diameter for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--pin-diameter-mm",
        type=float,
        default=12.0,
        help="Sample crank pin diameter for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--rod-length-mm",
        type=float,
        default=140.0,
        help="Sample connecting-rod length for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--rod-width-mm",
        type=float,
        default=24.0,
        help="Sample connecting-rod width for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--rod-thickness-mm",
        type=float,
        default=12.0,
        help="Sample connecting-rod thickness for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--big-end-diameter-mm",
        type=float,
        default=24.0,
        help="Sample connecting-rod big-end diameter for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--small-end-diameter-mm",
        type=float,
        default=18.0,
        help="Sample connecting-rod small-end diameter for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--slider-length-mm",
        type=float,
        default=70.0,
        help="Sample slider block length for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--slider-width-mm",
        type=float,
        default=45.0,
        help="Sample slider block width for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--slider-thickness-mm",
        type=float,
        default=24.0,
        help="Sample slider block thickness for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--slider-hole-diameter-mm",
        type=float,
        default=12.0,
        help="Sample slider block pin-hole diameter for slider-crank verification",
    )
    verify_slider_parser.add_argument(
        "--visible",
        action="store_true",
        help="Show SolidWorks during the sample generation",
    )

    verify_gear_parser = subparsers.add_parser(
        "verify-gear-train-runtime",
        help="Run native gear-train SolidWorks runtime verification on a real Windows machine",
    )
    verify_gear_parser.add_argument(
        "--output-dir",
        default=str(Path(__file__).resolve().parent.parent / "board" / "artifacts" / "gear_train_runtime_verification"),
        help="Directory to store the sample gear-train CAD output",
    )
    verify_gear_parser.add_argument(
        "--driver-pitch-diameter-mm",
        type=float,
        default=90.0,
        help="Sample driver gear pitch diameter for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--driver-thickness-mm",
        type=float,
        default=12.0,
        help="Sample driver gear thickness for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--driver-bore-diameter-mm",
        type=float,
        default=12.0,
        help="Sample driver gear bore diameter for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--driver-tooth-count",
        type=float,
        default=30.0,
        help="Sample driver gear tooth count for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--idler-pitch-diameter-mm",
        type=float,
        default=60.0,
        help="Sample idler gear pitch diameter for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--idler-thickness-mm",
        type=float,
        default=12.0,
        help="Sample idler gear thickness for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--idler-bore-diameter-mm",
        type=float,
        default=10.0,
        help="Sample idler gear bore diameter for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--idler-tooth-count",
        type=float,
        default=20.0,
        help="Sample idler gear tooth count for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--output-pitch-diameter-mm",
        type=float,
        default=120.0,
        help="Sample output gear pitch diameter for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--output-thickness-mm",
        type=float,
        default=14.0,
        help="Sample output gear thickness for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--output-bore-diameter-mm",
        type=float,
        default=14.0,
        help="Sample output gear bore diameter for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--output-tooth-count",
        type=float,
        default=40.0,
        help="Sample output gear tooth count for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--driver-to-idler-center-distance-mm",
        type=float,
        default=75.0,
        help="Sample driver-to-idler center distance for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--idler-to-output-center-distance-mm",
        type=float,
        default=90.0,
        help="Sample idler-to-output center distance for gear-train verification",
    )
    verify_gear_parser.add_argument(
        "--visible",
        action="store_true",
        help="Show SolidWorks during the sample generation",
    )

    verify_combined_parser = subparsers.add_parser(
        "verify-slider-crank-gear-runtime",
        aliases=["verify-combined-runtime"],
        help="Run native combined slider-crank + gear-train SolidWorks runtime verification on a real Windows machine",
    )
    verify_combined_parser.add_argument(
        "--output-dir",
        default=str(
            Path(__file__).resolve().parent.parent
            / "board"
            / "artifacts"
            / "slider_crank_gear_runtime_verification"
        ),
        help="Directory to store the sample combined CAD output",
    )
    verify_combined_parser.add_argument(
        "--visible",
        action="store_true",
        help="Show SolidWorks during the sample generation",
    )

    serve_ui_parser = subparsers.add_parser(
        "serve-ui",
        help="Run the lightweight local operator dashboard",
    )
    serve_ui_parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host interface for the local UI server.",
    )
    serve_ui_parser.add_argument(
        "--port",
        type=int,
        default=8787,
        help="Port for the local UI server.",
    )

    show_board_parser = subparsers.add_parser("show-board", help="Show board")
    show_board_parser.add_argument(
        "--json",
        action="store_true",
        help="Render as JSON instead of a table.",
    )

    show_task_parser = subparsers.add_parser("show-task", help="Show task detail")
    show_task_parser.add_argument("task_id", help="Task id")

    clarify_parser = subparsers.add_parser(
        "clarify-task",
        help="Mark missing inputs as provided",
    )
    clarify_parser.add_argument("task_id", help="Task id")
    clarify_parser.add_argument(
        "--provided-input",
        action="append",
        default=[],
        required=True,
        help="Input now provided by the user. Repeat to add more.",
    )

    approve_parser = subparsers.add_parser(
        "approve-task",
        help="Approve a task waiting for approval",
    )
    approve_parser.add_argument("task_id", help="Task id")

    return parser


def render_board(rows: list[dict[str, str]]) -> str:
    headers = ["task_id", "title", "status", "owner_agent", "current_step"]
    widths = {header: len(header) for header in headers}

    for row in rows:
        for header in headers:
            widths[header] = max(widths[header], len(str(row[header])))

    separator = " | "
    header_line = separator.join(header.ljust(widths[header]) for header in headers)
    divider = "-+-".join("-" * widths[header] for header in headers)
    data_lines = [
        separator.join(str(row[header]).ljust(widths[header]) for header in headers)
        for row in rows
    ]
    if not data_lines:
        data_lines = ["No tasks found."]
    return "\n".join([header_line, divider, *data_lines])


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    manager = BoardManager()

    if args.command == "create-task":
        task = manager.create_task(
            title=args.title,
            user_goal=args.goal,
            required_inputs=args.required_input,
            missing_inputs=args.missing_input,
            approval_required=args.approval_required,
        )
        print(json.dumps(task.to_dict(), indent=2, ensure_ascii=True))
        return 0

    if args.command == "route-task":
        task, events = manager.route_task(
            task_id=args.task_id,
            until_blocked=args.until_blocked,
        )
        print(
            json.dumps(
                {
                    "task": task.to_dict(),
                    "handoffs": events,
                },
                indent=2,
                ensure_ascii=True,
            )
        )
        return 0

    if args.command == "run-task":
        task, events = manager.run_task(args.task_id)
        print(
            json.dumps(
                {
                    "task": task.to_dict(),
                    "handoffs": events,
                },
                indent=2,
                ensure_ascii=True,
            )
        )
        return 0

    if args.command == "verify-cad-runtime":
        script_path = Path(__file__).resolve().parent.parent / "tools" / "verify_cad_runtime.py"
        command = [
            sys.executable,
            str(script_path),
            "--mechanism-type",
            "torsion_rig",
            "--output-dir",
            args.output_dir,
            "--length-mm",
            str(args.length_mm),
            "--diameter-mm",
            str(args.diameter_mm),
        ]
        if args.visible:
            command.append("--visible")
        completed = subprocess.run(command, check=False)
        return completed.returncode

    if args.command == "verify-slider-crank-runtime":
        script_path = Path(__file__).resolve().parent.parent / "tools" / "verify_cad_runtime.py"
        command = [
            sys.executable,
            str(script_path),
            "--mechanism-type",
            "slider_crank",
            "--output-dir",
            args.output_dir,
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
        ]
        if args.visible:
            command.append("--visible")
        completed = subprocess.run(command, check=False)
        return completed.returncode

    if args.command == "verify-gear-train-runtime":
        script_path = Path(__file__).resolve().parent.parent / "tools" / "verify_cad_runtime.py"
        command = [
            sys.executable,
            str(script_path),
            "--mechanism-type",
            "gear_train",
            "--output-dir",
            args.output_dir,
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
            "--output-pitch-diameter-mm",
            str(args.output_pitch_diameter_mm),
            "--output-thickness-mm",
            str(args.output_thickness_mm),
            "--output-bore-diameter-mm",
            str(args.output_bore_diameter_mm),
            "--output-tooth-count",
            str(args.output_tooth_count),
            "--driver-to-idler-center-distance-mm",
            str(args.driver_to_idler_center_distance_mm),
            "--idler-to-output-center-distance-mm",
            str(args.idler_to_output_center_distance_mm),
        ]
        if args.visible:
            command.append("--visible")
        completed = subprocess.run(command, check=False)
        return completed.returncode

    if args.command in {"verify-slider-crank-gear-runtime", "verify-combined-runtime"}:
        script_path = Path(__file__).resolve().parent.parent / "tools" / "verify_cad_runtime.py"
        command = [
            sys.executable,
            str(script_path),
            "--mechanism-type",
            "slider_crank_with_gear_train",
            "--output-dir",
            args.output_dir,
        ]
        if args.visible:
            command.append("--visible")
        completed = subprocess.run(command, check=False)
        return completed.returncode

    if args.command == "serve-ui":
        from ui.app import serve

        serve(
            base_dir=Path(__file__).resolve().parent.parent,
            host=args.host,
            port=args.port,
        )
        return 0

    if args.command == "show-board":
        rows = manager.list_board()
        if args.json:
            print(json.dumps(rows, indent=2, ensure_ascii=True))
        else:
            print(render_board(rows))
        return 0

    if args.command == "show-task":
        task = manager.get_task(args.task_id)
        print(json.dumps(task.to_dict(), indent=2, ensure_ascii=True))
        return 0

    if args.command == "clarify-task":
        task = manager.clarify_task(
            task_id=args.task_id,
            provided_inputs=args.provided_input,
        )
        print(json.dumps(task.to_dict(), indent=2, ensure_ascii=True))
        return 0

    if args.command == "approve-task":
        task = manager.approve_task(args.task_id)
        print(json.dumps(task.to_dict(), indent=2, ensure_ascii=True))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
