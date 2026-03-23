from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


@dataclass
class CheckerResult:
    status: str
    reasons: list[str]
    checked_at: str
    report_path: Path | None
    numeric_results: dict[str, float]
    error: str = ""
    requires_clarification: bool = False


class CheckerWorker:
    def run(self, artifact_dir: Path) -> CheckerResult:
        spec_path = artifact_dir / "spec.json"
        checked_at = datetime.now(timezone.utc).isoformat()

        if not spec_path.exists():
            return CheckerResult(
                status="FAILED",
                reasons=["spec.json is missing."],
                checked_at=checked_at,
                report_path=None,
                numeric_results={},
                error="Checker could not find spec.json.",
            )

        try:
            with spec_path.open("r", encoding="utf-8") as handle:
                spec = json.load(handle)
        except json.JSONDecodeError:
            return CheckerResult(
                status="FAILED",
                reasons=["spec.json is not valid JSON."],
                checked_at=checked_at,
                report_path=None,
                numeric_results={},
                error="Checker could not parse spec.json.",
            )

        required_inputs = self._normalize_inputs(spec.get("required_inputs", []))
        missing_inputs = self._normalize_inputs(spec.get("missing_inputs", []))
        mechanism_type = str(spec.get("mechanism_type", "")).strip() or "torsion_rig"
        engineering_inputs_payload = spec.get("engineering_inputs", {})
        reasons: list[str] = []
        requires_clarification = False
        numeric_results: dict[str, float] = {}

        if missing_inputs:
            reasons.append(f"Missing required inputs: {', '.join(missing_inputs)}.")
            status = "FAILED"
            requires_clarification = True
        elif not required_inputs:
            reasons.append("No required_inputs were defined in spec.json.")
            status = "FAILED"
        elif mechanism_type == "slider_crank":
            engineering_inputs = self._normalize_slider_crank_inputs(
                engineering_inputs_payload
            )
            if engineering_inputs is None:
                reasons.append(
                    "slider_crank engineering_inputs are missing or invalid in spec.json."
                )
                status = "FAILED"
            else:
                numeric_results = self._compute_slider_crank_check(engineering_inputs)
                status = "SAFE" if numeric_results["sanity_ok"] >= 1.0 else "FAILED"
                reasons.append(
                    "Computed slider-crank geometry sanity checks from spec engineering inputs."
                )
                if status == "FAILED":
                    reasons.append(
                        "Slider-crank geometry assumptions are inconsistent or under-constrained for safe generation."
                    )
        elif mechanism_type == "slider_crank_with_gear_train":
            engineering_inputs = self._normalize_slider_crank_with_gear_train_inputs(
                engineering_inputs_payload
            )
            if engineering_inputs is None:
                reasons.append(
                    "slider_crank_with_gear_train engineering_inputs are missing or invalid in spec.json."
                )
                status = "FAILED"
            else:
                numeric_results = self._compute_slider_crank_with_gear_train_check(
                    engineering_inputs
                )
                status = "SAFE" if numeric_results["sanity_ok"] >= 1.0 else "FAILED"
                reasons.append(
                    "Computed combined slider-crank and gear-train sanity checks from spec engineering inputs."
                )
                if status == "FAILED":
                    reasons.append(
                        "Combined slider-crank and gear-train geometry assumptions are inconsistent or under-constrained for safe generation."
                    )
        elif mechanism_type == "gear_train":
            engineering_inputs = self._normalize_gear_train_inputs(
                engineering_inputs_payload
            )
            if engineering_inputs is None:
                reasons.append(
                    "gear_train engineering_inputs are missing or invalid in spec.json."
                )
                status = "FAILED"
            else:
                numeric_results = self._compute_gear_train_check(engineering_inputs)
                status = "SAFE" if numeric_results["sanity_ok"] >= 1.0 else "FAILED"
                reasons.append(
                    "Computed gear-train geometry sanity checks from spec engineering inputs."
                )
                if status == "FAILED":
                    reasons.append(
                        "Gear-train geometry assumptions are inconsistent or under-constrained for safe generation."
                    )
        else:
            engineering_inputs = self._normalize_engineering_inputs(
                engineering_inputs_payload
            )
            if engineering_inputs is None:
                reasons.append("engineering_inputs are missing or invalid in spec.json.")
                status = "FAILED"
            else:
                numeric_results = self._compute_torsion_check(engineering_inputs)
                safety_factor = numeric_results["safety_factor"]
                status = "SAFE" if safety_factor >= 1.5 else "FAILED"
                reasons.append(
                    "Computed torsional safety factor from spec engineering inputs."
                )
                if status == "FAILED":
                    reasons.append(
                        f"Safety factor {safety_factor:.3f} is below the minimum threshold of 1.500."
                    )

        report = {
            "status": status,
            "reasons": reasons,
            "checked_at": checked_at,
            "numeric_results": numeric_results,
        }
        report_path = artifact_dir / "check_report.json"
        self._write_json(report_path, report)
        return CheckerResult(
            status=status,
            reasons=reasons,
            checked_at=checked_at,
            report_path=report_path,
            numeric_results=numeric_results,
            requires_clarification=requires_clarification,
        )

    def _compute_torsion_check(
        self,
        engineering_inputs: dict[str, float],
    ) -> dict[str, float]:
        outer_radius_m = engineering_inputs["outer_diameter_mm"] / 2000.0
        inner_radius_m = engineering_inputs["inner_diameter_mm"] / 2000.0
        applied_torque_nm = engineering_inputs["applied_torque_nm"]
        yield_shear_pa = engineering_inputs["yield_shear_mpa"] * 1_000_000.0
        polar_moment = (3.141592653589793 / 2.0) * (
            outer_radius_m**4 - inner_radius_m**4
        )
        max_shear_pa = applied_torque_nm * outer_radius_m / polar_moment
        safety_factor = yield_shear_pa / max_shear_pa
        return {
            "outer_diameter_mm": engineering_inputs["outer_diameter_mm"],
            "inner_diameter_mm": engineering_inputs["inner_diameter_mm"],
            "applied_torque_nm": applied_torque_nm,
            "yield_shear_mpa": engineering_inputs["yield_shear_mpa"],
            "polar_moment_m4": polar_moment,
            "max_shear_mpa": max_shear_pa / 1_000_000.0,
            "safety_factor": safety_factor,
        }

    def _compute_slider_crank_check(
        self,
        engineering_inputs: dict[str, float],
    ) -> dict[str, float]:
        crank_radius_mm = engineering_inputs["crank_radius_mm"]
        connecting_rod_length_mm = engineering_inputs["connecting_rod_length_mm"]
        slider_stroke_mm = engineering_inputs["slider_stroke_mm"]
        stroke_error_mm = abs(slider_stroke_mm - (2.0 * crank_radius_mm))
        geometry_ok = (
            crank_radius_mm > 0.0
            and connecting_rod_length_mm > crank_radius_mm
            and slider_stroke_mm > 0.0
            and stroke_error_mm <= max(crank_radius_mm * 0.1, 2.0)
        )
        return {
            "crank_radius_mm": crank_radius_mm,
            "connecting_rod_length_mm": connecting_rod_length_mm,
            "slider_stroke_mm": slider_stroke_mm,
            "stroke_error_mm": stroke_error_mm,
            "rod_to_radius_ratio": connecting_rod_length_mm / crank_radius_mm
            if crank_radius_mm > 0.0
            else 0.0,
            "sanity_ok": 1.0 if geometry_ok else 0.0,
            "safety_factor": 3.0 if geometry_ok else 0.0,
        }

    def _compute_gear_train_check(
        self,
        engineering_inputs: dict[str, float],
    ) -> dict[str, float]:
        driver_pitch = engineering_inputs["driver_pitch_diameter_mm"]
        idler_pitch = engineering_inputs["idler_pitch_diameter_mm"]
        output_pitch = engineering_inputs["output_pitch_diameter_mm"]
        driver_to_idler_center_distance_mm = engineering_inputs[
            "driver_to_idler_center_distance_mm"
        ]
        idler_to_output_center_distance_mm = engineering_inputs[
            "idler_to_output_center_distance_mm"
        ]
        expected_driver_to_idler = (driver_pitch + idler_pitch) / 2.0
        expected_idler_to_output = (idler_pitch + output_pitch) / 2.0
        driver_idler_center_error_mm = abs(
            driver_to_idler_center_distance_mm - expected_driver_to_idler
        )
        idler_output_center_error_mm = abs(
            idler_to_output_center_distance_mm - expected_idler_to_output
        )
        geometry_ok = (
            engineering_inputs["gear_count"] >= 2.0
            and engineering_inputs["driver_tooth_count"] > 0.0
            and engineering_inputs["idler_tooth_count"] > 0.0
            and engineering_inputs["output_tooth_count"] > 0.0
            and driver_pitch > 0.0
            and idler_pitch > 0.0
            and output_pitch > 0.0
            and driver_idler_center_error_mm <= 1.0
            and idler_output_center_error_mm <= 1.0
        )
        overall_ratio = (
            engineering_inputs["output_tooth_count"]
            / engineering_inputs["driver_tooth_count"]
            if engineering_inputs["driver_tooth_count"] > 0.0
            else 0.0
        )
        return {
            "gear_count": engineering_inputs["gear_count"],
            "driver_tooth_count": engineering_inputs["driver_tooth_count"],
            "idler_tooth_count": engineering_inputs["idler_tooth_count"],
            "output_tooth_count": engineering_inputs["output_tooth_count"],
            "driver_pitch_diameter_mm": driver_pitch,
            "idler_pitch_diameter_mm": idler_pitch,
            "output_pitch_diameter_mm": output_pitch,
            "driver_to_idler_center_error_mm": driver_idler_center_error_mm,
            "idler_to_output_center_error_mm": idler_output_center_error_mm,
            "overall_ratio": overall_ratio,
            "sanity_ok": 1.0 if geometry_ok else 0.0,
            "safety_factor": 3.0 if geometry_ok else 0.0,
        }

    def _compute_slider_crank_with_gear_train_check(
        self,
        engineering_inputs: dict[str, float],
    ) -> dict[str, float]:
        slider_results = self._compute_slider_crank_check(engineering_inputs)
        gear_results = self._compute_gear_train_check(engineering_inputs)
        geometry_ok = (
            slider_results["sanity_ok"] >= 1.0 and gear_results["sanity_ok"] >= 1.0
        )
        return {
            "crank_radius_mm": slider_results["crank_radius_mm"],
            "connecting_rod_length_mm": slider_results["connecting_rod_length_mm"],
            "slider_stroke_mm": slider_results["slider_stroke_mm"],
            "stroke_error_mm": slider_results["stroke_error_mm"],
            "rod_to_radius_ratio": slider_results["rod_to_radius_ratio"],
            "gear_count": gear_results["gear_count"],
            "driver_tooth_count": gear_results["driver_tooth_count"],
            "idler_tooth_count": gear_results["idler_tooth_count"],
            "output_tooth_count": gear_results["output_tooth_count"],
            "driver_pitch_diameter_mm": gear_results["driver_pitch_diameter_mm"],
            "idler_pitch_diameter_mm": gear_results["idler_pitch_diameter_mm"],
            "output_pitch_diameter_mm": gear_results["output_pitch_diameter_mm"],
            "driver_to_idler_center_error_mm": gear_results["driver_to_idler_center_error_mm"],
            "idler_to_output_center_error_mm": gear_results["idler_to_output_center_error_mm"],
            "overall_ratio": gear_results["overall_ratio"],
            "slider_crank_sanity_ok": slider_results["sanity_ok"],
            "gear_train_sanity_ok": gear_results["sanity_ok"],
            "sanity_ok": 1.0 if geometry_ok else 0.0,
            "safety_factor": 3.0 if geometry_ok else 0.0,
        }

    def _normalize_inputs(self, values: object) -> list[str]:
        if not isinstance(values, list):
            return []
        normalized: list[str] = []
        for value in values:
            if isinstance(value, str):
                item = value.strip()
                if item and item not in normalized:
                    normalized.append(item)
        return normalized

    def _normalize_engineering_inputs(
        self,
        payload: object,
    ) -> dict[str, float] | None:
        if not isinstance(payload, dict):
            return None
        required_keys = (
            "outer_diameter_mm",
            "inner_diameter_mm",
            "applied_torque_nm",
            "yield_shear_mpa",
        )
        try:
            normalized = {key: float(payload[key]) for key in required_keys}
        except (KeyError, TypeError, ValueError):
            return None
        if normalized["outer_diameter_mm"] <= 0.0:
            return None
        if normalized["inner_diameter_mm"] < 0.0:
            return None
        if normalized["inner_diameter_mm"] >= normalized["outer_diameter_mm"]:
            return None
        if normalized["applied_torque_nm"] <= 0.0:
            return None
        if normalized["yield_shear_mpa"] <= 0.0:
            return None
        return normalized

    def _normalize_slider_crank_inputs(
        self,
        payload: object,
    ) -> dict[str, float] | None:
        if not isinstance(payload, dict):
            return None
        required_keys = (
            "crank_radius_mm",
            "connecting_rod_length_mm",
            "slider_stroke_mm",
        )
        try:
            normalized = {key: float(payload[key]) for key in required_keys}
        except (KeyError, TypeError, ValueError):
            return None
        if normalized["crank_radius_mm"] <= 0.0:
            return None
        if normalized["connecting_rod_length_mm"] <= 0.0:
            return None
        if normalized["slider_stroke_mm"] <= 0.0:
            return None
        return normalized

    def _normalize_slider_crank_with_gear_train_inputs(
        self,
        payload: object,
    ) -> dict[str, float] | None:
        if not isinstance(payload, dict):
            return None
        required_keys = (
            "crank_radius_mm",
            "connecting_rod_length_mm",
            "slider_stroke_mm",
            "gear_count",
            "driver_tooth_count",
            "idler_tooth_count",
            "output_tooth_count",
            "driver_pitch_diameter_mm",
            "idler_pitch_diameter_mm",
            "output_pitch_diameter_mm",
            "driver_to_idler_center_distance_mm",
            "idler_to_output_center_distance_mm",
        )
        try:
            normalized = {key: float(payload[key]) for key in required_keys}
        except (KeyError, TypeError, ValueError):
            return None
        if normalized["crank_radius_mm"] <= 0.0:
            return None
        if normalized["connecting_rod_length_mm"] <= 0.0:
            return None
        if normalized["slider_stroke_mm"] <= 0.0:
            return None
        if normalized["gear_count"] < 2.0:
            return None
        for key, value in normalized.items():
            if key == "gear_count":
                continue
            if value <= 0.0:
                return None
        return normalized

    def _normalize_gear_train_inputs(
        self,
        payload: object,
    ) -> dict[str, float] | None:
        if not isinstance(payload, dict):
            return None
        required_keys = (
            "gear_count",
            "driver_tooth_count",
            "idler_tooth_count",
            "output_tooth_count",
            "driver_pitch_diameter_mm",
            "idler_pitch_diameter_mm",
            "output_pitch_diameter_mm",
            "driver_to_idler_center_distance_mm",
            "idler_to_output_center_distance_mm",
        )
        try:
            normalized = {key: float(payload[key]) for key in required_keys}
        except (KeyError, TypeError, ValueError):
            return None
        if normalized["gear_count"] < 2.0:
            return None
        for key, value in normalized.items():
            if key == "gear_count":
                continue
            if value <= 0.0:
                return None
        return normalized

    def _write_json(self, path: Path, payload: dict[str, object]) -> None:
        temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=True)
        os.replace(temp_path, path)
