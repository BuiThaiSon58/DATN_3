$ErrorActionPreference = 'Stop'
$workspaceRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$outputRoot = [System.IO.Path]::GetFullPath((Join-Path $workspaceRoot 'data/output'))
$moves = @(
    @('data/output/query_candidates.jsonl', 'data/output/rq1/shared/v1/query_candidates.jsonl'),
    @('data/output/query_candidates.lock.json', 'data/output/rq1/shared/v1/query_candidates.lock.json'),
    @('data/output/query_candidates.lock.before_repin_20260911.json', 'data/output/rq1/shared/v1/query_candidates.lock.before_repin_20260911.json'),
    @('data/output/query_candidates.audit.json', 'data/output/rq1/shared/v1/query_candidates.audit.json'),
    @('data/output/query_candidates_v2.jsonl', 'data/output/rq1/shared/v2/query_candidates_v2.jsonl'),
    @('data/output/query_candidates_v2.lock.json', 'data/output/rq1/shared/v2/query_candidates_v2.lock.json'),
    @('data/output/unique_candidates_for_provenance.jsonl', 'data/output/rq1/shared/unique_candidates_for_provenance.jsonl'),
    @('data/output/audit', 'data/output/rq1/shared/audit'),
    @('data/output/hard_filtering_gold.jsonl', 'data/output/rq1/rq1a/v1/hard_filtering_gold.jsonl'),
    @('data/output/soft_reranking_gold.jsonl', 'data/output/rq1/rq1a/v1/soft_reranking_gold.jsonl'),
    @('data/output/evaluation', 'data/output/rq1/rq1a/v1/evaluation'),
    @('data/output/v2/hard_filtering_gold.jsonl', 'data/output/rq1/rq1a/v2/hard_filtering_gold.jsonl'),
    @('data/output/v2/soft_reranking_gold.jsonl', 'data/output/rq1/rq1a/v2/soft_reranking_gold.jsonl'),
    @('data/output/v2/evaluation', 'data/output/rq1/rq1a/v2/evaluation'),
    @('data/output/v2/hard_filtering_extracted.jsonl', 'data/output/rq1/rq1b/v2/hard_filtering_extracted.jsonl'),
    @('data/output/v2/soft_reranking_extracted.jsonl', 'data/output/rq1/rq1b/v2/soft_reranking_extracted.jsonl'),
    @('data/output/v2/evaluation_rq1b', 'data/output/rq1/rq1b/v2/evaluation'),
    @('data/output/v2/error_analysis_rq1b', 'data/output/rq1/rq1b/v2/error_analysis'),
    @('data/output/v2/rq1b_run_manifest.json', 'data/output/rq1/rq1b/v2/rq1b_run_manifest.json'),
    @('data/output/v2/method_evidence/hard_gold_evidence.jsonl', 'data/output/rq1/rq1a/v2/method_evidence/hard_gold_evidence.jsonl'),
    @('data/output/v2/method_evidence/soft_gold_evidence.jsonl', 'data/output/rq1/rq1a/v2/method_evidence/soft_gold_evidence.jsonl'),
    @('data/output/v2/method_evidence/hard_extracted_evidence.jsonl', 'data/output/rq1/rq1b/v2/method_evidence/hard_extracted_evidence.jsonl'),
    @('data/output/v2/method_evidence/soft_extracted_evidence.jsonl', 'data/output/rq1/rq1b/v2/method_evidence/soft_extracted_evidence.jsonl'),
    @('data/output/v2/method_evidence/manifest.json', 'data/output/rq1/shared/method_evidence/manifest.json'),
    @('data/output/v2/method_evidence/README.md', 'data/output/rq1/shared/method_evidence/README.md')
)

# Include dated evidence exports if present; never infer deletion of duplicates.
foreach ($folder in Get-ChildItem -LiteralPath (Join-Path $outputRoot 'v2') -Directory) {
    if ($folder.Name -like 'method_evidence_*') {
        foreach ($file in Get-ChildItem -LiteralPath $folder.FullName -File) {
            $group = if ($file.Name -like '*_gold_evidence.jsonl') { 'rq1a/v2' }
                     elseif ($file.Name -like '*_extracted_evidence.jsonl') { 'rq1b/v2' }
                     else { 'shared' }
            $moves += ,@("data/output/v2/$($folder.Name)/$($file.Name)", "data/output/rq1/$group/$($folder.Name)/$($file.Name)")
        }
    }
}

