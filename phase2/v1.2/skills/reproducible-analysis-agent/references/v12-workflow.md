# A bounded analysis chain with code-aware checkpoints and useful partial delivery

Turn the actual request into input inventory, analysis plan and a small DAG: read/clean, analyze, plot, explain, package. Each stage declares its executable command, source inputs, imported `code_files`, required outputs, predecessors and timeout. Use argv lists, actual mounted helper paths and the original data dictionary; never guess a database field or service endpoint.

The runner hashes actual scripts invoked in the command and declared imported code, as well as inputs, predecessor signatures/output hashes and explicit environment. A code edit therefore invalidates a stale checkpoint even when the data bytes are unchanged. A cached success requires actual nonempty outputs matching the recorded hashes. Cache-miss commands must regenerate declared outputs. A nonzero/partial statistics stage cannot silently pass to a dependent plot.

Save the first useful main result early, not only a plan. On failure, retain completed files, exact stdout/stderr, failed stage and recovery action; do not relabel the entire chain successful or repeatedly retry external services. Re-run only affected stages after a specific correction. Complete actual cleaned data, analyses, figures and readable interpretation requested by the case, then reconcile the current artifact inventory and original result contract. The runner is an execution aid, not a substitute for checking statistical design or source meaning.

```sh
python3 /skills/weekly-skill/scripts/pipeline_tools.py --plan /app/work/reviewed-plan.json --workdir /app/work/analysis
```
