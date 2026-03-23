# Implementation Notes

## Milestone 1.4 Canonical Design Spec + Generator Registry

Milestone 1.4 keeps the current local-first workflow and runtime contracts intact, but adds the first layer needed to move from a fixed torsion-rig pipeline toward a mechanism-aware CAD generator.

### Canonical Planner Spec

`spec.json` now includes these additional top-level fields:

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

The legacy fields remain in place for compatibility:

- `inferred_design_type`
- `required_inputs`
- `missing_inputs`
- `engineering_inputs`
- `cad_parameters`
- `assumptions`

### Mechanism Classification

The planner now performs a first-pass classification from `title`, `user_goal`, and `inferred_design_type`.

Currently supported classifications:

- `torsion_rig`
- `plate_bracket`
- `slider_crank`
- `gear_train`
- `slider_crank_with_gear_train`

Current policy:

- `torsion_rig` remains the default native generation family.
- `plate_bracket` is represented as a canonical non-torsion mechanism type in `spec.json`, but still routes through a placeholder execution adapter that reuses the stable torsion-rig CAD package at runtime.
- `slider_crank` is represented as the first mechanism-aware motion family in `spec.json` and now routes through a native slider-crank CAD generator path.

This keeps workflow/package compatibility while allowing future milestones to attach a real `plate_bracket` generator without redesigning the planner contract again.

### Generator Registry

`CadExecutorWorker` now resolves a `GenerationPlan` through a lightweight generator registry before normalizing `cad_parameters` and invoking the local CAD runner.

Current registry mappings:

- `torsion_rig` -> `torsion_rig_native_v1`
- `plate_bracket` -> `plate_bracket_placeholder_v1`
- `slider_crank` -> `slider_crank_native_v1`
- `gear_train` -> `gear_train_native_v1`
- `slider_crank_with_gear_train` -> `slider_crank_with_gear_train_native_v1`

If a task or spec requests an unsupported `mechanism_type`, CAD execution fails with a clear error instead of silently falling back to the torsion-rig path.

### Package Summary Additions

`package_summary.json` now carries these mechanism-aware fields when available:

- `design_family`
- `mechanism_type`
- `generation_strategy`
- `generator_version`
- `runner_input_schema_version`
- `runner_input_file`
- `mate_plan`
- `mate_plan_summary`

These fields are additive and do not change the existing review/release package validation rules.

### Current Limitation

Milestone 1.4 changes the planning/specification layer and executor routing layer only.
It does **not** yet introduce a new real CAD geometry family beyond the existing torsion-rig runtime path.

That means:

- task intent is now classified more accurately
- package metadata now distinguishes design families
- executor can reject unsupported mechanism types early
- `plate_bracket` still uses placeholder execution for runtime compatibility
- `slider_crank` can now move into a native runtime path without changing the high-level workflow
- `gear_train` and `slider_crank_with_gear_train` can now move through native runtime paths without changing the high-level workflow

## Milestone 1.6 Second New Mechanism Family: `gear_train`

Milestone 1.6 introduces the first multi-gear mechanism family on top of the canonical spec and generator registry added in milestone 1.4.

### What Is Implemented

- planner now classifies gear-train tasks from terms such as:
  - `gear train`
  - `geartrain`
  - `3 gears`
  - `three gears`
  - `bánh răng`
  - `banh rang`
- inferred canonical topology includes:
  - `driver_gear`
  - `idler_gear`
  - `output_gear`
  - `gear_train_assembly`
- planner emits gear-train-specific required inputs when none are supplied:
  - `gear tooth counts`
  - `pitch diameters`
  - `center distances`
  - `material`
- checker now runs a basic gear-train sanity pass using:
  - tooth counts
  - pitch diameters
  - driver-to-idler center distance
  - idler-to-output center distance

### Native Runtime Policy

Milestone 1.6 adds a native gear-train CAD family while keeping the workflow, package summary, approval packet, release packet, and governance contracts intact.

Current runtime behavior:

- `gear_train` is routed through `gear_train_native_v1`
- the native CAD package now generates:
  - `driver_gear.sldprt`
  - `idler_gear.sldprt`
  - `output_gear.sldprt`
  - `gear_train_assembly.sldasm`
  - `assembly.step`
- `package_summary.json`, `approval_packet.json`, `release_packet.json`, and `summary.md` identify the package as `gear_train`
- first-pass native gear geometry uses cylindrical gear placeholders that preserve pitch diameter and bore metadata
- involute tooth detail and tooth mesh validation are explicitly deferred and recorded as warnings/limitations
- gear-train assembly uses conservative top-plane/front-plane alignment plus a save-and-reopen repair attempt when the first in-memory mate pass cannot establish a stable selection context
- first-pass gear-train packages should generally remain `review_only` until stronger rotational/mesh-aware mates are added

### Checker Behavior

For `gear_train`, checker computes best-effort sanity metrics:

- `driver_to_idler_center_error_mm`
- `idler_to_output_center_error_mm`
- `overall_ratio`
- `sanity_ok`

The task is considered `SAFE` when:

