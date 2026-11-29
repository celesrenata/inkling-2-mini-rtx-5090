# inkling2-agentic: agentic evaluation harness skeleton (P5-2)

Stdlib-only Python (3.9+). Runs a tool-calling agent against a task in a
disposable git worktree and scores it with deterministic validators. There is
no LLM judge anywhere in scoring.

## Files
- `harness.py`: workspace, tools, agent loop, validators, accounting, CLI.
- `selftest.py`: scripted stub model over a local HTTP server, local throwaway repo.
- `candidate_tasks.json`: 14 candidate tasks from real repos. **None have been run.**

## Run
**Warning:** `--sandbox none` lets the model-driven `run_cmd` (and spec `setup_cmds`) execute arbitrary shell on the host with your privileges. The CLI default is `docker`; use `none` only for trusted local tests. Docker runs as root in the container and may leave root-owned files in the worktree (untested).
    python3 tools/inkling2-agentic/selftest.py          # Mac, CPU only, no network
    python3 tools/inkling2-agentic/harness.py task.json --endpoint http://HOST:PORT/v1 --model NAME --out result.json

`task.json` may also be the `candidate_tasks.json` bundle; filter with `--task ID` (repeatable), e.g.
`harness.py tools/inkling2-agentic/candidate_tasks.json --task click-understand-parser ...`.
The default `--sandbox docker` runs every tool and validator command inside
`docker run` (default image `python:3.12-slim`; **untested** here). Default is a
detached `git worktree` per task, removed afterwards (`--keep` to retain).

## Task spec (JSON)
`id`, `type`, `repo{url, commit, license}`, `instruction`, `setup_cmds[]`,
`limits{max_turns, max_tokens_per_turn, cmd_timeout}`, `validators[]`.
Task types: understand_repo, multi_file_feature, failing_test_diagnosis,
bug_fix, refactor, api_update, config_problem, spec_following, self_correction.

Validator kinds:
- `tests`, `build`, `static`, `regression`: run `cmd`, pass on `expect_exit` (default 0), optional `must_match` regex on output.
- `diff_check`: unintended-modification check. Every changed or new file (bytecode, `.venv/` and `*.egg-info` ignored) must match `allowed` globs, none may match `forbidden`, count <= `max_files`.
- `adherence`: `must_change` paths, `file_must_contain` / `file_must_not_contain` regexes.

A task is **validated** only if the agent finished on its own and every validator passed.

## Accounting (per task, plus summary)
input/output tokens (from the endpoint's `usage`), tool calls attempted /
executed / invalid (unknown tool or bad arguments), HTTP retries, per-turn
prompt tokens (`context_growth`), completion (agent stopped calling tools before
`max_turns`), elapsed seconds, `gpu_busy_s`, energy, validated tasks per GPU-hour.

Caveats, stated plainly:
- `gpu_busy_s` is the summed wall-clock of chat requests. It is an occupancy proxy for a dedicated endpoint, not measured GPU utilisation. Shared endpoints will over-count.
- Energy is `null` unless `INKLING_ENERGY_CMD` is set to a command printing cumulative joules; the harness reports the before/after delta. No hook is shipped.
- If the endpoint omits `usage`, token counts are 0, not estimated.

## Selftest
Three scripted runs against a one-bug repo: a good fix (validated, with 2
deliberately invalid tool calls counted), a no-op (fails tests), and a fix that
also edits README.md (caught by `diff_check`). Exits nonzero on any failure.

## Candidate tasks: provenance and status
Pins are release tags resolved to commit SHAs with `git ls-remote` against
github.com, and the license text was read from raw.githubusercontent.com at
that SHA (SPDX names are mine from reading the header). tqdm was dropped:
no standard LICENSE file at the root path I tried. Everything else is **not
verified**: validator commands, injected faults, held-out tests, answer keys and
the existence of the described defects at those commits. Each task needs a
baseline (validators fail before, pass after a reference solution) before use.
