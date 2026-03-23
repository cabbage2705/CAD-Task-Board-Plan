# CAD Task Board Plan

## Purpose

This roadmap describes the evolution of the current local-first CAD multi-agent workflow from a **stable, review-strong torsion-rig pipeline** into a **mechanism-aware CAD generator** that can produce different part/assembly packages from task content while preserving the existing governance, packaging, and approval model.

The plan is organized into:
- completed milestones
- active system baseline
- planned milestones
- shared contracts and rules for future work

---

## Current System Baseline

The current system already supports a production-lite CAD workflow with:

- manager-driven task routing
- local-first JSON state store and artifact storage
- planner, checker, cad executor, and QA/docs workers
- SolidWorks-backed local CAD runner on Windows
- native CAD generation for multiple mechanism families
- STEP export
- enriched BOM generation
- package summary, approval packet, and release packet
- warning severity, release blockers, and diagnostics
- review-vs-release governance

### Current CAD Scope

The current workflow is **not yet a general CAD generator from arbitrary task text**.
It is best described as a:

**parameterized design-family workflow**

with these native design families already implemented:
- `torsion_rig`
- `slider_crank`
- `gear_train`
- `slider_crank_with_gear_train`

Current runtime can generate:
- `main_torsion_shaft.sldprt`
- `clamp_jaw.sldprt`
- `torsion_machine_assembly.sldasm`
- `crank_disk.sldprt`
- `connecting_rod.sldprt`
- `slider_block.sldprt`
- `slider_crank_assembly.sldasm`
- `driver_gear.sldprt`
- `idler_gear.sldprt`
- `output_gear.sldprt`
- `gear_train_assembly.sldasm`
- `slider_crank_gear_train_assembly.sldasm`
- `assembly.step`
- `bom.csv`
- `package_summary.json`
- `approval_packet.json`
- `release_packet.json` when governance allows
- optional/best-effort PDF review files when environment permits

### Current Limitation

The main remaining limitation in the live CAD path is:
- **assembly mating reliability**, especially around late-bound SolidWorks COM behavior, reference-axis creation, and concentric mate robustness

Therefore the system is currently:
- **strong for review packages**
- **good for release governance**
- **not yet consistently strong for release-ready assembly mating**

---

## Completed Milestones

The following milestones are considered completed and should be treated as stable foundations unless a later milestone explicitly changes them.

### Milestone 0.2 — Automated Manager Run Loop

Key outcomes:
- manager can execute a real worker loop instead of only manual routing
- real workers exist for planner, checker, and QA/docs
- artifact contracts for `spec.json`, `check_report.json`, and `summary.md`
- clear failure and clarification handling

### Milestone 0.5c — Real SolidWorks Runtime Verification

Key outcomes:
- local SolidWorks runner can be verified on a real Windows machine
- runtime health-check and sample CAD generation paths exist
- real `.sldprt` generation was proven on a compatible machine

### Milestone 0.6 — Second Part + Assembly Package

Key outcomes:
- CAD execution expanded from one part to:
  - shaft part
  - clamp jaw part
  - real assembly file
- manifest validation now covers a multi-file CAD package
- QA/review flow accepts a real assembly artifact

### Milestone 0.7 — Review / Release Package Baseline

Key outcomes:
- package moved beyond native CAD files into a review-ready bundle
- STEP export, BOM, and package summary became part of the standard CAD output
- QA now validates a package, not only raw CAD artifacts

### Milestone 0.8 — Mate Attempt Through SolidWorks COM

Key outcomes:
- assembly generation moved from passive placement to real mate attempts
- manifest began tracking mate attempt/success status
- assembly quality became visible to governance instead of being hidden inside CAD runtime behavior

### Milestone 0.9a — Assembly Quality Gate

Key outcomes:
- release readiness became explicitly tied to assembly quality
- `review_only`, `release_ready`, and `not_release_ready` were separated clearly
- floating components, post-mate validation, and blockers began driving governance

### Milestone 0.9b — Approval / Release Packet Standardization

Key outcomes:
- `approval_packet.json` became mandatory at QA
- `release_packet.json` became conditional on `release_ready`
- review and release branches gained standardized packet contracts

### Milestone 1.0 — Production-Lite Governance Foundation

Key outcomes:
- warning severity model
- richer diagnostics
- release blockers
- approval/release governance
- stronger contract validation