- all tooth counts are positive
- all pitch diameters are positive
- `gear_count >= 2`
- both center distances are within the accepted sanity tolerance of the implied pitch-diameter pair

If the geometry is inconsistent, checker now returns a failed report with gear-train-specific reasoning instead of falling back to torsion-rig language.

## Milestone 1.5 First New Mechanism Family: `slider_crank`

Milestone 1.5 introduces the first non-torsion mechanism family at the planning, checking, and package-governance layers, and milestone `1.5b` extends that work into a native SolidWorks runtime path.

### What Is Implemented

- planner now classifies slider-crank tasks from terms such as:
  - `slider crank`
  - `crank-slider`
  - `tay quay`
  - `con truot`
- inferred canonical topology includes:
  - `crank_disk`
  - `connecting_rod`
  - `slider_block`
  - `slider_crank_assembly`
- planner emits slider-crank-specific required inputs when none are supplied:
  - `crank radius`
  - `connecting rod length`
  - `slider block dimensions`
  - `material`
- checker now runs a basic slider-crank sanity pass using:
  - `crank_radius_mm`
  - `connecting_rod_length_mm`
  - `slider_stroke_mm`

### Native Runtime Policy (`1.5b`)

Milestone `1.5b` adds a native slider-crank CAD family while keeping the workflow, package summary, approval packet, release packet, and governance contracts intact.

Current runtime behavior:

- `slider_crank` is routed through `slider_crank_native_v1`
- the native CAD package now generates:
  - `crank_disk.sldprt`
  - `connecting_rod.sldprt`
  - `slider_block.sldprt`
  - `slider_crank_assembly.sldasm`
  - `assembly.step`
- `package_summary.json`, `approval_packet.json`, `release_packet.json`, and `summary.md` identify the package as `slider_crank`
- slider-crank runtime uses conservative plane-only assembly mates in the first native pass, so packages should usually remain `review_only` until a stronger kinematic mate plan is added
- `connecting_rod` now uses a dual-path runtime strategy:
  - try a more detailed dual-hole rod profile first
  - if SolidWorks rejects that detailed profile on the current machine, fall back to a stable clamp-like simplified rod body and record the fallback in warnings
- slider-crank assembly mating now includes a save-and-reopen repair attempt when the first in-memory mate pass cannot establish a usable selection context
- runner save metadata for slider-crank now records:
  - rod `geometry_mode` (`detailed_native` or `stable_fallback`)
  - rod fallback reason when the detailed profile fails
  - assembly `mate_execution_mode` and repair summary
- `plate_bracket` remains the only non-torsion family that still routes through a placeholder execution adapter

### Dedicated Smoke Test CLI (`1.5c`)

Milestone `1.5c` adds a dedicated CLI smoke-test path for the native slider-crank family.

Available verification commands:

- `python -m app.main verify-cad-runtime`
  - torsion-rig runtime smoke test
- `python -m app.main verify-slider-crank-runtime`
  - slider-crank native runtime smoke test
- `python -m app.main verify-gear-train-runtime`
  - gear-train native runtime smoke test

The slider-crank smoke test reuses `tools/verify_cad_runtime.py`, but pins:

- `--mechanism-type slider_crank`
- native slider-crank output names
- slider-crank sample dimensions

This keeps the existing torsion runtime verification stable while giving operators a family-specific smoke test for the first non-torsion native generator.

Milestone `1.6b` extends the same pattern to `gear_train` by pinning:

- `--mechanism-type gear_train`
- native gear-train output names
- sample driver / idler / output gear dimensions and center distances

This gives operators a dedicated SolidWorks smoke test for the second mechanism family without changing the main workflow or the packet/governance contracts.

### Checker Behavior

For `slider_crank`, checker computes best-effort sanity metrics:

- `rod_to_radius_ratio`
- `stroke_error_mm`
- `sanity_ok`

The task is considered `SAFE` when:

- `crank_radius_mm > 0`
- `connecting_rod_length_mm > crank_radius_mm`
- `slider_stroke_mm > 0`
- `slider_stroke_mm` is close enough to `2 * crank_radius_mm`

If the geometry is inconsistent, checker now returns a failed report with slider-crank-specific reasoning instead of forcing torsion-language errors.

## Milestone 1.7 Combined Mechanism Family: `slider_crank_with_gear_train`

Milestone 1.7 introduces the first combined native mechanism family on top of the canonical spec and generator registry established by milestones 1.4 to 1.6.

### What Is Implemented

- planner now classifies combined tasks from requests that mention both slider-crank and gear-train intent, for example:
  - `slider crank + gears`
  - `crank slider with 3 gears`
  - `tay quay con truot 3 banh rang`
- inferred canonical topology includes:
  - `crank_disk`
  - `connecting_rod`
  - `slider_block`
  - `driver_gear`
  - `idler_gear`
  - `output_gear`
  - `slider_crank_gear_train_assembly`
- planner emits combined-family required inputs when none are supplied:
  - `crank radius`
  - `connecting rod length`
  - `slider stroke`
  - `gear tooth counts`
  - `pitch diameters`
  - `center distances`
  - `coupling assumptions`
  - `material`
