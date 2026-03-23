from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.generators.base import GenerationPlan
from app.mechanism_contracts import RUNNER_INPUT_SCHEMA_VERSION, build_mate_plan


@dataclass(frozen=True)
class _RegistryGenerator:
    mechanism_type: str
    design_family: str
    generation_strategy: str
    generator_version: str = "1.4"

    def build_plan(self, spec: dict[str, Any]) -> GenerationPlan:
        cad_parameters = spec.get("cad_parameters", {})
        if not isinstance(cad_parameters, dict):
            raise ValueError("cad_executor requires valid cad_parameters in spec.json.")

        topology = spec.get("topology", {})
        geometry_parameters = spec.get("geometry_parameters", {})
        mate_plan = spec.get("mate_plan", {})
        parts_to_generate = spec.get("parts_to_generate", [])
        assemblies_to_generate = spec.get("assemblies_to_generate", [])
        runner_input_schema_version = str(
            spec.get("runner_input_schema_version", RUNNER_INPUT_SCHEMA_VERSION)
        ).strip() or RUNNER_INPUT_SCHEMA_VERSION

        if not isinstance(topology, dict):
            topology = {}
        if not isinstance(geometry_parameters, dict):
            geometry_parameters = {}
        if not isinstance(mate_plan, dict):
            mate_plan = {}
        if not isinstance(parts_to_generate, list):
            parts_to_generate = []
        if not isinstance(assemblies_to_generate, list):
            assemblies_to_generate = []
        if not mate_plan:
            mate_plan = build_mate_plan(
                mechanism_type=self.mechanism_type,
                cad_parameters=cad_parameters,
            )

        return GenerationPlan(
            mechanism_type=self.mechanism_type,
            design_family=self.design_family,
            generation_strategy=self.generation_strategy,
            generator_version=self.generator_version,
            runner_input_schema_version=runner_input_schema_version,
            cad_parameters=cad_parameters,
            topology=topology,
            geometry_parameters=geometry_parameters,
            mate_plan=mate_plan,
            parts_to_generate=[str(item) for item in parts_to_generate],
            assemblies_to_generate=[str(item) for item in assemblies_to_generate],
        )


class GeneratorRegistry:
    def __init__(self) -> None:
        self._generators = {
            "torsion_rig": _RegistryGenerator(
                mechanism_type="torsion_rig",
                design_family="torsion_rig",
                generation_strategy="torsion_rig_native_v1",
                generator_version="1.5",
            ),
            "plate_bracket": _RegistryGenerator(
                mechanism_type="plate_bracket",
                design_family="plate_bracket",
                generation_strategy="plate_bracket_placeholder_v1",
                generator_version="1.5",
            ),
            "slider_crank": _RegistryGenerator(
                mechanism_type="slider_crank",
                design_family="slider_crank",
                generation_strategy="slider_crank_native_v1",
                generator_version="1.5b",
            ),
            "slider_crank_with_gear_train": _RegistryGenerator(
                mechanism_type="slider_crank_with_gear_train",
                design_family="slider_crank_with_gear_train",
                generation_strategy="slider_crank_with_gear_train_native_v1",
                generator_version="1.7",
            ),
            "gear_train": _RegistryGenerator(
                mechanism_type="gear_train",
                design_family="gear_train",
                generation_strategy="gear_train_native_v1",
                generator_version="1.6",
            ),
        }

    def resolve(self, spec: dict[str, Any]) -> GenerationPlan:
        mechanism_type = self._derive_mechanism_type(spec)
        generator = self._generators.get(mechanism_type)
        if generator is None:
            raise ValueError(
                f"cad_executor does not support mechanism_type '{mechanism_type}' yet."
            )
        return generator.build_plan(spec)

    def _derive_mechanism_type(self, spec: dict[str, Any]) -> str:
        explicit = str(spec.get("mechanism_type", "")).strip()
        if explicit:
            return explicit

        inferred_design_type = str(spec.get("inferred_design_type", "")).strip()
        if inferred_design_type in {"mounting_bracket", "plate"}:
            return "plate_bracket"
        return "torsion_rig"