### Milestone 1.1 — Post-Mate Diagnostics Hardening

Key outcomes:
- post-mate verification metadata
- floating / under-constrained hints
- one-pass safe retry/repair strategy
- assembly quality affects release path

### Milestone 1.2 — Review Package Polish

Key outcomes:
- operator-friendly review/release summaries
- best-effort PDF review metadata layer
- richer package summary for human review

### Milestone 1.3 — BOM Enrichment + PDF Runtime Stabilization

Track A:
- enriched BOM metadata
- stronger BOM references in package summary and packets

Track B:
- best-effort runtime PDF export path
- clear PDF status and limitations
- package remains valid when PDF is unavailable by policy

### Milestone UI-1 — Thin Operator Dashboard

Key outcomes:
- local board view
- task detail view
- packet/artifact detail view
- thin approval view
- read-only-first operator UX without changing backend governance

---

## Long-Term Direction

### From Fixed Pipeline to Mechanism-Aware Generator

Target evolution:

- current: `task -> planner -> checker -> fixed CAD package`
- target: `task -> planner intent classification -> canonical design spec -> generator registry -> mechanism-specific CAD package`

### Guiding Principles

- keep the existing manager, workflow, state machine, and local-first storage model
- preserve review/release packets, diagnostics, and governance already in place
- add a canonical design-spec layer before expanding generator logic
- avoid jumping directly from free-form task text to unrestricted CAD generation
- support new mechanism families incrementally through explicit generator modules
- keep clarification conservative when dimensions are under-specified

---

## Planned Milestones

### Milestone 1.4 — Canonical Design Spec + Generator Registry

Status:
- implemented as the current planning/executor baseline
- establishes the canonical spec and routing layer for future generator families
- leaves runtime CAD geometry on the stable torsion-rig path except for placeholder-adapter classification cases

### Goal
Introduce a canonical mechanism-aware design spec and a lightweight generator registry while keeping current torsion-rig behavior as the default supported path.

### Key Outcomes

Planner emits new top-level spec fields such as:
- `design_family`
- `mechanism_type`
- `topology`
- `parts_to_generate`
- `assemblies_to_generate`
- `geometry_parameters`
- `generation_strategy`
- `required_inputs_by_family`
- `clarification_requirements`
- `generator_version`

Planner performs first-pass intent classification from:
- `title`
- `user_goal`
- required inputs
- obvious domain keywords

CAD execution no longer assumes one fixed generator path internally.
A lightweight generator registry routes execution to:
- `torsion_rig`
- optional safe starter families added in the same milestone

Backward compatibility must remain for the existing torsion-rig workflow.

### Expected Scope

- no major runtime geometry expansion yet
- no image understanding requirement
- no combined mechanism generation yet

### Completion Criteria

- two tasks with different classified mechanism types produce different internal specs
- executor selects generator strategy by `mechanism_type`
- torsion-rig legacy path still works without breaking the current test suite

### Implementation Notes

- planner now emits canonical mechanism-aware fields alongside the legacy spec contract
- executor now resolves a `GenerationPlan` through a lightweight registry
- currently supported mechanism types:
  - `torsion_rig`
  - `plate_bracket`
  - `slider_crank`
- `plate_bracket` and `slider_crank` currently remain placeholder execution adapters so that the live runtime/package flow stays stable while the planning/checker/package layers evolve

---

### Milestone 1.5 — First New Mechanism Family: `slider_crank`

Status:
- implemented at the planning, checking, and package-governance layers
- native CAD generation is now implemented for the first slider-crank family pass
- milestone `1.5c` now adds a dedicated smoke-test CLI for the native slider-crank family
- next recommended step is milestone 1.6, unless stronger native slider-crank mating becomes the immediate priority

### Goal
Introduce the first non-torsion mechanism family.

### Key Outcomes

- planner can classify crank-slider requests and populate mechanism-specific required inputs
- canonical spec introduces a crank-slider topology with:
  - crank
  - connecting rod
  - slider block
  - assembly definition
- generator registry selects a `slider_crank` generator
- checker validates basic crank-slider sanity:
  - crank radius
  - rod length
  - implied stroke
- summary, manifest, and packets identify slider-crank artifacts and limitations

### Expected Scope