- checker now runs a best-effort combined sanity pass that merges:
  - slider-crank sanity
  - gear-train sanity
  - a shared `sanity_ok` result

### Native Runtime Policy

Milestone 1.7 adds a native combined CAD family while keeping the workflow, package summary, approval packet, release packet, and governance contracts intact.

Current runtime behavior:

- `slider_crank_with_gear_train` is routed through `slider_crank_with_gear_train_native_v1`
- the native CAD package now generates:
  - `crank_disk.sldprt`
  - `connecting_rod.sldprt`
  - `slider_block.sldprt`
  - `driver_gear.sldprt`
  - `idler_gear.sldprt`
  - `output_gear.sldprt`
  - `slider_crank_gear_train_assembly.sldasm`
  - `assembly.step`
- `package_summary.json`, `approval_packet.json`, `release_packet.json`, and `summary.md` identify the package as `slider_crank_with_gear_train`
- the first-pass combined assembly is intentionally layout-oriented:
  - the slider-crank loop and gear train are placed together in one assembly
  - conservative plane alignment is attempted within each subgroup
  - additional cross-subgroup plane anchors are attempted between the crank and driver gear, and between the slider and output gear
  - a save-and-reopen repair attempt is used when the first in-memory mate pass cannot establish a usable selection context
- the current combined native path records explicit limitations and should be treated as review-oriented until stronger coupling and kinematic mates are implemented
- when all planned cross-anchor plane mates succeed, the manifest now records:
  - `floating_components_detected = 0`
  - `repair_succeeded = true` when save/reopen materially improves mate coverage
  - `assembly_repair_summary.fully_anchored_basic_alignment = true`
  - on machines where save/reopen repair recovers all planned basic mates, `assembly_status` can now promote to `full_basic_mate`
  - under the current governance rules that promotion can classify the package as `release_ready`, even though kinematic joints, torque-transfer coupling, and true gear meshing are still simplified and recorded as non-blocking limitations

### Combined Mechanism Limitations

The current milestone 1.7 implementation does **not** claim a physically coupled, kinematically validated mechanism.

Known limitations recorded in the package:

- torque-transfer coupling between the slider-crank loop and the gear train is not yet implemented
- gear mesh mates are not yet implemented
- crank-pin / rod / slider joint semantics are still conservative and review-oriented
- combined packages can now promote to `release_ready` when all planned basic mates are recovered and governance blockers remain empty, but the package still records non-kinematic limitations explicitly

### Dedicated Smoke Test CLI (`1.7b`)

Milestone `1.7b` adds a dedicated CLI smoke-test path for the combined native family.

Available verification commands:

- `python -m app.main verify-cad-runtime`
  - torsion-rig runtime smoke test
- `python -m app.main verify-slider-crank-runtime`
  - slider-crank native runtime smoke test
- `python -m app.main verify-gear-train-runtime`
  - gear-train native runtime smoke test
- `python -m app.main verify-slider-crank-gear-runtime`
  - combined slider-crank + gear-train native runtime smoke test

The combined smoke test reuses `tools/verify_cad_runtime.py`, but pins:

- `--mechanism-type slider_crank_with_gear_train`
- native combined-family output names
- sample slider-crank plus three-gear dimensions

This keeps the existing family-specific verification pattern consistent without changing the main workflow or the packet/governance contracts.

## Milestone 1.8 Runner Input Schema v2 and Mate-Plan Contracts

Milestone 1.8 hardens the multi-family CAD path by turning the runner payload and mate intent into explicit artifacts instead of implicit executor logic.

### What Is Implemented

- planner now emits:
  - `runner_input_schema_version = cad_runner_input_v2`
  - `mate_plan`
- `GenerationPlan` now carries:
  - runner input schema version
  - mechanism-specific mate plan
- `cad_executor_worker` now writes `runner_input.json` into every CAD artifact directory
- `CommandCadRunner` now passes `--input-json runner_input.json` while still preserving the existing CLI flags for backward compatibility
- `tools/local_cad_runner.py` now accepts `--input-json` with schema `cad_runner_input_v2`
- `package_summary.json`, `approval_packet.json`, `release_packet.json`, and `summary.md` now surface:
  - `runner_input_schema_version`
  - `runner_input_file`
  - `mate_plan`
  - `mate_plan_summary`

### Contract Shape

`runner_input.json` now contains:

- `schema_version`
- `mechanism_type`
- `command_arguments`
- `cad_parameters`
- `mate_plan`
- `mate_plan_summary`

### Current Mechanism-Specific Mate Plans

- `torsion_rig`
  - basic shaft/clamp alignment plan
- `slider_crank`
  - conservative plane-anchor mate plan
- `gear_train`
  - conservative gear-subgroup plane-anchor mate plan
- `slider_crank_with_gear_train`
  - combined cross-anchor basic mate plan with six planned basic mates

### 1.8 Scope Guardrail

- schema v2 is additive and backward-compatible
- legacy direct CLI flag execution still works
- schema v2 does not imply stronger kinematic truth by itself; it only makes the runner contract and mate intent explicit

## Milestone UI-1 Operator Dashboard

