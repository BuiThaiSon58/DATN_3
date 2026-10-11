# Output layout

Reorganized on 2026-10-09. RQ1a uses Gold candidate provenance; RQ1b uses Extracted candidate provenance and the controlled Gold/Extracted comparisons. Shared frozen retrieval artifacts have one authoritative location.

```text
data/output/
├── rq1/
│   ├── rq1a/
│   │   ├── v1/                         # historical Gold outputs/evaluation
│   │   └── v2/
│   │       ├── hard_filtering_gold.jsonl
│   │       ├── soft_reranking_gold.jsonl
│   │       ├── evaluation/             # metrics, diagnostics, figures
│   │       └── method_evidence/        # Hard Gold / Soft Gold evidence
│   ├── rq1b/
│   │   └── v2/
│   │       ├── hard_filtering_extracted.jsonl
│   │       ├── soft_reranking_extracted.jsonl
│   │       ├── rq1b_run_manifest.json
│   │       ├── evaluation/             # combined Gold/Extracted metrics
│   │       ├── error_analysis/         # post-hoc analysis, tests, figures
│   │       └── method_evidence/        # Hard Extracted / Soft Extracted evidence
│   └── shared/
│       ├── v1/                         # historical pool/lock/audit
│       ├── v2/                         # active frozen BM25 pool/lock
│       ├── audit/                      # historical pool delta reports
│       ├── unique_candidates_for_provenance.jsonl
│       └── method_evidence/            # original cross-method export manifest/README
├── rq2/
│   └── query_audit_b1_20261009/
├── relocation_manifest_20261009.json
└── README.md
```

Every moved RQ1 output is byte-identical. Rankings, scores, parameters, metrics, annotations and frozen lock hashes were not recomputed or changed. RQ2 files retain their locations and bytes. The stale unique-candidate preparation artifact stays a historical artifact, not an active membership source.

## Historical paths and hashes

Frozen manifests and locks preserve their generation-time paths/code/config hashes. Their original path strings are not current filesystem locations. `relocation_manifest_20261009.json` maps every old file path to its new file path and preserves its SHA-256. Use that mapping when validating historical path-keyed manifests. For example, the original shared evidence manifest names four basenames, now found under the corresponding rq1a/rq1b `v2/method_evidence` directories. No manifest was rewritten to pretend it was produced by the reorganized code/config.

New evidence exports use the same split layout beneath the supplied fresh output root:

```powershell
python -B -m src.evaluation.export_method_evidence --output-dir data/output/rq1_evidence_export_new
```

Do not run experiment entry points merely to update a path. Read-only validation and plotting-source loading use:

```powershell
python plot_evaluation.py --evaluation-dir data/output/rq1/rq1a/v2/evaluation
python plot_evaluation.py --error-analysis-dir data/output/rq1/rq1b/v2/error_analysis
```

The plotting commands regenerate figures; reorganization itself did not run them. Future extraction-mode evaluation must explicitly select the RQ1b evaluation directory, as recorded in its historical procedure; default config remains Gold mode.
