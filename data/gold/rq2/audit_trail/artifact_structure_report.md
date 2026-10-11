# RQ2 artifact structure organization

Organization date: 2026-10-10. Scope: artifact organization only.

## Strategy and preserved paths

Strategy B from the supplied instructions was selected: retain existing paths and add a logical artifact index. Existing scripts reference the audit, frozen review and READY draft locations; moving those files would break references. No existing file was moved, copied, deleted, overwritten or semantically edited. Historical names and manifest paths are retained as audit evidence, not as naming conventions for new runs.

Before organization, working artifacts occupied these directories, all of which remain unchanged:

```text
data/output/rq2/
  query_audit_b1_20261009/
  b2a_review_20261009/                 # frozen subset, v3 and exclusions
  archive/b2a_v1_v2_20261010/          # complete existing v1/v2 history
  ready_query_requirements/v1/        # five draft/review artifacts
```

After organization, the following paths are added alongside that preserved history:

```text
data/gold/rq2/
  README.md
data/output/rq2/
  artifact_index.json
  artifact_structure_report.md
  query_audit/
  requirement_annotation/
    difficult_queries/
    ready_queries/v1/
    human_review/
  requirement_merge/
  support_annotation/
  evaluation/
```

The new target directories are intentionally empty. `artifact_index.json` resolves logical roles to existing files and records target directories for future runs. In particular, the five existing READY v1 files remain in `ready_query_requirements/v1/`; no duplicate v1 or overwrite was created. Future versions belong in `requirement_annotation/ready_queries/v2/`, etc. Human review rounds use `human_review/v1/`, `v2/`, etc.

Merge previews, validation, manifests and reports belong in `requirement_merge/`, but remain non-canonical until validation passes and human freeze occurs. Support drafts belong in `support_annotation/`; evaluation belongs in `evaluation/` only after both requirements and support Gold are frozen. No files for these phases were generated.

## Publication and review status

- Canonical Gold directory contains documentation only. No canonical `query_requirements.jsonl`, `rq2_exclusions.jsonl`, `unit_support.jsonl` or `manifest.json` is published; corresponding index entries are null.
- Difficult-query v3 history is frozen: 16 approved resolutions and two approved exclusions. This is a subset freeze, not a complete RQ2 Gold release.
- READY annotation has 64 AI-assisted draft records pending human review and five open escalations. Those escalations are not zero-unit queries or automatic exclusions.
- No final eligible population is declared by this organization step.
- Support annotation and evaluation have not started. No retrieval, ranking, metrics or experiment was executed.
- RQ1 and existing RQ2 semantic artifacts remain unchanged.

## Validation

Validation PASS:

- All 103 pre-existing files in `data/output/rq1/`, `data/output/rq2/`, `data/gold/`, `data/queries/` and `data/chunks/` retain their pre-organization SHA-256, including all 24 existing RQ2 files. No original file is missing.
- No frozen artifact was overwritten; all versions, reports and manifests remain byte-identical.
- Every non-null indexed artifact path exists. All four canonical artifact entries are null; none points to a draft.
- Exactly three files were added: the Gold README, the working artifact index and this report. Their names and all newly created directory names avoid the prohibited stage shorthand.
- Gold contains only `README.md`; no premature final or placeholder JSONL was created.
- Draft status remains explicit. Source artifact paths remain available unchanged.
- Target phase directories contain no annotation, support, merge or evaluation data.
- Only filesystem inspection, hashing, directory creation and documentation/index edits were performed. No annotation, escalation resolution, retrieval, ranking, metrics or experiment was executed.

No file copies were made, so copy/source SHA-256 comparison is not applicable. Preservation is checked directly against the original files.

RQ2 ARTIFACT STRUCTURE ORGANIZATION COMPLETE