Milestone UI-1 adds a thin local operator dashboard without changing the existing CLI workflow, state machine, or release governance.

### Runtime / Dependency Model

- UI-1 uses the Python standard library only.
- No Flask, FastAPI, SPA framework, or database migration layer is required.
- The dashboard reads directly from the existing task JSON files and artifact folders.
- Approval actions call the existing `BoardManager.approve_task()` flow.

### How To Run UI-1 Locally

Run:

- `python -m app.main serve-ui`

Optional host and port:

- `python -m app.main serve-ui --host 127.0.0.1 --port 8787`

Then open:

- `http://127.0.0.1:8787/board`

### Screens / Modes

UI-1 currently provides four operator-facing views:

- Board view
  - lists tasks from the existing board state
  - shows status, owner, current step, release readiness, warning summary, blocker count, and updated timestamp
  - supports filtering by backend task status
- Task detail view
  - shows task metadata, required/missing inputs, retry count, last error, handoff history
  - links to CAD/review artifacts and packets
  - shows release blockers and known limitations when package data is present
- Packet / artifact detail view
  - pretty-prints JSON packets
  - shows markdown as preformatted text
  - renders `bom.csv` as a simple table
  - shows unavailable state instead of crashing when an expected artifact is missing
- Approval action view
  - shows `Approve review package` only for review approval states
  - shows `Approve release package` only for release approval states
  - falls back to a disabled approval state when the task is not waiting for approval

### Approval Flow Support

- UI-1 supports approval only.
- It does not add reject flow, comments, or collaborative review.
- The dashboard respects existing backend governance:
  - review-only packages stay in the review approval path
  - release-ready packages stay in the release approval path
  - UI approval does not bypass backend state validation

### Error Handling / Missing Artifact Behavior

- Missing artifacts do not crash the dashboard.
- Missing `release_packet.json` is shown as expected when the package is not `release_ready`.
- Missing `bom.csv`, packet JSON, markdown summary, or PDF artifacts render as unavailable when possible.
- Unknown task IDs or unknown artifact names return a readable not-found page.

### UI-1 Limitations

- Read-only first: there is no task creation wizard in the dashboard.
- No realtime updates, websocket push, or auto-refresh.
- No embedded CAD preview or complex PDF viewer.
- Markdown is shown as preformatted text instead of a full markdown renderer.
- Approval still resolves through the existing backend `waiting_approval -> done/approved` transition.

## Milestone 1.0 Production-Lite Hardening

Milestone 1.0 keeps the existing local-first workflow and state machine, but hardens the production-facing contracts around CAD diagnostics, release governance, and review/release packets.

### Warning Severity Model

Warnings are now modeled as structured objects instead of plain strings wherever the current contract is generated or re-packaged:

- `cad_manifest.json`
- `package_summary.json`
- `approval_packet.json`
- `release_packet.json`
- `summary.md` in human-readable form

Warning schema:

- `code`
- `severity`
  - `info`
  - `warning`
  - `blocking_warning`
- `message`
- `source`
- `related_artifact` (optional)

Backward compatibility:

- `CadExecutorWorker` still accepts legacy string warnings in incoming manifests and normalizes them into structured warning objects before building `package_summary.json`.

### Diagnostics Model

`cad_manifest.json` and `package_summary.json` now carry richer assembly diagnostics:

- `mate_attempted`
- `mate_succeeded`
- `mate_count`
- `failed_mate_details`
- `floating_component_hints`
- `post_mate_validation_status`
  - `passed`
  - `warning`
  - `failed`
- `release_readiness`
- `release_blockers`
- `warning_severity_summary`

`failed_mate_details` is a structured list with:

- `mate_type`
- `target_entities`
- `error_message`
- `stage`

`floating_component_hints` is a best-effort list describing which components may still be under-constrained.

### Release Governance Rules

The current release path is governed by these rules:

- `full_basic_mate` can become `release_ready` only when:
  - `post_mate_validation_status == passed`
  - no `blocking_warning` exists
  - `release_blockers` is empty
- `partial_alignment_only` becomes `review_only`
- `mate_attempt_failed` becomes `not_release_ready`
- any `blocking_warning` prevents `release_ready`
- any non-empty `release_blockers` list explains why the package is not release-ready

The manager still preserves the existing workflow:

- review-only packages still move through the review approval path
- release-ready packages move through the release approval path
- not-release-ready packages do not get a `release_packet.json`

### Packet Contracts

`approval_packet.json` is required for every package that reaches `qa_review`.

`approval_packet.json` includes:

- package identity
- checker status
- native CAD files
- review files
- assembly status
- mate diagnostics
- warnings
- `warning_severity_summary`
- `release_blockers`
- `diagnostics_refs`
- `assembly_quality_summary`
- `post_mate_validation_status`
- `release_readiness`

`release_packet.json` is generated only when `release_readiness == release_ready`.

`release_packet.json` includes:

- all approval packet fields
- package identity
- `release_classification`
- timestamps
- artifact paths
- `bom_path`
- `step_path`
- `release_decision_basis`

### Manager / QA Validation