- simple 2D/3D block-and-pin style placeholder geometry is acceptable
- basic assembly alignment only
- no advanced mates beyond what current runtime can safely support

### Placeholder Policy

Allowed in first pass:
- simple body geometry
- simplified pin/block representations
- review-only placeholder geometry only when topology is clear and the spec records explicit engineering assumptions for the missing dimensions
- placeholder outputs produced under assumptions must remain visibly `review_only`

Not allowed:
- fabricated dimensions from vague task text
- emitting placeholder geometry when the spec still lacks enough information to explain the assumptions that drove it
- implying kinematic validity when geometry is only placeholder

### Completion Criteria

- a slider-crank task results in a non-torsion package
- missing crank-slider dimensions cause `need_clarification`
- happy path still flows through the same high-level stages

### Implementation Notes

- planner now emits `mechanism_type=slider_crank`
- canonical topology now includes:
  - `crank_disk`
  - `connecting_rod`
  - `slider_block`
  - `slider_crank_assembly`
- checker now validates basic slider-crank sanity with:
  - crank radius
  - connecting rod length
  - implied stroke
- package summary, approval packet, release packet, and summary identify slider-crank packages explicitly
- runtime CAD output now generates a native first-pass slider-crank package:
  - `crank_disk.sldprt`
  - `connecting_rod.sldprt`
  - `slider_block.sldprt`
  - `slider_crank_assembly.sldasm`
  - `assembly.step`
- operators can now smoke test this family directly with:
  - `python -m app.main verify-slider-crank-runtime`
- current native slider-crank assembly path uses conservative plane-only mates and should be treated as review-oriented until a stronger kinematic mate plan is added

---

### Milestone 1.6 — `gear_train` Family

Status:
- implemented as the second native mechanism family
- planner, checker, generator registry, cad executor, and package layer now support `gear_train`
- native runtime now produces a first-pass gear-train package with three gear parts, one assembly, STEP, BOM, and the standard review/release payloads
- current native gear geometry remains deliberately conservative: cylindrical placeholder gears and review-oriented plane alignment are used while tooth-detail and mesh-aware mating remain deferred

### Goal
Introduce a gear-train generator family and mechanism-specific validation rules.

### Key Outcomes

- planner can classify `gear_train` requests from task text
- checker validates simple gear-train constraints such as:
  - gear count consistency
  - tooth-count or pitch-diameter completeness
  - center-distance feasibility when enough inputs exist
- a dedicated gear-train generator produces:
  - gear parts
  - a basic gear assembly
  - the same review/release package structure used by other workflows
- packets and summaries explain clearly when geometry is review-only because center distances or ratios remain under-specified

### Expected Scope

- 2-gear and 3-gear trains only in the first pass
- simple cylindrical placeholder gears are acceptable
- no involute-tooth accuracy requirement in this milestone
- no high-fidelity gear mesh simulation

### Placeholder Policy

Allowed in first pass:
- simplified cylindrical gear placeholders
- review-only placeholder geometry only when tooth-count, diameter, or center-distance assumptions are explicitly captured in the spec
- placeholder gear packages created under assumptions must remain visibly `review_only`

Not allowed:
- fake gear ratios from vague text
- fake center distances without explicit assumptions
- placeholder gear geometry with no traceable assumption set

### Completion Criteria

- gear-train tasks produce gear-specific artifacts rather than torsion-rig artifacts
- checker emits mechanism-aware clarification or failure messages
- package outputs remain compatible with the existing CAD execution and QA pipeline

---

### Milestone 1.7 — Combined Mechanism Package: `slider_crank_with_gear_train`

Status:
- implemented as the first combined native mechanism family
- planner, checker, generator registry, cad executor, and package layer now support `slider_crank_with_gear_train`
- native runtime now produces a first-pass combined package with six native part files, one assembly, STEP, BOM, and the standard review/release payloads
- milestone `1.7b` now adds a dedicated smoke-test CLI for the combined family
- combined runtime has now been hardened far enough to reach `full_basic_mate` and `release_ready` on the validated local SolidWorks machine under the current governance rules
- torque-transfer coupling, gear meshing, and richer kinematic mates remain deferred even though the basic combined release path is now proven

### Goal
Introduce the first combined mechanism package for requests such as a crank-slider coupled to a three-gear mechanism.

### Key Outcomes

