# RQ2 audit trail — not canonical Gold

On 2026-10-11, all 34 files and existing subdirectories from `data/output/rq2/` were moved here at the user's explicit request. The output directory was retained and is empty. No historical artifact was deleted or semantically edited. Every moved file retains its SHA-256. The three frozen canonical data/manifest files, RQ1 artifacts and canonical query/Gold/chunk inputs are unchanged.

This directory contains historical drafts, reviews, exclusions, manifests, reports and intermediate versions. **Nothing here becomes experimental Gold merely by being inside `data/gold/rq2/`.** Read the canonical files by exact path in the parent directory; do not recursively load this archive as Gold.

Use [current_artifact_index.json](current_artifact_index.json) for current locations and [relocation_manifest.json](relocation_manifest.json) for every old-to-current file mapping and SHA-256. The relocated `artifact_index.json` is a byte-identical historical snapshot, not the current path index.

Historical manifests, reports, canonical approval provenance and generator scripts deliberately retain their original paths/hashes. Resolve an old `data/output/rq2/...` path through the relocation manifest; do not rewrite frozen artifacts to change those paths. Old draft/escalation statuses are historical and do not override final human approval in the parent canonical Gold.

Existing directory names were retained for audit fidelity; no new annotation versions were generated. The move is recoverable by reversing the manifest mappings after checking for destination collisions. Source PDFs and all annotation semantics are untouched.

Support annotation and RQ2 evaluation have not started. No retrieval, ranking, metrics, support mapping or experiment ran during this relocation. Future work must be separately authorized and use the frozen canonical requirements/exclusions, not the drafts in this archive.
