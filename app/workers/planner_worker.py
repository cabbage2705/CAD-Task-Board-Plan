from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from app.mechanism_contracts import RUNNER_INPUT_SCHEMA_VERSION, build_mate_plan
from app.models import Task


@dataclass
class PlannerResult:
    success: bool
    spec_path: Path | None
    spec: dict[str, object] | None
    error: str = ""


class PlannerWorker:
    def run(self, task: Task, artifact_dir: Path) -> PlannerResult:
        artifact_dir.mkdir(parents=True, exist_ok=True)
        cleaned_required_inputs = self._normalize_inputs(task.required_inputs)
        cleaned_missing_inputs = self._normalize_inputs(task.missing_inputs)

        assumptions = [
            "Planner generated a minimal local-first spec for milestone 0.2.",
        ]

        inferred_design_type = self._infer_design_type(task.title, task.user_goal)
        mechanism_type = self._classify_mechanism_type(
            title=task.title,
            user_goal=task.user_goal,
            inferred_design_type=inferred_design_type,
        )
        design_family = self._design_family_for_mechanism(mechanism_type)
        generation_strategy = self._generation_strategy_for_mechanism(mechanism_type)
        generator_version = self._generator_version_for_mechanism(mechanism_type)

        if task.required_inputs and not cleaned_required_inputs:
            required_inputs: list[str] = []
            assumptions.append(
                "Provided required_inputs were blank or invalid and must be corrected."
            )
        elif cleaned_required_inputs:
            required_inputs = cleaned_required_inputs
            assumptions.append("Using required_inputs supplied on the task.")
        else:
            required_inputs = self._infer_required_inputs(
                user_goal=task.user_goal,
                title=task.title,
                mechanism_type=mechanism_type,
                inferred_design_type=inferred_design_type,
            )
            assumptions.append(
                "required_inputs were inferred from the task goal because none were supplied."
            )

        required_inputs = self._merge_preserving_order(
            required_inputs,
            cleaned_missing_inputs,
        )
        assumptions.append(f"Inferred design type: {inferred_design_type}.")
        assumptions.append(f"Classified mechanism type: {mechanism_type}.")

        cad_parameters = self._build_cad_parameters(
            mechanism_type=mechanism_type,
            design_type=inferred_design_type,
        )
        parts_to_generate = self._build_parts_to_generate(
            mechanism_type=mechanism_type,
            cad_parameters=cad_parameters,
        )
        assemblies_to_generate = self._build_assemblies_to_generate(
            mechanism_type=mechanism_type,
            cad_parameters=cad_parameters,
        )
        topology = self._build_topology(
            mechanism_type=mechanism_type,
            generation_strategy=generation_strategy,
            parts_to_generate=parts_to_generate,
            assemblies_to_generate=assemblies_to_generate,
        )
        geometry_parameters = self._build_geometry_parameters(
            mechanism_type=mechanism_type,
            cad_parameters=cad_parameters,
        )
        mate_plan = build_mate_plan(
            mechanism_type=mechanism_type,
            cad_parameters=cad_parameters,
        )
        engineering_inputs = self._build_engineering_inputs(
            mechanism_type=mechanism_type,
            design_type=inferred_design_type,
            cad_parameters=cad_parameters,
            missing_inputs=cleaned_missing_inputs,
        )
        clarification_requirements = self._build_clarification_requirements(
            mechanism_type=mechanism_type,
            missing_inputs=cleaned_missing_inputs,
        )
        required_inputs_by_family = {
            mechanism_type: list(required_inputs),
        }

        if mechanism_type == "plate_bracket":
            assumptions.append(
                "Milestone 1.4 still routes plate_bracket tasks through a torsion-rig placeholder execution package for runtime compatibility."
            )
        elif mechanism_type == "slider_crank":
            assumptions.append(
                "Milestone 1.5b routes slider_crank tasks through a native slider-crank CAD generator path."
            )
        elif mechanism_type == "gear_train":
            assumptions.append(
                "Milestone 1.6 routes gear_train tasks through a native gear-train CAD generator path."
            )
        elif mechanism_type == "slider_crank_with_gear_train":
            assumptions.append(
                "Milestone 1.7 routes slider_crank_with_gear_train tasks through a native combined mechanism CAD generator path."
            )
        assumptions.append(
            "Milestone 1.8 emits a mechanism-specific mate plan and runner input schema v2 contract for native CAD execution."
        )

        spec = {
            "task_id": task.task_id,
            "title": task.title.strip(),
            "user_goal": task.user_goal.strip(),
            "inferred_design_type": inferred_design_type,
            "design_family": design_family,
            "mechanism_type": mechanism_type,
            "topology": topology,
            "parts_to_generate": parts_to_generate,
            "assemblies_to_generate": assemblies_to_generate,
            "geometry_parameters": geometry_parameters,
            "mate_plan": mate_plan,
            "generation_strategy": generation_strategy,
            "runner_input_schema_version": RUNNER_INPUT_SCHEMA_VERSION,
            "required_inputs_by_family": required_inputs_by_family,
            "clarification_requirements": clarification_requirements,
            "generator_version": generator_version,
            "required_inputs": required_inputs,
            "missing_inputs": cleaned_missing_inputs,
            "engineering_inputs": engineering_inputs,
            "cad_parameters": cad_parameters,
            "assumptions": assumptions,
        }

        if not self._is_valid_spec(spec):
            return PlannerResult(
                success=False,
                spec_path=None,
                spec=None,
                error="Planner could not generate a valid spec payload.",
            )

        spec_path = artifact_dir / "spec.json"
        self._write_json(spec_path, spec)
        return PlannerResult(success=True, spec_path=spec_path, spec=spec)

    def _infer_design_type(self, title: str, user_goal: str) -> str:
        text = f"{title} {user_goal}".lower()
        if "bracket" in text or "gá" in text:
            return "mounting_bracket"
        if "housing" in text or "vỏ" in text:
            return "housing"
        if "plate" in text or "tấm" in text:
            return "plate"
        if "gear" in text or "bánh răng" in text:
            return "gear_component"
        if "fixture" in text or "jig" in text:
            return "fixture"
        return "general_part"

    def _classify_mechanism_type(
        self,
        title: str,
        user_goal: str,
        inferred_design_type: str,
    ) -> str:
        text = f"{title} {user_goal}".lower()
        slider_crank_requested = (
            "slider crank" in text
            or "crank slider" in text
            or "crank-slider" in text
            or "slider-crank" in text
            or "tay quay" in text
            or "con trượt" in text
            or "con truot" in text
        )
        gear_train_requested = (
            "gear train" in text
            or "geartrain" in text
            or "3 gears" in text
            or "three gears" in text
            or "bánh răng" in text
            or "banh rang" in text
        )
        if slider_crank_requested and gear_train_requested:
            return "slider_crank_with_gear_train"
        if slider_crank_requested:
            return "slider_crank"
        if gear_train_requested:
            return "gear_train"
        if "torsion" in text or "xoắn" in text:
            return "torsion_rig"
        if inferred_design_type in {"mounting_bracket", "plate"}:
            return "plate_bracket"
        return "torsion_rig"

    def _design_family_for_mechanism(self, mechanism_type: str) -> str:
        if mechanism_type == "slider_crank_with_gear_train":
            return "slider_crank_with_gear_train"
        if mechanism_type == "slider_crank":
            return "slider_crank"
        if mechanism_type == "gear_train":
            return "gear_train"
        if mechanism_type == "plate_bracket":
            return "plate_bracket"
        return "torsion_rig"

    def _generation_strategy_for_mechanism(self, mechanism_type: str) -> str:
        if mechanism_type == "slider_crank_with_gear_train":
            return "slider_crank_with_gear_train_native_v1"
        if mechanism_type == "slider_crank":
            return "slider_crank_native_v1"
        if mechanism_type == "gear_train":
            return "gear_train_native_v1"
        if mechanism_type == "plate_bracket":
            return "plate_bracket_placeholder_v1"
        return "torsion_rig_native_v1"

    def _generator_version_for_mechanism(self, mechanism_type: str) -> str:
        if mechanism_type == "slider_crank_with_gear_train":
            return "1.7"
        if mechanism_type == "gear_train":
            return "1.6"
        if mechanism_type == "slider_crank":
            return "1.5b"
        return "1.5"

    def _infer_required_inputs(
        self,
        user_goal: str,
        title: str,
        mechanism_type: str,
        inferred_design_type: str,
    ) -> list[str]:
        if mechanism_type == "slider_crank_with_gear_train":
            return [
                "crank radius",
                "connecting rod length",
                "slider stroke",
                "gear tooth counts",
                "pitch diameters",
                "center distances",
                "coupling assumptions",
                "material",
            ]
        if mechanism_type == "slider_crank":
            return [
                "crank radius",
                "connecting rod length",
                "slider stroke",
                "slider block dimensions",
                "material",
            ]
        if mechanism_type == "gear_train":
            return [
                "gear tooth counts",
                "pitch diameters",
                "center distances",
                "material",
            ]
        design_type = inferred_design_type or self._infer_design_type(title, user_goal)
        if design_type == "mounting_bracket":
            return ["overall dimensions", "hole positions", "material"]
        if design_type == "housing":
            return ["overall dimensions", "wall thickness", "mounting points"]
        if design_type == "plate":
            return ["overall dimensions", "thickness", "hole pattern"]
        if design_type == "gear_component":
            return ["module or pitch", "tooth count", "thickness"]
        if design_type == "fixture":
            return ["workpiece reference", "clamping points", "overall dimensions"]
        return ["overall dimensions", "material", "key constraints"]

    def _is_valid_spec(self, spec: dict[str, object]) -> bool:
        required_fields = {
            "task_id": str,
            "title": str,
            "user_goal": str,
            "inferred_design_type": str,
            "design_family": str,
            "mechanism_type": str,
            "topology": dict,
            "parts_to_generate": list,
            "assemblies_to_generate": list,
            "geometry_parameters": dict,
            "mate_plan": dict,
            "generation_strategy": str,
            "runner_input_schema_version": str,
            "required_inputs_by_family": dict,
            "clarification_requirements": list,
            "generator_version": str,
            "required_inputs": list,
            "missing_inputs": list,
            "engineering_inputs": dict,
            "cad_parameters": dict,
            "assumptions": list,
        }
        for field_name, expected_type in required_fields.items():
            value = spec.get(field_name)
            if not isinstance(value, expected_type):
                return False

        if not str(spec["task_id"]).strip():
            return False
        if not str(spec["title"]).strip():
            return False
        if not str(spec["user_goal"]).strip():
            return False
        if not str(spec["design_family"]).strip():
            return False
        if not str(spec["mechanism_type"]).strip():
            return False
        if not str(spec["generation_strategy"]).strip():
            return False
        if not str(spec["runner_input_schema_version"]).strip():
            return False
        if not str(spec["generator_version"]).strip():
            return False
        return True

    def _build_cad_parameters(
        self,
        mechanism_type: str,
        design_type: str,
    ) -> dict[str, dict[str, float | str]]:
        shaft_length_mm = 180.0
        shaft_diameter_mm = 20.0
        if design_type == "gear_component":
            shaft_length_mm = 140.0
            shaft_diameter_mm = 24.0
        elif design_type == "fixture":
            shaft_length_mm = 200.0
            shaft_diameter_mm = 22.0
        elif design_type == "housing":
            shaft_length_mm = 160.0
            shaft_diameter_mm = 18.0

        clamp_length_mm = max(shaft_diameter_mm * 2.5, 50.0)
        clamp_width_mm = max(shaft_diameter_mm * 2.0, 40.0)
        clamp_thickness_mm = 20.0
        clamp_hole_diameter_mm = round(shaft_diameter_mm + 0.5, 2)

        if mechanism_type == "slider_crank_with_gear_train":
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
        if mechanism_type == "slider_crank":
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
        if mechanism_type == "gear_train":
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

        return {
            "shaft": {
                "part_name": "main_torsion_shaft",
                "shaft_length_mm": shaft_length_mm,
                "shaft_diameter_mm": shaft_diameter_mm,
            },
            "clamp_jaw": {
                "part_name": "clamp_jaw",
                "jaw_length_mm": clamp_length_mm,
                "jaw_width_mm": clamp_width_mm,
                "jaw_thickness_mm": clamp_thickness_mm,
                "jaw_hole_diameter_mm": clamp_hole_diameter_mm,
            },
            "assembly": {
                "assembly_name": "torsion_machine_assembly",
                "mate_strategy": "basic_alignment",
            },
        }

    def _build_engineering_inputs(
        self,
        mechanism_type: str,
        design_type: str,
        cad_parameters: dict[str, dict[str, float | str]],
        missing_inputs: list[str],
    ) -> dict[str, float | str]:
        if mechanism_type == "slider_crank_with_gear_train":
            crank_radius_mm = float(cad_parameters["crank_disk"]["crank_radius_mm"])
            connecting_rod_length_mm = float(
                cad_parameters["connecting_rod"]["rod_length_mm"]
            )
            slider_stroke_mm = crank_radius_mm * 2.0
            driver_pitch_diameter_mm = float(
                cad_parameters["driver_gear"]["pitch_diameter_mm"]
            )
            idler_pitch_diameter_mm = float(
                cad_parameters["idler_gear"]["pitch_diameter_mm"]
            )
            output_pitch_diameter_mm = float(
                cad_parameters["output_gear"]["pitch_diameter_mm"]
            )
            driver_tooth_count = float(cad_parameters["driver_gear"]["tooth_count"])
            idler_tooth_count = float(cad_parameters["idler_gear"]["tooth_count"])
            output_tooth_count = float(cad_parameters["output_gear"]["tooth_count"])
            driver_to_idler_center_distance_mm = float(
                cad_parameters["assembly"]["driver_to_idler_center_distance_mm"]
            )
            idler_to_output_center_distance_mm = float(
                cad_parameters["assembly"]["idler_to_output_center_distance_mm"]
            )
            if "crank radius" in missing_inputs:
                crank_radius_mm = 0.0
            if "connecting rod length" in missing_inputs:
                connecting_rod_length_mm = 0.0
            if "slider stroke" in missing_inputs:
                slider_stroke_mm = 0.0
            if "gear tooth counts" in missing_inputs:
                driver_tooth_count = 0.0
                idler_tooth_count = 0.0
                output_tooth_count = 0.0
            if "pitch diameters" in missing_inputs:
                driver_pitch_diameter_mm = 0.0
                idler_pitch_diameter_mm = 0.0
                output_pitch_diameter_mm = 0.0
            if "center distances" in missing_inputs:
                driver_to_idler_center_distance_mm = 0.0
                idler_to_output_center_distance_mm = 0.0
            return {
                "mechanism_type": "slider_crank_with_gear_train",
                "material": "steel_4140",
                "coupling_mode": "review_layout_only",
                "crank_radius_mm": crank_radius_mm,
                "connecting_rod_length_mm": connecting_rod_length_mm,
                "slider_stroke_mm": slider_stroke_mm,
                "gear_count": 3.0,
                "driver_tooth_count": driver_tooth_count,
                "idler_tooth_count": idler_tooth_count,
                "output_tooth_count": output_tooth_count,
                "driver_pitch_diameter_mm": driver_pitch_diameter_mm,
                "idler_pitch_diameter_mm": idler_pitch_diameter_mm,
                "output_pitch_diameter_mm": output_pitch_diameter_mm,
                "driver_to_idler_center_distance_mm": driver_to_idler_center_distance_mm,
                "idler_to_output_center_distance_mm": idler_to_output_center_distance_mm,
            }
        if mechanism_type == "slider_crank":
            crank_radius_mm = float(cad_parameters["crank_disk"]["crank_radius_mm"])
            connecting_rod_length_mm = float(
                cad_parameters["connecting_rod"]["rod_length_mm"]
            )
            slider_stroke_mm = crank_radius_mm * 2.0
            if "crank radius" in missing_inputs:
                crank_radius_mm = 0.0
            if "connecting rod length" in missing_inputs:
                connecting_rod_length_mm = 0.0
            if "slider stroke" in missing_inputs:
                slider_stroke_mm = 0.0
            return {
                "mechanism_type": "slider_crank",
                "material": "steel_1045",
                "crank_radius_mm": crank_radius_mm,
                "connecting_rod_length_mm": connecting_rod_length_mm,
                "slider_stroke_mm": slider_stroke_mm,
                "slider_block_length_mm": float(
                    cad_parameters["slider_block"]["slider_length_mm"]
                ),
                "slider_block_width_mm": float(
                    cad_parameters["slider_block"]["slider_width_mm"]
                ),
                "slider_block_thickness_mm": float(
                    cad_parameters["slider_block"]["slider_thickness_mm"]
                ),
            }
        if mechanism_type == "gear_train":
            driver_pitch_diameter_mm = float(
                cad_parameters["driver_gear"]["pitch_diameter_mm"]
            )
            idler_pitch_diameter_mm = float(
                cad_parameters["idler_gear"]["pitch_diameter_mm"]
            )
            output_pitch_diameter_mm = float(
                cad_parameters["output_gear"]["pitch_diameter_mm"]
            )
            driver_tooth_count = float(cad_parameters["driver_gear"]["tooth_count"])
            idler_tooth_count = float(cad_parameters["idler_gear"]["tooth_count"])
            output_tooth_count = float(cad_parameters["output_gear"]["tooth_count"])
            driver_to_idler_center_distance_mm = float(
                cad_parameters["assembly"]["driver_to_idler_center_distance_mm"]
            )
            idler_to_output_center_distance_mm = float(
                cad_parameters["assembly"]["idler_to_output_center_distance_mm"]
            )
            if "gear tooth counts" in missing_inputs:
                driver_tooth_count = 0.0
                idler_tooth_count = 0.0
                output_tooth_count = 0.0
            if "pitch diameters" in missing_inputs:
                driver_pitch_diameter_mm = 0.0
                idler_pitch_diameter_mm = 0.0
                output_pitch_diameter_mm = 0.0
            if "center distances" in missing_inputs:
                driver_to_idler_center_distance_mm = 0.0
                idler_to_output_center_distance_mm = 0.0
            return {
                "mechanism_type": "gear_train",
                "material": "steel_4140",
                "gear_count": 3.0,
                "driver_tooth_count": driver_tooth_count,
                "idler_tooth_count": idler_tooth_count,
                "output_tooth_count": output_tooth_count,
                "driver_pitch_diameter_mm": driver_pitch_diameter_mm,
                "idler_pitch_diameter_mm": idler_pitch_diameter_mm,
                "output_pitch_diameter_mm": output_pitch_diameter_mm,
                "driver_to_idler_center_distance_mm": driver_to_idler_center_distance_mm,
                "idler_to_output_center_distance_mm": idler_to_output_center_distance_mm,
            }
        # Simple default geometry/material assumptions for a torsion check.
        shaft_diameter_mm = float(
            cad_parameters["shaft"]["shaft_diameter_mm"]
        )
        profiles = {
            "mounting_bracket": {
                "material": "aluminum_6061_t6",
                "outer_diameter_mm": shaft_diameter_mm,
                "inner_diameter_mm": 0.0,
                "applied_torque_nm": 12.0,
                "yield_shear_mpa": 207.0,
            },
            "housing": {
                "material": "aluminum_6061_t6",
                "outer_diameter_mm": max(shaft_diameter_mm, 18.0),
                "inner_diameter_mm": 12.0,
                "applied_torque_nm": 18.0,
                "yield_shear_mpa": 207.0,
            },
            "plate": {
                "material": "steel_a36",
                "outer_diameter_mm": shaft_diameter_mm,
                "inner_diameter_mm": 0.0,
                "applied_torque_nm": 25.0,
                "yield_shear_mpa": 145.0,
            },
            "gear_component": {
                "material": "steel_4140",
                "outer_diameter_mm": shaft_diameter_mm,
                "inner_diameter_mm": 8.0 if shaft_diameter_mm > 8.0 else 0.0,
                "applied_torque_nm": 35.0,
                "yield_shear_mpa": 415.0,
            },
            "fixture": {
                "material": "steel_a36",
                "outer_diameter_mm": shaft_diameter_mm,
                "inner_diameter_mm": 0.0,
                "applied_torque_nm": 20.0,
                "yield_shear_mpa": 145.0,
            },
            "general_part": {
                "material": "aluminum_6061_t6",
                "outer_diameter_mm": shaft_diameter_mm,
                "inner_diameter_mm": 0.0,
                "applied_torque_nm": 10.0,
                "yield_shear_mpa": 207.0,
            },
        }
        return profiles.get(design_type, profiles["general_part"]).copy()

    def _build_parts_to_generate(
        self,
        mechanism_type: str,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> list[str]:
        if mechanism_type == "slider_crank_with_gear_train":
            return [
                "crank_disk",
                "connecting_rod",
                "slider_block",
                "driver_gear",
                "idler_gear",
                "output_gear",
            ]
        if mechanism_type == "slider_crank":
            return [
                "crank_disk",
                "connecting_rod",
                "slider_block",
            ]
        if mechanism_type == "gear_train":
            return [
                "driver_gear",
                "idler_gear",
                "output_gear",
            ]
        return [
            str(cad_parameters["shaft"]["part_name"]),
            str(cad_parameters["clamp_jaw"]["part_name"]),
        ]

    def _build_assemblies_to_generate(
        self,
        mechanism_type: str,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> list[str]:
        if mechanism_type == "slider_crank_with_gear_train":
            return ["slider_crank_gear_train_assembly"]
        if mechanism_type == "slider_crank":
            return ["slider_crank_assembly"]
        if mechanism_type == "gear_train":
            return ["gear_train_assembly"]
        return [str(cad_parameters["assembly"]["assembly_name"])]

    def _build_topology(
        self,
        mechanism_type: str,
        generation_strategy: str,
        parts_to_generate: list[str],
        assemblies_to_generate: list[str],
    ) -> dict[str, object]:
        topology = {
            "requested_mechanism": mechanism_type,
            "runtime_package_family": "torsion_rig",
            "execution_mode": "native_family",
            "parts": list(parts_to_generate),
            "assemblies": list(assemblies_to_generate),
        }
        if generation_strategy == "plate_bracket_placeholder_v1":
            topology["execution_mode"] = "placeholder_execution_adapter"
        if mechanism_type == "slider_crank_with_gear_train":
            topology["runtime_package_family"] = "slider_crank_with_gear_train"
        if mechanism_type == "slider_crank":
            topology["runtime_package_family"] = "slider_crank"
        if mechanism_type == "gear_train":
            topology["runtime_package_family"] = "gear_train"
        return topology

    def _build_geometry_parameters(
        self,
        mechanism_type: str,
        cad_parameters: dict[str, dict[str, float | str]],
    ) -> dict[str, object]:
        if mechanism_type == "slider_crank_with_gear_train":
            return {
                "slider_crank": {
                    "crank_radius_mm": float(cad_parameters["crank_disk"]["crank_radius_mm"]),
                    "crank_thickness_mm": float(cad_parameters["crank_disk"]["crank_thickness_mm"]),
                    "pin_diameter_mm": float(cad_parameters["crank_disk"]["pin_diameter_mm"]),
                    "connecting_rod_length_mm": float(
                        cad_parameters["connecting_rod"]["rod_length_mm"]
                    ),
                    "connecting_rod_width_mm": float(
                        cad_parameters["connecting_rod"]["rod_width_mm"]
                    ),
                    "connecting_rod_thickness_mm": float(
                        cad_parameters["connecting_rod"]["rod_thickness_mm"]
                    ),
                    "slider_block_length_mm": float(
                        cad_parameters["slider_block"]["slider_length_mm"]
                    ),
                    "slider_block_width_mm": float(
                        cad_parameters["slider_block"]["slider_width_mm"]
                    ),
                    "slider_block_thickness_mm": float(
                        cad_parameters["slider_block"]["slider_thickness_mm"]
                    ),
                    "slider_stroke_mm": float(cad_parameters["crank_disk"]["crank_radius_mm"]) * 2.0,
                },
                "gear_train": {
                    "driver_pitch_diameter_mm": float(
                        cad_parameters["driver_gear"]["pitch_diameter_mm"]
                    ),
                    "idler_pitch_diameter_mm": float(
                        cad_parameters["idler_gear"]["pitch_diameter_mm"]
                    ),
                    "output_pitch_diameter_mm": float(
                        cad_parameters["output_gear"]["pitch_diameter_mm"]
                    ),
                    "driver_tooth_count": float(
                        cad_parameters["driver_gear"]["tooth_count"]
                    ),
                    "idler_tooth_count": float(
                        cad_parameters["idler_gear"]["tooth_count"]
                    ),
                    "output_tooth_count": float(
                        cad_parameters["output_gear"]["tooth_count"]
                    ),
                    "driver_to_idler_center_distance_mm": float(
                        cad_parameters["assembly"]["driver_to_idler_center_distance_mm"]
                    ),
                    "idler_to_output_center_distance_mm": float(
                        cad_parameters["assembly"]["idler_to_output_center_distance_mm"]
                    ),
                },
                "combined_layout": {
                    "assembly_name": str(cad_parameters["assembly"]["assembly_name"]),
                    "coupling_mode": "review_layout_only",
                    "native_family": "slider_crank_with_gear_train",
                },
            }
        if mechanism_type == "slider_crank":
            return {
                "slider_crank": {
                    "crank_radius_mm": float(cad_parameters["crank_disk"]["crank_radius_mm"]),
                    "crank_thickness_mm": float(cad_parameters["crank_disk"]["crank_thickness_mm"]),
                    "pin_diameter_mm": float(cad_parameters["crank_disk"]["pin_diameter_mm"]),
                    "connecting_rod_length_mm": float(
                        cad_parameters["connecting_rod"]["rod_length_mm"]
                    ),
                    "connecting_rod_width_mm": float(
                        cad_parameters["connecting_rod"]["rod_width_mm"]
                    ),
                    "connecting_rod_thickness_mm": float(
                        cad_parameters["connecting_rod"]["rod_thickness_mm"]
                    ),
                    "slider_block_length_mm": float(
                        cad_parameters["slider_block"]["slider_length_mm"]
                    ),
                    "slider_block_width_mm": float(
                        cad_parameters["slider_block"]["slider_width_mm"]
                    ),
                    "slider_block_thickness_mm": float(
                        cad_parameters["slider_block"]["slider_thickness_mm"]
                    ),
                    "slider_stroke_mm": float(cad_parameters["crank_disk"]["crank_radius_mm"]) * 2.0,
                },
            }
        if mechanism_type == "gear_train":
            return {
                "gear_train": {
                    "driver_pitch_diameter_mm": float(
                        cad_parameters["driver_gear"]["pitch_diameter_mm"]
                    ),
                    "idler_pitch_diameter_mm": float(
                        cad_parameters["idler_gear"]["pitch_diameter_mm"]
                    ),
                    "output_pitch_diameter_mm": float(
                        cad_parameters["output_gear"]["pitch_diameter_mm"]
                    ),
                    "driver_tooth_count": float(
                        cad_parameters["driver_gear"]["tooth_count"]
                    ),
                    "idler_tooth_count": float(
                        cad_parameters["idler_gear"]["tooth_count"]
                    ),
                    "output_tooth_count": float(
                        cad_parameters["output_gear"]["tooth_count"]
                    ),
                    "driver_to_idler_center_distance_mm": float(
                        cad_parameters["assembly"]["driver_to_idler_center_distance_mm"]
                    ),
                    "idler_to_output_center_distance_mm": float(
                        cad_parameters["assembly"]["idler_to_output_center_distance_mm"]
                    ),
                },
            }
        shaft = cad_parameters["shaft"]
        clamp_jaw = cad_parameters["clamp_jaw"]
        if mechanism_type == "plate_bracket":
            return {
                "plate_bracket": {
                    "nominal_width_mm": float(clamp_jaw["jaw_length_mm"]),
                    "nominal_height_mm": float(clamp_jaw["jaw_width_mm"]),
                    "nominal_thickness_mm": float(clamp_jaw["jaw_thickness_mm"]),
                    "nominal_mount_hole_diameter_mm": float(
                        clamp_jaw["jaw_hole_diameter_mm"]
                    ),
                },
                "runtime_adapter": {
                    "family": "torsion_rig",
                    "adapter_strategy": "plate_bracket_placeholder_v1",
                },
            }
        return {
            "shaft": {
                "length_mm": float(shaft["shaft_length_mm"]),
                "diameter_mm": float(shaft["shaft_diameter_mm"]),
            },
            "clamp_jaw": {
                "length_mm": float(clamp_jaw["jaw_length_mm"]),
                "width_mm": float(clamp_jaw["jaw_width_mm"]),
                "thickness_mm": float(clamp_jaw["jaw_thickness_mm"]),
                "hole_diameter_mm": float(clamp_jaw["jaw_hole_diameter_mm"]),
            },
            "assembly": {
                "mate_strategy": str(cad_parameters["assembly"]["mate_strategy"]),
            },
        }

    def _build_clarification_requirements(
        self,
        mechanism_type: str,
        missing_inputs: list[str],
    ) -> list[dict[str, str]]:
        return [
            {
                "mechanism_type": mechanism_type,
                "input_name": item,
                "status": "missing",
                "reason": "Required input is still missing before CAD generation can proceed.",
            }
            for item in missing_inputs
        ]

    def _merge_preserving_order(
        self,
        primary: list[str],
        secondary: list[str],
    ) -> list[str]:
        merged: list[str] = []
        for item in [*primary, *secondary]:
            if item and item not in merged:
                merged.append(item)
        return merged

    def _normalize_inputs(self, values: list[str]) -> list[str]:
        normalized: list[str] = []
        for value in values:
            item = value.strip()
            if item and item not in normalized:
                normalized.append(item)
        return normalized

    def _write_json(self, path: Path, payload: dict[str, object]) -> None:
        temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=True)
        os.replace(temp_path, path)