- `qa_docs` now validates the loaded manifest and package summary contracts before generating packets.
- `BoardManager` validates both packet existence and packet contents before allowing the task to leave `qa_review`.
- Missing or malformed approval/release packet fields fail the workflow at the QA stage with a clear error.

## Milestone 0.6 Scope

- Local CLI only
- JSON file state store
- Automated `run-task` loop managed by `BoardManager`
- Real worker implementations for `planner`, `checker`, and `qa_docs`
- CAD executor with a local SolidWorks runner interface
- Real CAD output package for:
  - `main_torsion_shaft.sldprt`
  - `clamp_jaw.sldprt`
  - `torsion_machine_assembly.sldasm`
- Handoff logging on every transition
- Filesystem artifact generation for each completed worker stage

## Artifact Contract

### Planner

`board/artifacts/<task_id>/spec.json`

Required fields:
- `task_id`
- `title`
- `user_goal`
- `inferred_design_type`
- `required_inputs`
- `missing_inputs`
- `engineering_inputs`
- `cad_parameters`
- `assumptions`

`cad_parameters` now includes:
- `shaft`
  - `part_name`
  - `shaft_length_mm`
  - `shaft_diameter_mm`
- `clamp_jaw`
  - `part_name`
  - `jaw_length_mm`
  - `jaw_width_mm`
  - `jaw_thickness_mm`
  - `jaw_hole_diameter_mm`
- `assembly`
  - `assembly_name`
  - `mate_strategy`

### Checker

`board/artifacts/<task_id>/check_report.json`

Required fields:
- `status`
- `reasons`
- `checked_at`
- `numeric_results`

### CAD Execution

Required CAD artifacts:
- `board/artifacts/<task_id>/main_torsion_shaft.sldprt`
- `board/artifacts/<task_id>/clamp_jaw.sldprt`
- `board/artifacts/<task_id>/torsion_machine_assembly.sldasm`
- `board/artifacts/<task_id>/cad_manifest.json`

The local runner is implemented in [tools/local_cad_runner.py](C:\Users\Windows 11 Home\Desktop\New folder\tools\local_cad_runner.py).

Backward-compatible command contract kept from milestone 0.5:
- `--output`
- `--length-mm`
- `--diameter-mm`

Additional optional arguments for milestone 0.6:
- `--clamp-output`
- `--assembly-output`
- `--jaw-length-mm`
- `--jaw-width-mm`
- `--jaw-thickness-mm`
- `--jaw-hole-diameter-mm`
- `--mate-strategy`

### Assembly Output Requirements

`torsion_machine_assembly.sldasm` must contain:
- inserted shaft part
- inserted clamp jaw part
- a recorded assembly alignment status

Current implementation target:
- create a real assembly file
- insert both real parts
- keep alignment at the basic level
- record `assembly_status` as one of:
  - `full_basic_mate`
  - `partial_alignment_only`

Milestone 0.6 intentionally allows `partial_alignment_only` when a stable full mate sequence is not yet implemented.

### CAD Manifest Schema

Runner-generated `cad_manifest.json` must contain:
- `runner_name`
- `backend_type`
- `created_at`
- `status`
- `generated_files`
- `shaft_file`
- `clamp_file`
- `assembly_file`
- `parameters_used`
- `assembly_status`
- `mate_attempted`
- `mate_succeeded`
- `mate_count`
- `failed_mate_details`
- `floating_component_hints`
- `floating_components_detected`
- `post_mate_validation_status`
- `release_readiness`
- `release_blockers`
- `warnings`
- `warning_severity_summary`
- `stdout_log`
- `stderr_log`

Additional backward-compatible fields may still appear, for example:
- `output_file`
- `save_results`
- `error_message`

`CadExecutorWorker` validates:
- all three CAD files exist
- manifest required fields exist
- manifest file names match the generated files
- `status == SUCCESS`
- `assembly_status` is valid
- warning severities are valid
- `release_blockers` and `release_readiness` match governance rules
- `parameters_used` matches `spec.json`
- `runner_stdout.log` and `runner_stderr.log` exist

### QA Docs

`board/artifacts/<task_id>/summary.md`

Additional QA artifacts:

- `board/artifacts/<task_id>/approval_packet.json`
- `board/artifacts/<task_id>/release_packet.json` when `release_readiness == release_ready`

Required content:
- task title
- checker status
- safety factor
- generated CAD files
- assembly path
- warning severity summary
- whether any blocking warning exists
- release blockers
- approval/release packet references
- assembly warning when only partial/basic alignment was achieved
- suggested next step

## Environment Prerequisites

- Windows machine with SolidWorks installed
- Python environment where `pywin32` is installed
- A valid SolidWorks part template file (`.prtdot`)
- An assembly template file (`.asmdot`) either:
  - supplied through `SOLIDWORKS_ASSEMBLY_TEMPLATE`, or
  - discoverable in the same template directory as the part template

## Required Env Vars

- `CAD_RUNNER_COMMAND`
  Example: `python tools\local_cad_runner.py`
- `SOLIDWORKS_PART_TEMPLATE`
  Example: `C:\path\to\Part.prtdot`

## Optional Env Vars