- planner can classify combined mechanism requests and emit `mechanism_type=slider_crank_with_gear_train`
- spec carries enough geometry placeholders to represent:
  - crank
  - connecting rod
  - slider
  - gears
  - combined assembly
- generator registry selects a combined mechanism generator
- CAD output package differs materially from the torsion-rig package
- review/release bundle, manifest, summary, approval packet, and release packet reflect the new topology

### Guardrail

Do not build the combined package unless:
- `slider_crank` family support is already stable enough to classify and clarify correctly
- `gear_train` family support is already stable enough to classify and clarify correctly

If either side is under-specified:
- route to `need_clarification`
- do not fabricate combined geometry

### Expected Scope

- combined topology only
- basic placeholder geometry is acceptable in the first pass
- no advanced motion study
- no solver-level kinematics
- no new UI paradigm

### Completion Criteria

- task content mentioning crank-slider plus gears no longer routes into the torsion-rig generator
- package summary and summary.md clearly identify the combined mechanism package
- missing dimensions still route to `need_clarification` rather than producing misleading geometry

### Implementation Notes

- planner now emits `mechanism_type=slider_crank_with_gear_train`
- canonical topology now includes:
  - `crank_disk`
  - `connecting_rod`
  - `slider_block`
  - `driver_gear`
  - `idler_gear`
  - `output_gear`
  - `slider_crank_gear_train_assembly`
- checker now runs a combined sanity pass that merges:
  - slider-crank sanity
  - gear-train sanity
  - a shared `sanity_ok` decision
- package summary, approval packet, release packet, and summary identify combined packages explicitly
- runtime CAD output now generates a native first-pass combined package:
  - `crank_disk.sldprt`
  - `connecting_rod.sldprt`
  - `slider_block.sldprt`
  - `driver_gear.sldprt`
  - `idler_gear.sldprt`
  - `output_gear.sldprt`
  - `slider_crank_gear_train_assembly.sldasm`
  - `assembly.step`
- operators can now smoke test this family directly with:
  - `python -m app.main verify-slider-crank-gear-runtime`
- combined assembly hardening now includes:
  - conservative plane alignment within each subgroup
  - cross-anchor mates between the slider-crank and gear-train subgroups
  - save-and-reopen repair
  - promotion to `full_basic_mate` when all six planned basic mates are recovered
  - explicit warnings that torque-transfer coupling and gear meshing are not yet implemented

---

### Milestone 1.8 — Runner Input Schema v2 and Mechanism-Specific Mate Plans

Status:
- implemented as the first follow-on hardening step after `1.7`
- planner now emits `runner_input_schema_version=cad_runner_input_v2` and a mechanism-specific `mate_plan`
- cad executor now writes `runner_input.json` for every CAD execution package and passes it through the local runner path
- package summary, approval packet, release packet, and summary now surface runner-input and mate-plan metadata

### Goal
Make multi-family CAD execution easier to scale by standardizing the runner payload and exposing the intended mate plan as a first-class contract.

### Key Outcomes

- `spec.json` now includes:
  - `runner_input_schema_version`
  - `mate_plan`
- `runner_input.json` is now a stable artifact in each CAD package
- the local runner accepts `--input-json` with `cad_runner_input_v2`
- review/release packets now show the mechanism-specific mate-plan summary instead of hiding it inside runner code

### Guardrail

- keep CLI flag execution backward-compatible
- do not require heavyweight runner refactors to adopt schema v2
- do not weaken existing manifest/package/governance validation while adding new runner-input metadata

### Completion Criteria

- planner emits schema-v2 runner metadata for all supported mechanism families
- command-runner execution writes `runner_input.json`
- local runner can accept `--input-json`
- package summary and QA packets expose mate-plan metadata consistently
- legacy CLI-driven runtime paths still pass

---

## Canonical Design-Spec Direction

The design-spec contract should gradually evolve from a single fixed `cad_parameters` payload into a canonical structure that allows multiple generator families.

### Planned Additions

- `design_family`
- `mechanism_type`
- `topology`
- `parts_to_generate`
- `assemblies_to_generate`
- `geometry_parameters`
- `motion_intent`
- `reference_requirements`
- `engineering_assumptions`
- `generation_strategy`
- `required_inputs_by_family`
- `clarification_requirements`
- `generator_version`

### Near-Term Rule

