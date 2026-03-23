# Co cau tay quay con truot 3 banh rang

## Package classification
- Task ID: task-755699d0
- Release classification: review_only
- Release readiness: review_only

## Engineering status
- Checker status: SAFE
- Safety factor: 32.51548396465436

## CAD artifacts
- Native CAD files: main_torsion_shaft.sldprt, clamp_jaw.sldprt, torsion_machine_assembly.sldasm
- Assembly path: torsion_machine_assembly.sldasm
- File artifacts hien co: assembly.step, assembly_review.pdf, bom.csv, cad_manifest.json, check_report.json, clamp_jaw.SLDPRT, clamp_review.pdf, main_torsion_shaft.SLDPRT, package_summary.json, runner_stderr.log, runner_stdout.log, shaft_review.pdf, spec.json, torsion_machine_assembly.SLDASM

## BOM
- BOM file: bom.csv
- BOM rows: 3
- BOM fields present: part_name, file_name, quantity, type, material, classification, revision, source, generated_by, notes
- Missing BOM metadata: main_torsion_shaft.sldprt missing material, revision; clamp_jaw.sldprt missing material, revision; torsion_machine_assembly.sldasm missing material, revision
- BOM quality notes: Material metadata remains unknown for one or more BOM rows because no authoritative material source is available.; Revision metadata remains unknown for one or more BOM rows because no revision control source is connected yet.

## Review artifacts
- Neutral review files: assembly.step
- Package summary: package_summary.json
- Approval packet: approval_packet.json
- Release packet: not generated because release governance did not classify this package as release_ready.

## PDF artifacts
- PDF export attempted: True
- PDF export succeeded: True
- PDF export status: full_pdf_package
- PDF files: shaft_review.pdf, clamp_review.pdf, assembly_review.pdf
- Missing PDF files: none
- PDF limitations: none
- PDF runtime notes: SolidWorks SaveAs3 reported a non-success return value for shaft review PDF, but the generated PDF file exists.; SolidWorks SaveAs3 reported a non-success return value for clamp review PDF, but the generated PDF file exists.; SolidWorks SaveAs3 reported a non-success return value for assembly review PDF, but the generated PDF file exists.
- PDF quality notes: A full PDF review package is available for operator-facing review.; SolidWorks SaveAs3 returned a non-success value for shaft_review.pdf, but the PDF file exists and was accepted.; SolidWorks SaveAs3 returned a non-success value for clamp_review.pdf, but the PDF file exists and was accepted.; SolidWorks SaveAs3 returned a non-success value for assembly_review.pdf, but the PDF file exists and was accepted.; SolidWorks SaveAs3 reported a non-success return value for shaft review PDF, but the generated PDF file exists.; SolidWorks SaveAs3 reported a non-success return value for clamp review PDF, but the generated PDF file exists.; SolidWorks SaveAs3 reported a non-success return value for assembly review PDF, but the generated PDF file exists.

## Assembly quality
- Assembly status: partial_alignment_only
- Post-mate validation: warning
- Mate attempted: True
- Mate succeeded: False
- Mate count: 1
- Floating components detected: 1
- Repair attempted: True
- Repair succeeded: False

## Warning severity summary
- info=0, warning=30, blocking_warning=0
- Has blocking warning: False
- Warning severity summary: info=0, warning=30, blocking_warning=0
- Co blocking warning: False

## Release blockers
- Danh gia package: review_only.
- Release blockers: ASSEMBLY_ALIGNMENT_INCOMPLETE; POST_MATE_VALIDATION_WARNING; FLOATING_COMPONENTS_PRESENT; MATE_REPAIR_FAILED