- `SOLIDWORKS_ASSEMBLY_TEMPLATE`
  Example: `C:\path\to\Assembly.asmdot`

If `SOLIDWORKS_ASSEMBLY_TEMPLATE` is not set, the runner looks for an `.asmdot` template beside the part template.

## Expected Runtime Behavior

- `BoardManager` keeps the existing workflow and state machine unchanged.
- `cad_execution` only passes when:
  - `main_torsion_shaft.sldprt` exists
  - `clamp_jaw.sldprt` exists
  - `torsion_machine_assembly.sldasm` exists
  - `cad_manifest.json` is valid
- `qa_review` only starts after CAD validation passes.
- `summary.md` reflects the actual generated CAD files, warning severity summary, release blockers, and packet references.
- `approval_packet.json` must always exist before QA completes.
- `release_packet.json` must exist only for release-ready packages.
- The default SolidWorks runner currently prioritizes stable file generation over complex mate automation.

## Post-Mate Verification Model

- `local_cad_runner.py` runs a best-effort post-mate verification pass after the initial mate attempt.
- The runner records:
  - `post_mate_verification_run`
  - `post_mate_validation_status`
  - `floating_components_detected`
  - `floating_component_details`
  - `underconstrained_component_hints`
  - `mate_attempt_summary`
  - `mate_failure_summary`
  - `repair_attempted`
  - `repair_succeeded`
- Diagnostics are best-effort only. The runner does not fabricate solver-level certainty when SolidWorks COM does not expose enough information.

## Retry / Repair Strategy

- The local runner allows one safe repair loop for mating.
- Current repair strategies:
  - reselect reference axes after a rebuild for concentric mate retry
  - retry plane mate with an alternate plane selection when the primary plane pair fails
- Every retry attempt is recorded in `failed_mate_details` and `mate_failure_summary` through:
  - `retry_attempted`
  - `retry_result`
  - `repair_strategy_used`
- If repair does not improve the assembly, the assembly file is still kept when generation succeeded, but release governance stays conservative.

## Warning Severity Model

- Warning objects use this schema:
  - `code`
  - `severity`
  - `message`
  - `source`
  - `related_artifact` optional
- Supported severities:
  - `info`
  - `warning`
  - `blocking_warning`
- `warning_severity_summary` is carried through:
  - `cad_manifest.json`
  - `package_summary.json`
  - `approval_packet.json`
  - `release_packet.json` when present
  - `summary.md`

## Release Governance

- A package is only `release_ready` when all of these are true:
  - `assembly_status == full_basic_mate`
  - `post_mate_validation_status == passed`
  - `floating_components_detected == 0`
  - no `blocking_warning`
  - `release_blockers` is empty
- `partial_alignment_only` is treated as `review_only`.
- `mate_attempt_failed` is treated as `not_release_ready`.
- The runner/executor may emit blockers such as:
  - `BLOCKING_WARNING_PRESENT`
  - `ASSEMBLY_ALIGNMENT_INCOMPLETE`
  - `POST_MATE_VALIDATION_FAILED`
  - `POST_MATE_VALIDATION_WARNING`
  - `FLOATING_COMPONENTS_PRESENT`
  - `MATE_REPAIR_FAILED`

## Packet Contracts

- `approval_packet.json` always exists for `qa_review` output and includes:
  - warning severity summary
  - release blockers
  - assembly quality summary
  - post-mate validation status
  - floating component count/details
  - mate attempt/failure summaries
  - repair attempted/succeeded
- `release_packet.json` is created only when `release_readiness == release_ready`.
- `package_summary.json` mirrors the same diagnostics in a machine-readable form for downstream tools.

## PDF Export Policy

- Milestone 1.2 adds a best-effort PDF review export layer.
- PDF export is optional by default and is not a release blocker unless policy changes in a future milestone.
- The runner/executor records:
  - `pdf_export_attempted`
  - `pdf_export_succeeded`
  - `pdf_files`
  - `pdf_export_status`
  - `pdf_export_warnings`
- Supported `pdf_export_status` values:
  - `full_pdf_package`
  - `partial_pdf_package`
  - `pdf_export_failed`
  - `pdf_export_not_available`
- If PDF export is unavailable, review/release can still proceed as long as native CAD, STEP, BOM, summary, and packets are valid.

## Review Bundle Structure

- The review bundle now centers around `package_summary.json` as a human-friendly and machine-readable index.
- `package_summary.json` includes:
  - `review_bundle_version`
  - `native_cad_files`
  - `neutral_review_files`
  - `pdf_review_files`
  - `packet_files`
  - `engineering_summary`
  - `assembly_quality_summary`
  - `release_governance_summary`
  - `known_limitations`
- `approval_packet.json` and `release_packet.json` reference:
  - `summary.md`
  - `package_summary.json`
  - review files
  - PDF files when present

## Interpreting PDF Limitations

- Missing PDF output should be shown as a limitation, not hidden.
- The package should explicitly state:
  - whether PDF export was attempted
  - whether it succeeded
  - which PDF files exist
  - why PDFs are missing when absent
  - that missing PDFs do not block release by default in milestone 1.2

## BOM Enrichment Policy