- keep the current `cad_parameters` structure for backward compatibility
- add the new mechanism-aware fields beside it
- only retire old assumptions after multiple generators are stable

---

## Generator Registry Direction

The CAD execution layer should evolve toward explicit generator modules instead of one hard-coded path.

### Suggested Module Layout

- `app/generators/base.py`
- `app/generators/registry.py`
- `app/generators/torsion_rig_generator.py`
- `app/generators/slider_crank_generator.py`
- `app/generators/gear_train_generator.py`
- `app/generators/slider_crank_gear_generator.py`

### Suggested Execution Model

1. `planner_worker` classifies the task and writes a canonical spec.
2. `cad_executor_worker` loads the spec and resolves a generator from the registry.
3. The selected generator builds a runner input package or direct CAD parameter set.
4. The existing manifest, BOM, package summary, and QA packet flow remains unchanged at the outer package layer.

---

## Mechanism-Aware Clarification Policy

As mechanism support grows, missing inputs should be handled by family-specific clarification logic instead of one generic input list.

### Examples

#### `slider_crank`
- crank radius
- connecting-rod length
- slider stroke or derived geometry

#### `gear_train`
- gear count
- tooth counts or pitch diameters
- center distances or ratio assumptions

#### `slider_crank_with_gear_train`
- crank-slider core geometry
- gear-train geometry
- coupling assumptions between the two sub-mechanisms

### Rule

- if topology is recognizable but dimensions are not sufficient and no explicit assumption set is allowed or recorded, route to `need_clarification`
- if a family temporarily allows review-only placeholder geometry, the spec must record the assumptions and limitations explicitly
- do not fabricate mechanism dimensions from vague task text or images

---

## Risks / Constraints

Known constraints that shape milestones 1.4 to 1.7:

- free-form task text is often under-specified
- reference images usually describe topology, not trustworthy dimensions
- SolidWorks COM mating remains brittle for complex assemblies
- generator scope can become chaotic without a canonical spec layer
- placeholder geometry can create false confidence if not explicitly marked review-only

Therefore the roadmap prioritizes:

- explicit mechanism taxonomy
- conservative clarification rules
- generator modules per family
- stable packaging and governance reuse
- explicit guardrails before combined-family generation

---

## Completion Roadmap

### Phase A — Foundation

- Milestone 1.4
- canonical design-spec extension
- mechanism classification in planner
- generator registry in CAD execution
- torsion-rig remains the safe default

### Phase B — First New Mechanism

- Milestone 1.5
- slider-crank generator
- mechanism-specific checker rules
- review package reflects new topology

### Phase C — Multi-Gear Support

- Milestone 1.6
- gear-train generator
- gear-specific validation and clarification policies
- package/review payloads carry gear metadata cleanly

### Phase D — Combined Mechanism Package

- Milestone 1.7
- slider-crank plus gear-train package
- combined topology planning
- generator selection across multiple mechanism families
- package clearly differs from the torsion-rig baseline

### Phase E — Follow-On Hardening

- Milestone 1.8
- runner input schema v2
- mechanism-specific mate plans
- package-visible mate-plan metadata
- backward-compatible local runner adoption

Likely next steps after `1.8` include:

- reference-image-aware planning
- richer geometry validation
- stronger post-mate diagnostics for non-torsion assemblies
- kinematic coupling and meshing beyond basic spatial anchoring

---

## Reference: Core Workflow

1. User creates a task from one CAD idea.
2. Manager moves the task into planning.
3. `planner_worker` generates `spec.json`.
4. Manager either returns `need_clarification` when required inputs are still missing or hands off to `checker`.
5. `checker_worker` generates `check_report.json`.
6. Manager either:
   - returns `need_clarification` when checker reports missing required inputs
   - retries planning once when checker returns `FAILED` and the retry budget is still available
   - moves to `failed` when checker fails again after the retry budget is exhausted
   - or hands off to `cad_execution`
7. CAD execution generates the CAD package and governance artifacts.
8. `qa_docs_worker` generates summaries and packets.
9. Manager either completes the task directly or pauses in `waiting_approval`; review-vs-release approval remains encoded through `current_step`.

## Reference: Core Storage Strategy

- Task state: `board/tasks/<task_id>.json`
- Board index: `board/states/board_state.json`
- Event log: `board/logs/events.log`
- Artifacts: `board/artifacts/<task_id>/`
