from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class GenerationPlan:
    mechanism_type: str
    design_family: str
    generation_strategy: str
    generator_version: str
    runner_input_schema_version: str
    cad_parameters: dict[str, dict[str, float | str]]
    topology: dict[str, Any]
    geometry_parameters: dict[str, Any]
    mate_plan: dict[str, Any]
    parts_to_generate: list[str]
    assemblies_to_generate: list[str]


class CadPackageGenerator(Protocol):
    mechanism_type: str
    design_family: str
    generation_strategy: str
    generator_version: str

    def build_plan(self, spec: dict[str, Any]) -> GenerationPlan:
        ...