- Milestone 1.3 keeps `bom.csv` as the primary BOM artifact, but enriches every row with:
  - `part_name`
  - `file_name`
  - `quantity`
  - `type`
  - `material`
  - `classification`
  - `revision`
  - `source`
  - `generated_by`
  - `notes`
- `material` and `revision` must never be invented. When the current workflow has no authoritative source, they are recorded as `unknown` or `not_available`.
- Missing non-critical metadata does not fail the workflow by itself. Instead, the package records:
  - `bom_summary`
  - `bom_row_count`
  - `bom_fields_present`
  - `bom_quality_notes`
  - `missing_bom_metadata`
- Missing or malformed `bom.csv` is still a hard failure for `cad_execution`.

## PDF Runtime Stabilization Policy

- Milestone 1.3 upgrades PDF export from metadata-only to best-effort runtime attempts when `SOLIDWORKS_ENABLE_PDF_EXPORT` is enabled.
- The runner attempts these review exports when possible:
  - `assembly_review.pdf`
  - `shaft_review.pdf`
  - `clamp_review.pdf`
- The runner never fabricates PDF files. If SolidWorks does not create a file, the package must report that honestly.
- The runner records:
  - `pdf_export_attempted`
  - `pdf_export_succeeded`
  - `pdf_files`
  - `pdf_export_status`
  - `pdf_export_warnings`
  - `pdf_limitations`
  - `pdf_runtime_notes`
- `pdf_export_status` meanings:
  - `full_pdf_package`: all expected review PDFs were created
  - `partial_pdf_package`: only a subset of review PDFs were created
  - `pdf_export_failed`: runtime tried but created no usable PDF output
  - `pdf_export_not_available`: runtime did not attempt export because policy/environment disabled it
- Missing PDFs remain non-blocking by default in milestone 1.3 unless a future policy promotes them to blockers.

## Package Summary Schema v1.3

- `package_summary.json` now acts as the central machine-readable index for:
  - native CAD files
  - neutral review files
  - BOM state
  - PDF state
  - release governance
  - known limitations
- Additional v1.3 fields include:
  - `bom_summary`
  - `bom_row_count`
  - `bom_fields_present`
  - `bom_quality_notes`
  - `missing_bom_metadata`
  - `pdf_export_summary`
  - `pdf_limitations`
  - `pdf_runtime_notes`
  - `pdf_quality_notes`

## Review / Release Interpretation Rules

- Missing or invalid `bom.csv` is a stage failure.
- Missing BOM metadata such as `material` or `revision` is recorded as a quality note and limitation, not an automatic blocker.
- Missing PDF files are warnings/limitations by default, not automatic blockers.
- A package can still be `release_ready` without PDFs when:
  - native CAD files are valid
  - `assembly.step` exists
  - `bom.csv` is valid
  - governance blockers are empty
  - assembly quality remains release-eligible
- `summary.md`, `approval_packet.json`, and `release_packet.json` all carry BOM/PDF references so human reviewers and downstream tools can follow the same package state.

## Smoke Test Instructions

### Health Check

1. Set environment variables:
   `setx CAD_RUNNER_COMMAND "python tools\local_cad_runner.py"`
   `setx SOLIDWORKS_PART_TEMPLATE "C:\path\to\Part.prtdot"`
2. Optionally set:
   `setx SOLIDWORKS_ASSEMBLY_TEMPLATE "C:\path\to\Assembly.asmdot"`
3. Open a new PowerShell session.
4. Run:
   `python tools\local_cad_runner.py health-check`
5. Confirm these checks report `PASS`:
   `pywin32 import`
   `template path configured`
   `assembly template configured`
   `SolidWorks COM attach/create`

### Direct CAD Generation

1. Run:
   `python tools\local_cad_runner.py --output C:\temp\main_torsion_shaft.sldprt --length-mm 120 --diameter-mm 20`
2. Confirm these files exist in `C:\temp`:
   `main_torsion_shaft.sldprt`
   `clamp_jaw.sldprt`
   `torsion_machine_assembly.sldasm`
   `cad_manifest.json`
3. Open `cad_manifest.json` and confirm:
   `status == SUCCESS`
   `assembly_status` is present
   `generated_files` lists all three CAD files

### Runtime Verification Through CLI

1. Run:
   `python -m app.main verify-cad-runtime --output-dir board\artifacts\runtime_verification`
2. Confirm these results in the output:
   `PASS` for env vars
   `PASS` for health-check
   `PASS` for sample CAD generation
   `PASS` for output part exists
   `PASS` for clamp part exists
   `PASS` for assembly exists
   `PASS` for cad_manifest.json valid
3. Confirm the generated files exist:
   `board\artifacts\runtime_verification\main_torsion_shaft.sldprt`
   `board\artifacts\runtime_verification\clamp_jaw.sldprt`
   `board\artifacts\runtime_verification\torsion_machine_assembly.sldasm`
   `board\artifacts\runtime_verification\cad_manifest.json`
4. If any step fails, inspect:
   `board\artifacts\runtime_verification\runner_stdout.log`
   `board\artifacts\runtime_verification\runner_stderr.log`