## Approval packet / Release packet refs
- Packet files: summary=summary.md, package_summary=package_summary.json, approval_packet=approval_packet.json
- Diagnostics refs: check_report=check_report.json, cad_manifest=cad_manifest.json, runner_stdout_log=runner_stdout.log, runner_stderr_log=runner_stderr.log
- Failed mate details: concentric@selection: Required assembly axes were not selectable.
- Floating component hints: clamp_jaw may remain partially floating because only a subset of mates succeeded.; torsion_machine_assembly may still allow limited component motion during review.
- Floating component details: clamp_jaw: Only a subset of planned mates succeeded.
- Underconstrained hints: clamp_jaw may remain partially floating because only a subset of mates succeeded.; {'component_name': 'torsion_machine_assembly', 'hint': 'Assembly may still allow limited motion during review because only basic alignment was achieved.'}
- Mate attempt summary: attempted=2, succeeded=1, failed=1
- Mate failure summary: concentric retry=selection_failed strategy=reselect_reference_axes_after_rebuild
- CAD warnings: warning:REFERENCE_AXIS_WARNING:Reference axis ShaftMateAxis creation failed: No supported reference-axis creation API was available on the current SolidWorks COM object.; warning:SAVE_RETURN_VALUE_WARNING:SolidWorks SaveAs3 returned a non-success value for main_torsion_shaft.sldprt, but the file exists and was accepted.; warning:REFERENCE_AXIS_WARNING:Reference axis ClampMateAxis creation failed: No supported reference-axis creation API was available on the current SolidWorks COM object.; warning:SAVE_RETURN_VALUE_WARNING:SolidWorks SaveAs3 returned a non-success value for clamp_jaw.sldprt, but the file exists and was accepted.; warning:REFERENCE_AXIS_WARNING:Concentric mate axis selection failed for shaft reference axis: ShaftMateAxis@main_torsion_shaft<1>@torsion_machine_assembly: returned False; warning:REFERENCE_AXIS_WARNING:Concentric mate axis selection failed for clamp reference axis: ClampMateAxis@clamp_jaw<1>@torsion_machine_assembly: returned False; warning:CONCENTRIC_MATE_WARNING:Concentric mate attempt failed because reference axes could not be selected in the assembly.; warning:REFERENCE_AXIS_WARNING:Concentric mate axis selection failed for shaft reference axis: ShaftMateAxis@main_torsion_shaft<1>@torsion_machine_assembly: returned False; warning:REFERENCE_AXIS_WARNING:Concentric mate axis selection failed for clamp reference axis: ClampMateAxis@clamp_jaw<1>@torsion_machine_assembly: returned False; warning:CAD_RUNTIME_WARNING:Front Plane selection failed for shaft component: Front Plane@main_torsion_shaft<1>@torsion_machine_assembly: returned False; warning:CAD_RUNTIME_WARNING:Front Plane selection failed for clamp component: Front Plane@clamp_jaw<1>@torsion_machine_assembly: returned False; warning:SUPPLEMENTAL_MATE_WARNING:Supplemental plane mate could not be attempted because assembly planes were not selectable.; warning:CAD_RUNTIME_WARNING:Right Plane selection failed for shaft component: Right Plane@main_torsion_shaft<1>@torsion_machine_assembly: returned False; warning:CAD_RUNTIME_WARNING:Right Plane selection failed for clamp component: Right Plane@clamp_jaw<1>@torsion_machine_assembly: returned False; warning:CAD_RUNTIME_WARNING:Initial in-memory mate pass did not produce a reliable selection context; runner will attempt a save-and-reopen repair.; warning:SAVE_RETURN_VALUE_WARNING:SolidWorks SaveAs3 returned a non-success value for torsion_machine_assembly.sldasm, but the file exists and was accepted.; warning:REFERENCE_AXIS_WARNING:Concentric mate axis selection failed for shaft reference axis: ShaftMateAxis@main_torsion_shaft<1>@torsion_machine_assembly: returned False; warning:REFERENCE_AXIS_WARNING:Concentric mate axis selection failed for clamp reference axis: ClampMateAxis@clamp_jaw<1>@torsion_machine_assembly: returned False; warning:CONCENTRIC_MATE_WARNING:Concentric mate attempt failed because reference axes could not be selected in the assembly.; warning:REFERENCE_AXIS_WARNING:Concentric mate axis selection failed for shaft reference axis: ShaftMateAxis@main_torsion_shaft<1>@torsion_machine_assembly: returned False; warning:REFERENCE_AXIS_WARNING:Concentric mate axis selection failed for clamp reference axis: ClampMateAxis@clamp_jaw<1>@torsion_machine_assembly: returned False; warning:CAD_RUNTIME_WARNING:Save-and-reopen repair produced assembly status partial_alignment_only with mate_count=1.; warning:SAVE_RETURN_VALUE_WARNING:SolidWorks SaveAs3 returned a non-success value for torsion_machine_assembly.sldasm, but the file exists and was accepted.; warning:SAVE_RETURN_VALUE_WARNING:SolidWorks SaveAs3 returned a non-success value for assembly.step, but the file exists and was accepted.; warning:ASSEMBLY_PARTIAL_ALIGNMENT:Assembly created but only partial alignment was achieved.; warning:FLOATING_COMPONENTS_PRESENT:Assembly diagnostics suggest one or more components may still be floating or under-constrained.; warning:MATE_REPAIR_FAILED:The local runner attempted one safe mate repair strategy but the assembly still did not reach full basic mate quality.; warning:PDF_SAVE_RETURN_WARNING:SolidWorks SaveAs3 returned a non-success value for shaft_review.pdf, but the PDF file exists and was accepted.; warning:PDF_SAVE_RETURN_WARNING:SolidWorks SaveAs3 returned a non-success value for clamp_review.pdf, but the PDF file exists and was accepted.; warning:PDF_SAVE_RETURN_WARNING:SolidWorks SaveAs3 returned a non-success value for assembly_review.pdf, but the PDF file exists and was accepted.
- PDF export warnings: SolidWorks SaveAs3 returned a non-success value for shaft_review.pdf, but the PDF file exists and was accepted.; SolidWorks SaveAs3 returned a non-success value for clamp_review.pdf, but the PDF file exists and was accepted.; SolidWorks SaveAs3 returned a non-success value for assembly_review.pdf, but the PDF file exists and was accepted.

## Known limitations
- Material metadata remains unknown for one or more BOM rows because no authoritative material source is available.
- Revision metadata remains unknown for one or more BOM rows because no revision control source is connected yet.
- Ly do khong sinh release packet: ASSEMBLY_ALIGNMENT_INCOMPLETE; POST_MATE_VALIDATION_WARNING; FLOATING_COMPONENTS_PRESENT; MATE_REPAIR_FAILED

## Recommended next action
- Mark the task as done. Enrich BOM metadata for material/revision before downstream release consumers rely on it. Address release blockers: ASSEMBLY_ALIGNMENT_INCOMPLETE; POST_MATE_VALIDATION_WARNING; FLOATING_COMPONENTS_PRESENT; MATE_REPAIR_FAILED.
