# Full-context rerun

[New results](RESULTS.md) · [Original procedure](../README.md) · [Original results](../RESULTS.md)

This extension keeps every first-run output intact. Run from a fresh private subdirectory under the original private experiment directory. Keep the source directory on `PYTHONPATH` as shown below. Use the same Python and [dependencies and model files](../README.md) as the first study. The optional local log reader also needs `zstandard==0.26.0`. The full rerun requires the original cases, generated outputs, aggregate CSV and cost ledger in the parent directory.

### Prepare the paired corpus

1. Keep the original case identifiers, order and sidebar titles. To recover from a local Codex export, `recover.py` expects a private parent `source-index.json` with one object per case containing `case` and `thread`. It reads local user-message and final-answer events only from matching JSONL or Zstandard files. This format is version-specific. If your account uses a different format, supply equivalent screened records instead. Never publish the index or raw export.
2. Review the private scratch file `history-local.json` offline. Make a screened `history.json` keyed by case ID, each value a chronological array of triples `[userText, finalText, status]`. Merge same-turn user messages. Preserve interrupted turns for the owner. Exclude system content and tool output. Remove credential values, names, emails, local paths, URLs, account and device IDs, sensitive personal details, and unrelated container metadata. Handle voice and attachment markers explicitly. Review each case for additional details. The study's account-specific redaction rules remain private. Remove the raw scratch copy after verification.
3. Build a new `cases.json` as in the first study. For each case, `turns` is the last five pairs with nonempty responses and status `completed`, or all such pairs if there are fewer. Do not truncate messages. Include the frozen existing title and a newly written editorial reference. Neither goes into the model generation prompt. Only screened latest pairs and candidate titles are needed for external scoring.
4. Keep the approval scope separate for remote calls. The hosted stages require the owner's permission for the actual text being shared. Never send the expanded earlier history. Check current prices and the existing reservation ledger before a paid rerun.

### Commands

Here `EXP` points at the original `experiments/naming` source directory, `LLAMA_SERVER` at your local llama-server executable, and the three downloaded model assets are in the new private working directory.

```powershell
$env:PYTHONPATH = $env:EXP
$src = Join-Path $env:EXP 'full-five'
python "$src/run.py" orders
python "$src/run.py" extract
python "$src/run.py" local

# After explicit approval, with DEEPSEEK_API_KEY available
$env:REVIEWED_SHA256 = (Get-FileHash -LiteralPath cases.json).Hash
python "$src/run.py" deepseek
# Screen candidate titles before the optional secondary scoring runs
python "$src/run.py" judge
python "$src/run.py" reverse

# Generate once and preserve the key
python "$src/pair.py"
python "$src/render.py"
```

The main analysis expects both pilot scoring outputs and all methods. Keep settings, input and model versions fixed while resuming. If an input changes, start a new directory. The reservation bound uses the first study's published rates, not current account billing. The runner reads the parent ledger before making reservations, so never run paid stages concurrently.

### Review and analysis

Give six fresh reviewers only their respective subdirectory under `j1`, `j2` and `j3` (one reviewer per half). Each numbered text file contains the complete latest pairs. The matching JSON contains anonymous options. Use the [original rubric](../README.md#blinded-evaluation) and have each reviewer return a flat mapping of all option IDs to integer ratings as `scores.json` in their directory. The owner gets only the standalone `review.html` and can expand the local history while rating the new titles. No source mapping is embedded in that page.

```powershell
python "$src/analyze.py"
python "$src/chart.py"
# Optional, for a complete or partial full-context export
python "$src/analyze.py" "path/to/housekeeper-full-ratings.json"
```

Run with assertions enabled. Mapping checks cover case, context, exact candidate strings, coverage and rating ranges. The optional owner comparison validates the ballot, scores only complete chats and requires at least one complete chat. The panel comparison uses the same subset. Only reviewed files under `aggregate/` and `owner-aggregate/` belong in the public tree. Keep the two private directories together so the new key can continue to map votes to both versions.

[Owner results for the partial ballot](OWNER.md)