### Slider-Crank Runtime Verification Through CLI

1. Run:
   `python -m app.main verify-slider-crank-runtime --output-dir board\artifacts\slider_crank_runtime_verification`
2. Confirm these results in the output:
   `PASS` for env vars
   `PASS` for health-check
   `PASS` for sample CAD generation
   `PASS` for crank part exists
   `PASS` for connecting rod exists
   `PASS` for slider block exists
   `PASS` for assembly exists
   `PASS` for STEP export exists
   `PASS` for cad_manifest.json valid
3. Confirm the generated files exist:
   `board\artifacts\slider_crank_runtime_verification\crank_disk.sldprt`
   `board\artifacts\slider_crank_runtime_verification\connecting_rod.sldprt`
   `board\artifacts\slider_crank_runtime_verification\slider_block.sldprt`
   `board\artifacts\slider_crank_runtime_verification\slider_crank_assembly.sldasm`
   `board\artifacts\slider_crank_runtime_verification\assembly.step`
   `board\artifacts\slider_crank_runtime_verification\cad_manifest.json`
4. If any step fails, inspect:
   `board\artifacts\slider_crank_runtime_verification\runner_stdout.log`
   `board\artifacts\slider_crank_runtime_verification\runner_stderr.log`

### Gear-Train Runtime Verification Through CLI

1. Run:
   `python -m app.main verify-gear-train-runtime --output-dir board\artifacts\gear_train_runtime_verification`
2. Confirm these results in the output:
   `PASS` for env vars
   `PASS` for health-check
   `PASS` for sample CAD generation
   `PASS` for driver gear exists
   `PASS` for idler gear exists
   `PASS` for output gear exists
   `PASS` for assembly exists
   `PASS` for STEP export exists
   `PASS` for cad_manifest.json valid
3. Confirm the generated files exist:
   `board\artifacts\gear_train_runtime_verification\driver_gear.sldprt`
   `board\artifacts\gear_train_runtime_verification\idler_gear.sldprt`
   `board\artifacts\gear_train_runtime_verification\output_gear.sldprt`
   `board\artifacts\gear_train_runtime_verification\gear_train_assembly.sldasm`
   `board\artifacts\gear_train_runtime_verification\assembly.step`
   `board\artifacts\gear_train_runtime_verification\cad_manifest.json`
4. If any step fails, inspect:
   `board\artifacts\gear_train_runtime_verification\runner_stdout.log`
   `board\artifacts\gear_train_runtime_verification\runner_stderr.log`

### Combined Slider-Crank + Gear-Train Runtime Verification Through CLI

1. Run:
   `python -m app.main verify-slider-crank-gear-runtime --output-dir board\artifacts\slider_crank_gear_runtime_verification`
2. Confirm these results in the output:
   `PASS` for env vars
   `PASS` for health-check
   `PASS` for sample CAD generation
   `PASS` for crank part exists
   `PASS` for connecting rod exists
   `PASS` for slider block exists
   `PASS` for driver gear exists
   `PASS` for idler gear exists
   `PASS` for output gear exists
   `PASS` for assembly exists
   `PASS` for STEP export exists
   `PASS` for cad_manifest.json valid
3. Confirm the generated files exist:
   `board\artifacts\slider_crank_gear_runtime_verification\crank_disk.sldprt`
   `board\artifacts\slider_crank_gear_runtime_verification\connecting_rod.sldprt`
   `board\artifacts\slider_crank_gear_runtime_verification\slider_block.sldprt`
   `board\artifacts\slider_crank_gear_runtime_verification\driver_gear.sldprt`
   `board\artifacts\slider_crank_gear_runtime_verification\idler_gear.sldprt`
   `board\artifacts\slider_crank_gear_runtime_verification\output_gear.sldprt`
   `board\artifacts\slider_crank_gear_runtime_verification\slider_crank_gear_train_assembly.sldasm`
   `board\artifacts\slider_crank_gear_runtime_verification\assembly.step`
   `board\artifacts\slider_crank_gear_runtime_verification\cad_manifest.json`
4. If any step fails, inspect:
   `board\artifacts\slider_crank_gear_runtime_verification\runner_stdout.log`
   `board\artifacts\slider_crank_gear_runtime_verification\runner_stderr.log`

## Failure Policy

- If `planner_worker` cannot build a valid `spec.json`, the task moves to `failed`.
- If `planner_worker` finds unresolved required inputs, the task moves to `need_clarification`.
- If `checker_worker` returns `FAILED` because inputs are missing, the task moves to `need_clarification`.
- If `checker_worker` returns `FAILED` for another reason, the task goes back to `planning` when `retry_count < 1`.
- If checker failure happens again after one retry, the task moves to `failed`.
- If `cad_executor_worker` cannot validate all three CAD files plus manifest, the task moves to `failed`.
- If `qa_docs_worker` cannot build a valid `approval_packet.json`, `release_packet.json` where required, or `summary.md`, the task moves to `failed`.

## Out of Scope For Now

- Multiple clamp variants
- Advanced assembly mates beyond the current basic alignment level
- Solver-level assembly validation beyond what SolidWorks COM exposes reliably in this runner