$migrationPath = Join-Path $outputRoot 'relocation_manifest_20261009.json'
if (Test-Path -LiteralPath $migrationPath) { throw 'Relocation manifest already exists; migration is one-shot.' }
$records = @()
foreach ($move in $moves) {
    $source = [System.IO.Path]::GetFullPath((Join-Path $workspaceRoot $move[0]))
    $target = [System.IO.Path]::GetFullPath((Join-Path $workspaceRoot $move[1]))
    foreach ($path in @($source, $target)) {
        if (-not $path.StartsWith($outputRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Target outside data/output: $path"
        }
    }
    if ((Test-Path -LiteralPath $source) -and (Test-Path -LiteralPath $target)) { throw "Destination already exists: $target" }
    # Allow finishing manifest/empty-directory cleanup after an interrupted move.
    $currentPath = if (Test-Path -LiteralPath $source) { $source } elseif (Test-Path -LiteralPath $target) { $target } else { throw "Missing both source and destination: $source" }
    $sourceItem = Get-Item -LiteralPath $currentPath
    $files = if ($sourceItem.PSIsContainer) { @(Get-ChildItem -LiteralPath $currentPath -Recurse -File) } else { @($sourceItem) }
    foreach ($file in $files) {
        $suffix = $file.FullName.Substring($currentPath.Length).Replace('\', '/')
        $oldRelative = $move[0] + $suffix
        $newRelative = $move[1] + $suffix
        $records += [pscustomobject]@{ old_path = $oldRelative; new_path = $newRelative; sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName).Hash.ToLowerInvariant() }
    }
}
$rq2Files = @(Get-ChildItem -LiteralPath (Join-Path $outputRoot 'rq2') -Recurse -File)
$rq2Before = @{}
foreach ($file in $rq2Files) { $rq2Before[$file.FullName] = (Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName).Hash }
foreach ($move in $moves) {
    $source = Join-Path $workspaceRoot $move[0]
    $target = Join-Path $workspaceRoot $move[1]
    if (Test-Path -LiteralPath $source) {
        New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
        Move-Item -LiteralPath $source -Destination $target
    }
}
foreach ($record in $records) {
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $workspaceRoot $record.new_path)).Hash.ToLowerInvariant()
    if ($hash -ne $record.sha256) { throw "Relocation hash mismatch: $($record.new_path)" }
}
foreach ($file in $rq2Files) {
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName).Hash -ne $rq2Before[$file.FullName]) { throw 'RQ2 content changed' }
}
# Remove only explicitly named, verified empty old directories.
foreach ($oldDirectory in @('data/output/v2/method_evidence') + @((Get-ChildItem -LiteralPath (Join-Path $outputRoot 'v2') -Directory).FullName) + @('data/output/v2')) {
    if ([string]::IsNullOrWhiteSpace($oldDirectory)) { continue }
    $emptyPath = if ([System.IO.Path]::IsPathRooted($oldDirectory)) { [System.IO.Path]::GetFullPath($oldDirectory) } else { [System.IO.Path]::GetFullPath((Join-Path $workspaceRoot $oldDirectory)) }
    if (-not $emptyPath.StartsWith($outputRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)) { throw 'Unexpected cleanup path' }
    if ((Test-Path -LiteralPath $emptyPath) -and -not @(Get-ChildItem -LiteralPath $emptyPath -Force).Count) {
        Remove-Item -LiteralPath $emptyPath
    }
}
$manifest = [ordered]@{
    migration = 'rq1_rq1a_rq1b_output_layout'; date = '2026-10-09'; file_count = $records.Count
    files = $records; all_moved_file_hashes_preserved = $true; rq2_unchanged = $true
    historical_manifest_paths = 'Original manifests and locks are byte-identical; resolve old paths via this mapping.'
}
[System.IO.File]::WriteAllText($migrationPath, ($manifest | ConvertTo-Json -Depth 6) + "`n", [System.Text.UTF8Encoding]::new($false))
Write-Output "Moved and hash-verified $($records.Count) files. RQ2 unchanged."
