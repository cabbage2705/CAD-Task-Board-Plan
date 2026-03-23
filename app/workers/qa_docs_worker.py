from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from app.models import Task


@dataclass
class QaDocsResult:
    success: bool
    summary_path: Path | None
    approval_packet_path: Path | None
    release_packet_path: Path | None
    next_step: str
    release_readiness: str
    error: str = ""


class QaDocsWorker:
    def run(self, task: Task, artifact_dir: Path) -> QaDocsResult:
        spec_path = artifact_dir / "spec.json"
        check_report_path = artifact_dir / "check_report.json"
        manifest_path = artifact_dir / "cad_manifest.json"
        package_summary_path = artifact_dir / "package_summary.json"
        bom_path = artifact_dir / "bom.csv"

        if not spec_path.exists():
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs could not find spec.json.",
            )

        if not check_report_path.exists():
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs could not find check_report.json.",
            )

        if not manifest_path.exists():
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs could not find cad_manifest.json.",
            )

        if not package_summary_path.exists():
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs could not find package_summary.json.",
            )

        if not bom_path.exists():
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs could not find bom.csv.",
            )

        try:
            with spec_path.open("r", encoding="utf-8") as handle:
                spec = json.load(handle)
            with check_report_path.open("r", encoding="utf-8") as handle:
                report = json.load(handle)
            with manifest_path.open("r", encoding="utf-8") as handle:
                manifest = json.load(handle)
            with package_summary_path.open("r", encoding="utf-8") as handle:
                package_summary = json.load(handle)
        except json.JSONDecodeError:
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs could not parse one of the required artifacts.",
            )

        if not self._validate_loaded_contracts(
            manifest=manifest,
            package_summary=package_summary,
        ):
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs received an invalid manifest or package_summary contract.",
            )

        artifact_names = sorted(
            path.name for path in artifact_dir.iterdir() if path.is_file()
        )
        next_step = (
            "Wait for user approval."
            if task.approval_required
            else "Mark the task as done."
        )
        generated_files = manifest.get("generated_files", [])
        assembly_path = manifest.get("assembly_file", "torsion_machine_assembly.sldasm")
        assembly_status = manifest.get("assembly_status", "unknown")
        mate_attempted = manifest.get("mate_attempted", False)
        mate_succeeded = manifest.get("mate_succeeded", False)
        mate_count = manifest.get("mate_count", 0)
        release_readiness = package_summary.get(
            "release_readiness",
            manifest.get("release_readiness", "not_release_ready"),
        )
        warnings = package_summary.get("warnings", [])
        warning_severity_summary = package_summary.get("warning_severity_summary", {})
        release_blockers = package_summary.get("release_blockers", [])
        diagnostics_refs = package_summary.get("diagnostics_refs", {})
        assembly_quality_summary = package_summary.get("assembly_quality_summary", {})
        post_mate_validation_status = package_summary.get(
            "post_mate_validation_status",
            manifest.get("post_mate_validation_status", "failed"),
        )
        failed_mate_details = package_summary.get("failed_mate_details", [])
        floating_component_hints = package_summary.get("floating_component_hints", [])
        floating_component_details = package_summary.get("floating_component_details", [])
        underconstrained_component_hints = package_summary.get(
            "underconstrained_component_hints",
            [],
        )
        mate_attempt_summary = package_summary.get("mate_attempt_summary", {})
        mate_failure_summary = package_summary.get("mate_failure_summary", [])
        repair_attempted = package_summary.get("repair_attempted", False)
        repair_succeeded = package_summary.get("repair_succeeded", False)
        pdf_export_attempted = package_summary.get("pdf_export_attempted", False)
        pdf_export_succeeded = package_summary.get("pdf_export_succeeded", False)
        pdf_files = package_summary.get("pdf_files", [])
        pdf_export_status = package_summary.get(
            "pdf_export_status",
            manifest.get("pdf_export_status", "pdf_export_not_available"),
        )
        pdf_export_warnings = package_summary.get("pdf_export_warnings", [])
        pdf_limitations = package_summary.get("pdf_limitations", [])
        pdf_runtime_notes = package_summary.get("pdf_runtime_notes", [])
        pdf_export_summary = package_summary.get("pdf_export_summary", {})
        pdf_quality_notes = package_summary.get("pdf_quality_notes", [])
        known_limitations = package_summary.get("known_limitations", [])
        packet_files = package_summary.get("packet_files", {})
        runner_input_schema_version = package_summary.get(
            "runner_input_schema_version",
            "",
        )
        runner_input_file = package_summary.get("runner_input_file", "")
        mate_plan = package_summary.get("mate_plan", {})
        mate_plan_summary = package_summary.get("mate_plan_summary", {})
        bom_summary = package_summary.get("bom_summary", {})
        bom_row_count = package_summary.get("bom_row_count", 0)
        bom_fields_present = package_summary.get("bom_fields_present", [])
        bom_quality_notes = package_summary.get("bom_quality_notes", [])
        missing_bom_metadata = package_summary.get("missing_bom_metadata", [])
        floating_components_detected = package_summary.get(
            "floating_components_detected",
            manifest.get("floating_components_detected", 0),
        )
        neutral_files = package_summary.get("exported_neutral_files", [])
        if not isinstance(generated_files, list):
            generated_files = []
        if not isinstance(neutral_files, list):
            neutral_files = []
        if not isinstance(warnings, list):
            warnings = []
        if not isinstance(release_blockers, list):
            release_blockers = []
        if not isinstance(failed_mate_details, list):
            failed_mate_details = []
        if not isinstance(floating_component_hints, list):
            floating_component_hints = []
        if not isinstance(floating_component_details, list):
            floating_component_details = []
        if not isinstance(underconstrained_component_hints, list):
            underconstrained_component_hints = []
        if not isinstance(mate_attempt_summary, dict):
            mate_attempt_summary = {}
        if not isinstance(mate_failure_summary, list):
            mate_failure_summary = []
        if not isinstance(pdf_files, list):
            pdf_files = []
        if not isinstance(pdf_export_warnings, list):
            pdf_export_warnings = []
        if not isinstance(pdf_limitations, list):
            pdf_limitations = []
        if not isinstance(pdf_runtime_notes, list):
            pdf_runtime_notes = []
        if not isinstance(pdf_export_summary, dict):
            pdf_export_summary = {}
        if not isinstance(pdf_quality_notes, list):
            pdf_quality_notes = []
        if not isinstance(known_limitations, list):
            known_limitations = []
        if not isinstance(packet_files, dict):
            packet_files = {}
        if not isinstance(mate_plan, dict):
            mate_plan = {}
        if not isinstance(mate_plan_summary, dict):
            mate_plan_summary = {}
        if not isinstance(bom_summary, dict):
            bom_summary = {}
        if not isinstance(bom_fields_present, list):
            bom_fields_present = []
        if not isinstance(bom_quality_notes, list):
            bom_quality_notes = []
        if not isinstance(missing_bom_metadata, list):
            missing_bom_metadata = []
        failed_mate_details_text = "; ".join(
            f"{item.get('mate_type', 'unknown')}@{item.get('stage', 'unknown')}: {item.get('error_message', '')}"
            for item in failed_mate_details
            if isinstance(item, dict)
        )

        approval_packet_path = artifact_dir / "approval_packet.json"
        release_packet_path = artifact_dir / "release_packet.json"
        approval_packet = self._build_approval_packet(
            task=task,
            spec=spec,
            report=report,
            manifest=manifest,
            package_summary=package_summary,
            generated_files=generated_files,
            neutral_files=neutral_files,
            warnings=warnings,
        )
        self._write_json(approval_packet_path, approval_packet)
        if not self._validate_approval_packet(
            approval_packet=approval_packet,
            generated_files=generated_files,
            neutral_files=neutral_files,
            warnings=warnings,
            release_readiness=str(release_readiness),
            report=report,
            manifest=manifest,
            package_summary=package_summary,
        ):
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs generated an invalid approval_packet.json.",
            )

        if release_readiness == "release_ready":
            release_packet = self._build_release_packet(
                approval_packet=approval_packet,
                package_summary=package_summary,
                manifest=manifest,
                artifact_dir=artifact_dir,
                bom_path=bom_path,
            )
            self._write_json(release_packet_path, release_packet)
            if not self._validate_release_packet(
                release_packet=release_packet,
                approval_packet=approval_packet,
                artifact_dir=artifact_dir,
                bom_path=bom_path,
            ):
                return QaDocsResult(
                    success=False,
                    summary_path=None,
                    approval_packet_path=None,
                    release_packet_path=None,
                    next_step="failed",
                    release_readiness="not_release_ready",
                    error="qa_docs generated an invalid release_packet.json.",
                )
        elif release_packet_path.exists():
            release_packet_path.unlink()

        missing_pdf_files = []
        if isinstance(pdf_export_summary.get("missing_files"), list):
            missing_pdf_files = [str(item) for item in pdf_export_summary["missing_files"]]
        missing_bom_text = "; ".join(
            f"{item.get('file_name', 'unknown')} missing {', '.join(item.get('missing_fields', []))}"
            for item in missing_bom_metadata
            if isinstance(item, dict)
        )
        recommended_next_action = self._build_recommended_next_action(
            next_step=next_step,
            release_readiness=str(release_readiness),
            release_blockers=[str(item) for item in release_blockers],
            missing_bom_metadata=missing_bom_metadata,
            pdf_export_status=str(pdf_export_status),
            pdf_limitations=[str(item) for item in pdf_limitations],
        )

        summary_lines = [
            f"# {spec.get('title', task.title)}",
            "",
            "## Package classification",
            f"- Task ID: {task.task_id}",
            f"- Design family: {package_summary.get('design_family', spec.get('design_family', 'unknown'))}",
            f"- Mechanism type: {package_summary.get('mechanism_type', spec.get('mechanism_type', 'unknown'))}",
            f"- Generation strategy: {package_summary.get('generation_strategy', spec.get('generation_strategy', 'unknown'))}",
            f"- Release classification: {release_readiness}",
            f"- Release readiness: {release_readiness}",
            "",
            "## Engineering status",
            f"- Checker status: {report.get('status', 'UNKNOWN')}",
            f"- Safety factor: {report.get('numeric_results', {}).get('safety_factor', 'n/a')}",
            "",
            "## CAD artifacts",
            (
                f"- Planned mechanism parts: {', '.join(str(item) for item in spec.get('parts_to_generate', []))}"
                if isinstance(spec.get("parts_to_generate"), list) and spec.get("parts_to_generate")
                else "- Planned mechanism parts: none"
            ),
            f"- Native CAD files: {', '.join(generated_files) if generated_files else 'none'}",
            f"- Assembly path: {assembly_path}",
            f"- File artifacts hien co: {', '.join(artifact_names) if artifact_names else 'none'}",
            "",
            "## BOM",
            f"- BOM file: {bom_path.name}",
            f"- BOM rows: {bom_row_count}",
            f"- BOM fields present: {', '.join(str(item) for item in bom_fields_present) if bom_fields_present else 'none'}",
            (
                f"- Missing BOM metadata: {missing_bom_text}"
                if missing_bom_text
                else "- Missing BOM metadata: none"
            ),
            f"- BOM quality notes: {'; '.join(str(item) for item in bom_quality_notes) if bom_quality_notes else 'none'}",
            "",
            "## Review artifacts",
            f"- Neutral review files: {', '.join(neutral_files) if neutral_files else 'none'}",
            f"- Package summary: {package_summary_path.name}",
            f"- Approval packet: {approval_packet_path.name}",
            f"- Runner input schema: {runner_input_schema_version or 'unknown'}",
            f"- Runner input file: {runner_input_file or 'not generated'}",
            (
                f"- Release packet: {release_packet_path.name}"
                if release_readiness == "release_ready"
                else "- Release packet: not generated because release governance did not classify this package as release_ready."
            ),
            "",
            "## PDF artifacts",
            f"- PDF export attempted: {pdf_export_attempted}",
            f"- PDF export succeeded: {pdf_export_succeeded}",
            f"- PDF export status: {pdf_export_status}",
            f"- PDF files: {', '.join(str(item) for item in pdf_files) if pdf_files else 'none'}",
            (
                f"- Missing PDF files: {', '.join(missing_pdf_files)}"
                if missing_pdf_files
                else "- Missing PDF files: none"
            ),
            (
                f"- PDF limitations: {'; '.join(str(item) for item in pdf_limitations)}"
                if pdf_limitations
                else "- PDF limitations: none"
            ),
            (
                f"- PDF runtime notes: {'; '.join(str(item) for item in pdf_runtime_notes)}"
                if pdf_runtime_notes
                else "- PDF runtime notes: none"
            ),
            (
                f"- PDF quality notes: {'; '.join(str(item) for item in pdf_quality_notes)}"
                if pdf_quality_notes
                else "- PDF quality notes: none"
            ),
            "",
            "## Assembly quality",
            f"- Assembly status: {assembly_status}",
            f"- Post-mate validation: {post_mate_validation_status}",
            f"- Mate attempted: {mate_attempted}",
            f"- Mate succeeded: {mate_succeeded}",
            f"- Mate count: {mate_count}",
            f"- Floating components detected: {floating_components_detected}",
            f"- Repair attempted: {repair_attempted}",
            f"- Repair succeeded: {repair_succeeded}",
            (
                f"- Mate plan: {mate_plan_summary.get('plan_name', 'unknown')} "
                f"(planned={mate_plan_summary.get('planned_mate_count', 0)}, "
                f"mode={mate_plan_summary.get('execution_mode', 'unknown')}, "
                f"scope={mate_plan_summary.get('kinematic_scope', 'unknown')})"
            ),
            "",
            "## Warning severity summary",
            f"- info={warning_severity_summary.get('info_count', 0)}, warning={warning_severity_summary.get('warning_count', 0)}, blocking_warning={warning_severity_summary.get('blocking_warning_count', 0)}",
            f"- Has blocking warning: {warning_severity_summary.get('has_blocking_warning', False)}",
            f"- Warning severity summary: info={warning_severity_summary.get('info_count', 0)}, warning={warning_severity_summary.get('warning_count', 0)}, blocking_warning={warning_severity_summary.get('blocking_warning_count', 0)}",
            f"- Co blocking warning: {warning_severity_summary.get('has_blocking_warning', False)}",
            "",
            "## Release blockers",
            f"- Danh gia package: {release_readiness}.",
            (
                f"- Release blockers: {'; '.join(str(item) for item in release_blockers)}"
                if release_blockers
                else "- Release blockers: none."
            ),
            "",
            "## Approval packet / Release packet refs",
        ]
        if packet_files:
            summary_lines.append(
                f"- Packet files: {', '.join(f'{key}={value}' for key, value in packet_files.items() if value)}"
            )
        if diagnostics_refs:
            summary_lines.append(
                f"- Diagnostics refs: {', '.join(f'{key}={value}' for key, value in diagnostics_refs.items())}"
            )
        if mate_plan_summary:
            summary_lines.append(
                "- Mate plan refs: "
                + ", ".join(
                    [
                        f"critical={', '.join(str(item) for item in mate_plan_summary.get('critical_mate_ids', [])) or 'none'}",
                        f"optional={', '.join(str(item) for item in mate_plan_summary.get('optional_mate_ids', [])) or 'none'}",
                    ]
                )
            )
        if failed_mate_details:
            summary_lines.append(
                f"- Failed mate details: {failed_mate_details_text}"
            )
        if floating_component_hints:
            summary_lines.append(
                f"- Floating component hints: {'; '.join(str(item) for item in floating_component_hints)}"
            )
        if floating_component_details:
            summary_lines.append(
                "- Floating component details: "
                + "; ".join(
                    f"{item.get('component_name', 'unknown')}: {item.get('reason', '')}"
                    for item in floating_component_details
                    if isinstance(item, dict)
                )
            )
        if underconstrained_component_hints:
            summary_lines.append(
                f"- Underconstrained hints: {'; '.join(str(item) for item in underconstrained_component_hints)}"
            )
        if mate_attempt_summary:
            summary_lines.append(
                f"- Mate attempt summary: attempted={mate_attempt_summary.get('attempted', 0)}, succeeded={mate_attempt_summary.get('succeeded', 0)}, failed={mate_attempt_summary.get('failed', 0)}"
            )
        if mate_failure_summary:
            summary_lines.append(
                "- Mate failure summary: "
                + "; ".join(
                    f"{item.get('mate_type', 'unknown')} retry={item.get('retry_result', 'n/a')} strategy={item.get('repair_strategy_used', 'n/a')}"
                    for item in mate_failure_summary
                    if isinstance(item, dict)
                )
            )
        if warnings:
            summary_lines.append(
                f"- CAD warnings: {'; '.join(str(item.get('severity', 'warning')) + ':' + str(item.get('code', 'CAD_RUNTIME_WARNING')) + ':' + str(item.get('message', '')) for item in warnings if isinstance(item, dict))}"
            )
        if pdf_export_warnings:
            summary_lines.append(
                f"- PDF export warnings: {'; '.join(str(item.get('message', '')) for item in pdf_export_warnings if isinstance(item, dict))}"
            )
        summary_lines.extend(
            [
                "",
                "## Known limitations",
            ]
        )
        if known_limitations:
            summary_lines.extend(f"- {str(item)}" for item in known_limitations)
        else:
            summary_lines.append("- none")
        if release_readiness != "release_ready":
            reason_text = (
                "; ".join(str(item) for item in release_blockers)
                if release_blockers
                else "release governance did not mark the package release_ready"
            )
            summary_lines.append(
                f"- Ly do khong sinh release packet: {reason_text}"
            )
        summary_lines.extend(
            [
                "",
                "## Recommended next action",
                f"- {recommended_next_action}",
            ]
        )

        summary_content = "\n".join(summary_lines).strip()

        if not summary_content:
            return QaDocsResult(
                success=False,
                summary_path=None,
                approval_packet_path=None,
                release_packet_path=None,
                next_step="failed",
                release_readiness="not_release_ready",
                error="qa_docs generated an empty summary.",
            )

        summary_path = artifact_dir / "summary.md"
        self._write_text(summary_path, summary_content + "\n")
        return QaDocsResult(
            success=True,
            summary_path=summary_path,
            approval_packet_path=approval_packet_path,
            release_packet_path=release_packet_path
            if release_readiness == "release_ready"
            else None,
            next_step=next_step,
            release_readiness=str(release_readiness),
        )

    def _write_text(self, path: Path, content: str) -> None:
        temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(temp_path, path)

    def _build_recommended_next_action(
        self,
        next_step: str,
        release_readiness: str,
        release_blockers: list[str],
        missing_bom_metadata: list[object],
        pdf_export_status: str,
        pdf_limitations: list[str],
    ) -> str:
        recommendations = [next_step]
        if missing_bom_metadata:
            recommendations.append(
                "Enrich BOM metadata for material/revision before downstream release consumers rely on it."
            )
        if release_readiness != "release_ready" and release_blockers:
            recommendations.append(
                "Address release blockers: " + "; ".join(str(item) for item in release_blockers) + "."
            )
        if pdf_export_status != "full_pdf_package":
            if pdf_limitations:
                recommendations.append(
                    "PDF review artifacts remain optional right now: "
                    + "; ".join(str(item) for item in pdf_limitations)
                    + "."
                )
            else:
                recommendations.append(
                    "PDF review artifacts remain optional right now; continue with native CAD and STEP for review."
                )
        return " ".join(recommendations)

    def validate_output_contracts(
        self,
        task: Task,
        artifact_dir: Path,
        release_readiness: str,
    ) -> bool:
        required_paths = [
            artifact_dir / "spec.json",
            artifact_dir / "check_report.json",
            artifact_dir / "cad_manifest.json",
            artifact_dir / "package_summary.json",
            artifact_dir / "approval_packet.json",
            artifact_dir / "summary.md",
            artifact_dir / "bom.csv",
        ]
        if not all(path.exists() for path in required_paths):
            return False
        release_packet_path = artifact_dir / "release_packet.json"
        if release_readiness == "release_ready" and not release_packet_path.exists():
            return False
        if release_readiness != "release_ready" and release_packet_path.exists():
            return False
        try:
            spec = json.loads((artifact_dir / "spec.json").read_text(encoding="utf-8"))
            report = json.loads(
                (artifact_dir / "check_report.json").read_text(encoding="utf-8")
            )
            manifest = json.loads(
                (artifact_dir / "cad_manifest.json").read_text(encoding="utf-8")
            )
            package_summary = json.loads(
                (artifact_dir / "package_summary.json").read_text(encoding="utf-8")
            )
            approval_packet = json.loads(
                (artifact_dir / "approval_packet.json").read_text(encoding="utf-8")
            )
        except (json.JSONDecodeError, OSError):
            return False

        generated_files = manifest.get("generated_files", [])
        neutral_files = package_summary.get("exported_neutral_files", [])
        warnings = package_summary.get("warnings", [])
        if not isinstance(generated_files, list) or not isinstance(neutral_files, list):
            return False
        if not isinstance(warnings, list):
            return False
        if not self._validate_loaded_contracts(
            manifest=manifest,
            package_summary=package_summary,
        ):
            return False
        if not self._validate_approval_packet(
            approval_packet=approval_packet,
            generated_files=generated_files,
            neutral_files=neutral_files,
            warnings=warnings,
            release_readiness=release_readiness,
            report=report,
            manifest=manifest,
            package_summary=package_summary,
        ):
            return False
        if release_readiness != "release_ready":
            return True
        try:
            release_packet = json.loads(release_packet_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return False
        return self._validate_release_packet(
            release_packet=release_packet,
            approval_packet=approval_packet,
            artifact_dir=artifact_dir,
            bom_path=artifact_dir / "bom.csv",
        )

    def _write_json(self, path: Path, payload: dict[str, object]) -> None:
        temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=True)
        os.replace(temp_path, path)

    def _build_approval_packet(
        self,
        task: Task,
        spec: dict[str, object],
        report: dict[str, object],
        manifest: dict[str, object],
        package_summary: dict[str, object],
        generated_files: list[object],
        neutral_files: list[object],
        warnings: list[object],
    ) -> dict[str, object]:
        return {
            "packet_type": "approval_packet_v1.0",
            "package_identity": {
                "task_id": task.task_id,
                "title": str(spec.get("title", task.title)),
                "artifact_root": task.task_id,
            },
            "design_family": package_summary.get(
                "design_family",
                spec.get("design_family", ""),
            ),
            "mechanism_type": package_summary.get(
                "mechanism_type",
                spec.get("mechanism_type", ""),
            ),
            "generation_strategy": package_summary.get(
                "generation_strategy",
                spec.get("generation_strategy", ""),
            ),
            "runner_input_schema_version": package_summary.get(
                "runner_input_schema_version",
                "",
            ),
            "runner_input_file": package_summary.get("runner_input_file", ""),
            "checker_status": report.get("status", "UNKNOWN"),
            "native_cad_files": [str(item) for item in generated_files],
            "review_files": [str(item) for item in neutral_files],
            "pdf_review_files": [str(item) for item in package_summary.get("pdf_files", [])],
            "pdf_export_status": package_summary.get(
                "pdf_export_status",
                manifest.get("pdf_export_status", "pdf_export_not_available"),
            ),
            "pdf_limitations": package_summary.get("pdf_limitations", []),
            "pdf_quality_notes": package_summary.get("pdf_quality_notes", []),
            "bom_path": "bom.csv",
            "bom_summary": package_summary.get("bom_summary", {}),
            "bom_quality_notes": package_summary.get("bom_quality_notes", []),
            "missing_bom_metadata": package_summary.get("missing_bom_metadata", []),
            "review_bundle_files": {
                "summary": "summary.md",
                "package_summary": "package_summary.json",
                "approval_packet": "approval_packet.json",
                "bom": "bom.csv",
                "release_packet": "release_packet.json"
                if str(
                    package_summary.get(
                        "release_readiness",
                        manifest.get("release_readiness", "not_release_ready"),
                    )
                )
                == "release_ready"
                else "",
            },
            "assembly_status": manifest.get("assembly_status", "unknown"),
            "floating_components_detected": package_summary.get(
                "floating_components_detected",
                manifest.get("floating_components_detected", 0),
            ),
            "floating_component_details": package_summary.get(
                "floating_component_details",
                [],
            ),
            "mate_diagnostics": {
                "mate_attempted": bool(manifest.get("mate_attempted", False)),
                "mate_succeeded": bool(manifest.get("mate_succeeded", False)),
                "mate_count": int(manifest.get("mate_count", 0)),
                "floating_components_detected": int(
                    package_summary.get(
                        "floating_components_detected",
                        manifest.get("floating_components_detected", 0),
                    )
                ),
                "post_mate_validation_status": str(
                    package_summary.get(
                        "post_mate_validation_status",
                        manifest.get("post_mate_validation_status", "failed"),
                    )
                ),
                "failed_mate_details": package_summary.get("failed_mate_details", []),
                "mate_attempt_summary": package_summary.get("mate_attempt_summary", {}),
                "mate_failure_summary": package_summary.get("mate_failure_summary", []),
                "floating_component_hints": package_summary.get(
                    "floating_component_hints",
                    [],
                ),
                "floating_component_details": package_summary.get(
                    "floating_component_details",
                    [],
                ),
                "underconstrained_component_hints": package_summary.get(
                    "underconstrained_component_hints",
                    [],
                ),
                "repair_attempted": bool(
                    package_summary.get(
                        "repair_attempted",
                        manifest.get("repair_attempted", False),
                    )
                ),
                "repair_succeeded": bool(
                    package_summary.get(
                        "repair_succeeded",
                        manifest.get("repair_succeeded", False),
                    )
                ),
            },
            "warnings": list(warnings),
            "warning_severity_summary": package_summary.get(
                "warning_severity_summary",
                {},
            ),
            "release_blockers": package_summary.get("release_blockers", []),
            "mate_plan": package_summary.get("mate_plan", {}),
            "mate_plan_summary": package_summary.get("mate_plan_summary", {}),
            "diagnostics_refs": package_summary.get("diagnostics_refs", {}),
            "assembly_quality_summary": package_summary.get(
                "assembly_quality_summary",
                {},
            ),
            "post_mate_validation_status": package_summary.get(
                "post_mate_validation_status",
                manifest.get("post_mate_validation_status", "failed"),
            ),
            "mate_attempt_summary": package_summary.get("mate_attempt_summary", {}),
            "mate_failure_summary": package_summary.get("mate_failure_summary", []),
            "repair_attempted": package_summary.get(
                "repair_attempted",
                manifest.get("repair_attempted", False),
            ),
            "repair_succeeded": package_summary.get(
                "repair_succeeded",
                manifest.get("repair_succeeded", False),
            ),
            "release_readiness": str(
                package_summary.get(
                    "release_readiness",
                    manifest.get("release_readiness", "not_release_ready"),
                )
            ),
        }

    def _validate_approval_packet(
        self,
        approval_packet: dict[str, object],
        generated_files: list[object],
        neutral_files: list[object],
        warnings: list[object],
        release_readiness: str,
        report: dict[str, object],
        manifest: dict[str, object],
        package_summary: dict[str, object],
    ) -> bool:
        required_keys = {
            "packet_type",
            "package_identity",
            "design_family",
            "mechanism_type",
            "generation_strategy",
            "runner_input_schema_version",
            "runner_input_file",
            "checker_status",
            "native_cad_files",
            "review_files",
            "pdf_review_files",
            "pdf_export_status",
            "pdf_limitations",
            "pdf_quality_notes",
            "bom_path",
            "bom_summary",
            "bom_quality_notes",
            "missing_bom_metadata",
            "review_bundle_files",
            "assembly_status",
            "floating_components_detected",
            "floating_component_details",
            "mate_diagnostics",
            "warnings",
            "warning_severity_summary",
            "release_blockers",
            "mate_plan",
            "mate_plan_summary",
            "diagnostics_refs",
            "assembly_quality_summary",
            "post_mate_validation_status",
            "mate_attempt_summary",
            "mate_failure_summary",
            "repair_attempted",
            "repair_succeeded",
            "release_readiness",
        }
        if not required_keys.issubset(approval_packet):
            return False
        if approval_packet["packet_type"] != "approval_packet_v1.0":
            return False
        package_identity = approval_packet.get("package_identity")
        if not isinstance(package_identity, dict):
            return False
        if not str(package_identity.get("task_id", "")).strip():
            return False
        if not str(package_identity.get("title", "")).strip():
            return False
        if not str(package_identity.get("artifact_root", "")).strip():
            return False
        if approval_packet["design_family"] != package_summary.get("design_family"):
            return False
        if approval_packet["mechanism_type"] != package_summary.get("mechanism_type"):
            return False
        if approval_packet["generation_strategy"] != package_summary.get("generation_strategy"):
            return False
        if approval_packet["runner_input_schema_version"] != package_summary.get(
            "runner_input_schema_version"
        ):
            return False
        if approval_packet["runner_input_file"] != package_summary.get(
            "runner_input_file"
        ):
            return False
        if approval_packet["checker_status"] != report.get("status"):
            return False
        if approval_packet["assembly_status"] != manifest.get("assembly_status"):
            return False
        if approval_packet["floating_components_detected"] != package_summary.get(
            "floating_components_detected"
        ):
            return False
        if approval_packet["floating_component_details"] != package_summary.get(
            "floating_component_details"
        ):
            return False
        if approval_packet["post_mate_validation_status"] != package_summary.get(
            "post_mate_validation_status"
        ):
            return False
        if approval_packet["mate_attempt_summary"] != package_summary.get(
            "mate_attempt_summary"
        ):
            return False
        if approval_packet["mate_failure_summary"] != package_summary.get(
            "mate_failure_summary"
        ):
            return False
        if approval_packet["repair_attempted"] != package_summary.get(
            "repair_attempted"
        ):
            return False
        if approval_packet["repair_succeeded"] != package_summary.get(
            "repair_succeeded"
        ):
            return False
        if approval_packet["release_readiness"] != release_readiness:
            return False
        if [str(item) for item in approval_packet["native_cad_files"]] != [
            str(item) for item in generated_files
        ]:
            return False
        if [str(item) for item in approval_packet["review_files"]] != [
            str(item) for item in neutral_files
        ]:
            return False
        if [str(item) for item in approval_packet["pdf_review_files"]] != [
            str(item) for item in package_summary.get("pdf_files", [])
        ]:
            return False
        if approval_packet["pdf_export_status"] != package_summary.get("pdf_export_status"):
            return False
        if approval_packet["pdf_limitations"] != package_summary.get("pdf_limitations"):
            return False
        if approval_packet["pdf_quality_notes"] != package_summary.get("pdf_quality_notes"):
            return False
        if approval_packet["bom_path"] != "bom.csv":
            return False
        if approval_packet["bom_summary"] != package_summary.get("bom_summary"):
            return False
        if approval_packet["bom_quality_notes"] != package_summary.get("bom_quality_notes"):
            return False
        if approval_packet["missing_bom_metadata"] != package_summary.get("missing_bom_metadata"):
            return False
        review_bundle_files = approval_packet.get("review_bundle_files")
        if not isinstance(review_bundle_files, dict):
            return False
        if review_bundle_files.get("summary") != "summary.md":
            return False
        if review_bundle_files.get("package_summary") != "package_summary.json":
            return False
        if review_bundle_files.get("approval_packet") != "approval_packet.json":
            return False
        if review_bundle_files.get("bom") != "bom.csv":
            return False
        if approval_packet["warnings"] != warnings:
            return False
        if approval_packet["warning_severity_summary"] != package_summary.get(
            "warning_severity_summary"
        ):
            return False
        if approval_packet["release_blockers"] != package_summary.get(
            "release_blockers"
        ):
            return False
        if approval_packet["mate_plan"] != package_summary.get("mate_plan"):
            return False
        if approval_packet["mate_plan_summary"] != package_summary.get(
            "mate_plan_summary"
        ):
            return False
        if approval_packet["diagnostics_refs"] != package_summary.get(
            "diagnostics_refs"
        ):
            return False
        if approval_packet["assembly_quality_summary"] != package_summary.get(
            "assembly_quality_summary"
        ):
            return False
        mate_diagnostics = approval_packet.get("mate_diagnostics")
        if not isinstance(mate_diagnostics, dict):
            return False
        expected_diagnostics = {
            "mate_attempted": bool(manifest.get("mate_attempted", False)),
            "mate_succeeded": bool(manifest.get("mate_succeeded", False)),
            "mate_count": int(manifest.get("mate_count", 0)),
            "floating_components_detected": int(
                package_summary.get(
                    "floating_components_detected",
                    manifest.get("floating_components_detected", 0),
                )
            ),
            "post_mate_validation_status": str(
                package_summary.get(
                    "post_mate_validation_status",
                    manifest.get("post_mate_validation_status", "failed"),
                )
            ),
            "failed_mate_details": package_summary.get("failed_mate_details", []),
            "mate_attempt_summary": package_summary.get("mate_attempt_summary", {}),
            "mate_failure_summary": package_summary.get("mate_failure_summary", []),
            "floating_component_hints": package_summary.get(
                "floating_component_hints",
                [],
            ),
            "floating_component_details": package_summary.get(
                "floating_component_details",
                [],
            ),
            "underconstrained_component_hints": package_summary.get(
                "underconstrained_component_hints",
                [],
            ),
            "repair_attempted": package_summary.get(
                "repair_attempted",
                manifest.get("repair_attempted", False),
            ),
            "repair_succeeded": package_summary.get(
                "repair_succeeded",
                manifest.get("repair_succeeded", False),
            ),
        }
        return mate_diagnostics == expected_diagnostics

    def _build_release_packet(
        self,
        approval_packet: dict[str, object],
        package_summary: dict[str, object],
        manifest: dict[str, object],
        artifact_dir: Path,
        bom_path: Path,
    ) -> dict[str, object]:
        return {
            **approval_packet,
            "packet_type": "release_packet_v1.0",
            "release_classification": "release_ready",
            "timestamps": {
                "checked_at": str(
                    package_summary.get("timestamps", {}).get("checked_at", "")
                ),
                "cad_generated_at": str(
                    package_summary.get("timestamps", {}).get("cad_generated_at", "")
                ),
                "packaged_at": str(
                    package_summary.get("timestamps", {}).get("packaged_at", "")
                ),
                "release_packet_created_at": str(manifest.get("created_at", "")),
            },
            "artifact_paths": {
                "shaft_path": str(artifact_dir / str(manifest.get("shaft_file", ""))),
                "clamp_path": str(artifact_dir / str(manifest.get("clamp_file", ""))),
                "assembly_path": str(
                    artifact_dir / str(manifest.get("assembly_file", ""))
                ),
                "native_artifact_paths": [
                    str(artifact_dir / str(name))
                    for name in approval_packet.get("native_cad_files", [])
                ],
                "approval_packet_path": str(artifact_dir / "approval_packet.json"),
                "release_packet_path": str(artifact_dir / "release_packet.json"),
                "package_summary_path": str(artifact_dir / "package_summary.json"),
                "cad_manifest_path": str(artifact_dir / "cad_manifest.json"),
                "runner_input_path": str(
                    artifact_dir / str(approval_packet.get("runner_input_file", ""))
                ),
                "summary_path": str(artifact_dir / "summary.md"),
            },
            "bom_path": str(bom_path),
            "step_path": str(artifact_dir / "assembly.step"),
            "pdf_review_files": approval_packet.get("pdf_review_files", []),
            "review_bundle_files": approval_packet.get("review_bundle_files", {}),
            "release_decision_basis": {
                "assembly_status": package_summary.get("assembly_status", "unknown"),
                "post_mate_validation_status": package_summary.get(
                    "post_mate_validation_status",
                    manifest.get("post_mate_validation_status", "failed"),
                ),
                "warning_severity_summary": package_summary.get(
                    "warning_severity_summary",
                    {},
                ),
                "release_blockers": package_summary.get("release_blockers", []),
                "release_readiness": package_summary.get(
                    "release_readiness",
                    manifest.get("release_readiness", "not_release_ready"),
                ),
                "floating_components_detected": package_summary.get(
                    "floating_components_detected",
                    manifest.get("floating_components_detected", 0),
                ),
                "post_mate_verification_run": package_summary.get(
                    "post_mate_verification_run",
                    manifest.get("post_mate_verification_run", False),
                ),
                "repair_attempted": package_summary.get(
                    "repair_attempted",
                    manifest.get("repair_attempted", False),
                ),
                "repair_succeeded": package_summary.get(
                    "repair_succeeded",
                    manifest.get("repair_succeeded", False),
                ),
                "mate_plan_summary": approval_packet.get("mate_plan_summary", {}),
            },
        }

    def _validate_release_packet(
        self,
        release_packet: dict[str, object],
        approval_packet: dict[str, object],
        artifact_dir: Path,
        bom_path: Path,
    ) -> bool:
        required_keys = {
            "packet_type",
            "package_identity",
            "design_family",
            "mechanism_type",
            "generation_strategy",
            "runner_input_schema_version",
            "runner_input_file",
            "checker_status",
            "native_cad_files",
            "review_files",
            "pdf_review_files",
            "pdf_export_status",
            "pdf_limitations",
            "pdf_quality_notes",
            "bom_path",
            "bom_summary",
            "bom_quality_notes",
            "missing_bom_metadata",
            "assembly_status",
            "floating_components_detected",
            "floating_component_details",
            "mate_diagnostics",
            "warnings",
            "warning_severity_summary",
            "release_blockers",
            "mate_plan",
            "mate_plan_summary",
            "diagnostics_refs",
            "assembly_quality_summary",
            "post_mate_validation_status",
            "mate_attempt_summary",
            "mate_failure_summary",
            "repair_attempted",
            "repair_succeeded",
            "release_readiness",
            "release_classification",
            "timestamps",
            "artifact_paths",
            "step_path",
            "review_bundle_files",
            "release_decision_basis",
        }
        if not required_keys.issubset(release_packet):
            return False
        if release_packet["packet_type"] != "release_packet_v1.0":
            return False
        if release_packet["release_classification"] != "release_ready":
            return False
        if release_packet["release_readiness"] != "release_ready":
            return False
        for key in (
            "design_family",
            "mechanism_type",
            "generation_strategy",
            "runner_input_schema_version",
            "runner_input_file",
            "checker_status",
            "native_cad_files",
            "review_files",
            "pdf_review_files",
            "pdf_export_status",
            "pdf_limitations",
            "pdf_quality_notes",
            "bom_summary",
            "bom_quality_notes",
            "missing_bom_metadata",
            "assembly_status",
            "mate_diagnostics",
            "warnings",
            "warning_severity_summary",
            "release_blockers",
            "mate_plan",
            "mate_plan_summary",
            "diagnostics_refs",
            "assembly_quality_summary",
            "post_mate_validation_status",
        ):
            if release_packet.get(key) != approval_packet.get(key):
                return False
        timestamps = release_packet.get("timestamps")
        artifact_paths = release_packet.get("artifact_paths")
        if not isinstance(timestamps, dict) or not isinstance(artifact_paths, dict):
            return False
        for key in (
            "checked_at",
            "cad_generated_at",
            "packaged_at",
            "release_packet_created_at",
        ):
            if not str(timestamps.get(key, "")).strip():
                return False
        expected_paths = {
            "approval_packet_path": artifact_dir / "approval_packet.json",
            "release_packet_path": artifact_dir / "release_packet.json",
            "package_summary_path": artifact_dir / "package_summary.json",
            "cad_manifest_path": artifact_dir / "cad_manifest.json",
            "runner_input_path": artifact_dir
            / str(approval_packet.get("runner_input_file", "")),
            "summary_path": artifact_dir / "summary.md",
        }
        for key, expected_path in expected_paths.items():
            if str(artifact_paths.get(key, "")) != str(expected_path):
                return False
        if str(release_packet["bom_path"]) != str(bom_path):
            return False
        if str(release_packet["step_path"]) != str(artifact_dir / "assembly.step"):
            return False
        if release_packet.get("pdf_review_files") != approval_packet.get("pdf_review_files"):
            return False
        if release_packet.get("review_bundle_files") != approval_packet.get("review_bundle_files"):
            return False
        if release_packet["release_blockers"] != []:
            return False
        warning_severity_summary = release_packet["warning_severity_summary"]
        if not isinstance(warning_severity_summary, dict):
            return False
        if warning_severity_summary.get("has_blocking_warning"):
            return False
        release_decision_basis = release_packet.get("release_decision_basis")
        if not isinstance(release_decision_basis, dict):
            return False
        if release_decision_basis.get("release_blockers") != []:
            return False
        if release_decision_basis.get("release_readiness") != "release_ready":
            return False
        if release_decision_basis.get("mate_plan_summary") != approval_packet.get(
            "mate_plan_summary"
        ):
            return False
        return True

    def _validate_loaded_contracts(
        self,
        manifest: dict[str, object],
        package_summary: dict[str, object],
    ) -> bool:
        required_manifest_keys = {
            "warnings",
            "warning_severity_summary",
            "failed_mate_details",
            "floating_component_hints",
            "post_mate_verification_run",
            "floating_component_details",
            "underconstrained_component_hints",
            "mate_attempt_summary",
            "mate_failure_summary",
            "repair_attempted",
            "repair_succeeded",
            "release_blockers",
            "post_mate_validation_status",
            "release_readiness",
            "assembly_status",
            "mate_attempted",
            "mate_succeeded",
            "mate_count",
            "floating_components_detected",
            "stdout_log",
            "stderr_log",
        }
        required_package_summary_keys = {
            "review_bundle_version",
            "runner_input_schema_version",
            "runner_input_file",
            "warnings",
            "warning_severity_summary",
            "release_blockers",
            "failed_mate_details",
            "floating_component_hints",
            "mate_plan",
            "mate_plan_summary",
            "post_mate_verification_run",
            "floating_component_details",
            "underconstrained_component_hints",
            "mate_attempt_summary",
            "mate_failure_summary",
            "repair_attempted",
            "repair_succeeded",
            "native_cad_files",
            "neutral_review_files",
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
            "diagnostics_refs",
            "assembly_quality_summary",
            "engineering_summary",
            "release_governance_summary",
            "packet_files",
            "known_limitations",
            "bom_summary",
            "bom_row_count",
            "bom_fields_present",
            "bom_quality_notes",
            "missing_bom_metadata",
            "post_mate_validation_status",
            "release_readiness",
            "assembly_status",
            "checker_status",
            "generated_native_files",
            "exported_neutral_files",
        }
        return required_manifest_keys.issubset(manifest) and required_package_summary_keys.issubset(
            package_summary
        )
