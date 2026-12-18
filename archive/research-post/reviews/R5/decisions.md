# Review R5 (repo, fix mode, post = draft): gaps and decisions

Lenses: reproduce (fresh clone), provenance + code, publish (subagents, 2026-12-18). Skeptic step:
each gap checked by hand against the files before acting.

| id | lens | sev | gap | verdict | action |
|---|---|---|---|---|---|
| R5-1 | reproduce | high | README test command uses `-n 2`, no pytest-xdist | confirmed | command now `pytest -q` |
| R5-2 | reproduce | high | run_all.sh calls the author's `~/.local/bin/heavy` | confirmed | optional `HEAVY` wrapper; README says how to cap memory |
| R5-3 | reproduce | medium | docs/known_issues.md was the template stub | confirmed | six real issues with workarounds |
| R5-4 | reproduce | low | pull_kma.sh always reads ~/.secrets; pyproject template description | confirmed | guarded; description written |
| R5-5 | publish | high | raw WAMIS/HRFCO API responses and KMA spec copies committed (results/probe/access/) | confirmed | removed from the tree; still in history: a history rewrite before going public is the owner's call (Gate B) |
| R5-6 | publish | medium | home path in two committed logs | confirmed | stripped in the tree; in history (66dde5b) |
| R5-7 | publish | medium | e0c_seoul_map.json holds one hour of 74 KMA gauge values | confirmed, kept | KOGL type 1 allows it with attribution; results.md now says so |
| R5-8 | publish | low | local paths in journal/phase | deferred | trim archives the state files |
| R5-9 | code | medium | summary.py crashes on a failed E0b/E4 record | confirmed | skip failed records; new test runs summary.main on crash files |
| R5-10 | provenance | medium | all raws carry -dirty SHAs; E0c/E2b/E7 run by hand; E3 overwritten | confirmed (reviewer reran from HEAD: bit-identical) | Provenance bullet in results.md Setup |
| R5-11 | code | medium | plots.py tied to one run, fixed captions | partly | RUN_TAG env var; captions describe the post's run (said in a comment); not generalised |
| R5-12 | code | medium | tests do not run the pipeline end to end | partly | crash-record test added; product_at test not added (low risk: E0 checks the hour convention on real data) |
| R5-13 | provenance | low | "2.1 s" in the post has no record; totals ratio unstated | confirmed | scripts/post_snippet.py + results/probe/post_snippet.txt (four timings 2.1-9.5 s); post now says "2 to 10 s over four runs"; results.md E5 states 0.73 and 1.08 |
| R5-14 | code | low | era5.py docstring names the heavy tool; p90_to_p10 column can fail to bracket | confirmed | docstring fixed; column explained in results.md |
