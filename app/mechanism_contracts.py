from __future__ import annotations

from collections.abc import Mapping
from typing import Any


RUNNER_INPUT_SCHEMA_VERSION = "cad_runner_input_v2"
MATE_PLAN_SCHEMA_VERSION = "cad_mate_plan_v1"


def build_mate_plan(
    mechanism_type: str,
    cad_parameters: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    normalized = str(mechanism_type).strip() or "torsion_rig"
    if normalized == "slider_crank_with_gear_train":
        return {
            "schema_version": MATE_PLAN_SCHEMA_VERSION,
            "mechanism_type": normalized,
            "plan_name": "combined_cross_anchor_basic_mate_plan",
            "execution_mode": "combined_cross_anchor_plane_alignment_with_save_reopen_repair",
            "kinematic_scope": "basic_spatial_alignment",
            "planned_mate_count": 6,
            "critical_mates": [
                {
                    "id": "crank_to_rod_front_plane",
                    "type": "plane_anchor",
                    "entities": ["Front Plane@crank_disk", "Front Plane@connecting_rod"],
                },
                {
                    "id": "rod_to_slider_front_plane",
                    "type": "plane_anchor",
                    "entities": ["Front Plane@connecting_rod", "Front Plane@slider_block"],
                },
                {
                    "id": "driver_to_idler_top_plane",
                    "type": "plane_anchor",
                    "entities": ["Top Plane@driver_gear", "Top Plane@idler_gear"],
                },
                {
                    "id": "idler_to_output_top_plane",
                    "type": "plane_anchor",
                    "entities": ["Top Plane@idler_gear", "Top Plane@output_gear"],
                },
                {
                    "id": "crank_to_driver_cross_anchor",
                    "type": "cross_anchor_plane",
                    "entities": ["Right Plane@crank_disk", "Right Plane@driver_gear"],
                },
                {
                    "id": "slider_to_output_cross_anchor",
                    "type": "cross_anchor_plane",
                    "entities": ["Right Plane@slider_block", "Right Plane@output_gear"],
                },
            ],
            "optional_mates": [],
            "notes": [
                "Current plan focuses on stable spatial anchoring across the two sub-mechanisms.",
                "Torque-transfer coupling, gear meshing, and motion-defining joints remain outside milestone 1.8.",
            ],
        }
    if normalized == "gear_train":
        return {
            "schema_version": MATE_PLAN_SCHEMA_VERSION,
            "mechanism_type": normalized,
            "plan_name": "gear_train_basic_alignment_plan",
            "execution_mode": "gear_train_plane_alignment_with_save_reopen_repair",
            "kinematic_scope": "review_layout_only",
            "planned_mate_count": 2,
            "critical_mates": [
                {
                    "id": "driver_to_idler_top_plane",
                    "type": "plane_anchor",
                    "entities": ["Top Plane@driver_gear", "Top Plane@idler_gear"],
                },
                {
                    "id": "idler_to_output_top_plane",
                    "type": "plane_anchor",
                    "entities": ["Top Plane@idler_gear", "Top Plane@output_gear"],
                },
            ],
            "optional_mates": [],
            "notes": [
                "Current native gear family uses placeholder cylindrical gears and layout-oriented mates only."
            ],
        }
    if normalized == "slider_crank":
        return {
            "schema_version": MATE_PLAN_SCHEMA_VERSION,
            "mechanism_type": normalized,
            "plan_name": "slider_crank_basic_alignment_plan",
            "execution_mode": "plane_only_with_save_reopen_repair",
            "kinematic_scope": "review_layout_only",
            "planned_mate_count": 2,
            "critical_mates": [
                {
                    "id": "crank_to_rod_front_plane",
                    "type": "plane_anchor",
                    "entities": ["Front Plane@crank_disk", "Front Plane@connecting_rod"],
                },
                {
                    "id": "rod_to_slider_front_plane",
                    "type": "plane_anchor",
                    "entities": ["Front Plane@connecting_rod", "Front Plane@slider_block"],
                },
            ],
            "optional_mates": [],
            "notes": [
                "Current slider-crank path focuses on stable spatial review geometry before richer kinematic joints."
            ],
        }
    return {
        "schema_version": MATE_PLAN_SCHEMA_VERSION,
        "mechanism_type": "torsion_rig",
        "plan_name": "torsion_rig_basic_alignment_plan",
        "execution_mode": str(
            (cad_parameters or {}).get("assembly", {}).get("mate_strategy", "basic_alignment")
        ),
        "kinematic_scope": "basic_alignment",
        "planned_mate_count": 2,
        "critical_mates": [
            {
                "id": "shaft_to_clamp_axis_alignment",
                "type": "alignment",
                "entities": ["Axis@main_torsion_shaft", "Axis@clamp_jaw"],
            },
            {
                "id": "shaft_to_clamp_plane_anchor",
                "type": "plane_anchor",
                "entities": ["Front Plane@main_torsion_shaft", "Front Plane@clamp_jaw"],
            },
        ],
        "optional_mates": [],
        "notes": [
            "Torsion-rig basic alignment keeps the stable local runner path as the default family."
        ],
    }


def build_mate_plan_summary(mate_plan: Mapping[str, Any] | None) -> dict[str, Any]:
    payload = dict(mate_plan or {})
    critical = payload.get("critical_mates", [])
    optional = payload.get("optional_mates", [])
    critical_ids = [
        str(item.get("id", "")).strip()
        for item in critical
        if isinstance(item, Mapping) and str(item.get("id", "")).strip()
    ]
    optional_ids = [
        str(item.get("id", "")).strip()
        for item in optional
        if isinstance(item, Mapping) and str(item.get("id", "")).strip()
    ]
    return {
        "schema_version": str(payload.get("schema_version", MATE_PLAN_SCHEMA_VERSION)),
        "plan_name": str(payload.get("plan_name", "")).strip(),
        "mechanism_type": str(payload.get("mechanism_type", "")).strip(),
        "execution_mode": str(payload.get("execution_mode", "")).strip(),
        "kinematic_scope": str(payload.get("kinematic_scope", "")).strip(),
        "planned_mate_count": int(payload.get("planned_mate_count", 0) or 0),
        "critical_mate_ids": critical_ids,
        "optional_mate_ids": optional_ids,
    }
