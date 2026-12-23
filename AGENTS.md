# AGENTS.md

Operating guide for AI coding agents working in this repository.

## Purpose

This repository provides five reusable cloud-native skills in `.claude/skills/`
and a working reference platform in `examples/learnflow-platform/`. Skills
follow the MCP Code Execution Pattern: run local scripts that perform the work
and return a single concise, ASCII-only status line.

## Canonical layout

- `.claude/skills/` is the only skill tree. Never add a second duplicate tree or
  commit generated agent output into the repository.
- Each skill has `SKILL.md` with YAML frontmatter (`name`, `description`) and
  one or two scripts under `scripts/`. Keep documentation and script behavior
  in sync.
- `examples/learnflow-platform/` is the reference app. `k8s/` holds the
  consolidated manifests; `docs/` holds the static documentation site.
- `tests/` holds the pytest suite. `scripts/ci_hygiene.py` is the repository
  hygiene gate.

## Commands

Run these before proposing a commit:

```bash
python scripts/ci_hygiene.py
find .claude/skills scripts -name '*.sh' -print0 | xargs -0 -n1 bash -n
pytest -q
cd examples/learnflow-platform/frontend && npm ci && npm run lint && npm run typecheck && npm run build
```

On Windows, use Git Bash for the `find` command or run `bash -n` against each
`.sh` file. Python tests work on Windows and Linux.

## Skill authoring rules

- Shell scripts start with `#!/usr/bin/env bash` and `set -euo pipefail`.
- Python scripts use `from __future__ import annotations`, explicit exception
  handling at the CLI boundary, and exit non-zero on every failure path.
- Status output is ASCII-only and starts with `OK:` or `FAIL:`. Do not print
  raw Helm, kubectl, npm, or Python tracebacks to stdout.
- Validate user arguments before writing files or calling external tools.
  Names are lowercase DNS labels; ports are integers from 1 to 65535.
- Never embed fallback passwords or credentials. Require secrets from the
  environment or Kubernetes Secrets.
- Kubernetes verifiers inspect `kubectl get pods -n <namespace> -o json` and
  require every pod to be `Running` with all containers ready. Keep
  `LEARNFLOW_VERIFY_NAMESPACE` as the namespace override.
- Generator templates use `__PLACEHOLDER__` tokens and must not leave any
  placeholder or broken shell fragment (such as `2>/dev/null || true`) in
  generated files.

## Example app rules

- The browser calls only `/api/learning-path`. The route handler in
  `frontend/src/app/api/learning-path/route.ts` reads `TRIAGE_AGENT_URL` and
  `CONCEPTS_AGENT_URL` on the server with a timeout. Do not expose agent URLs
  through `NEXT_PUBLIC_*` variables.
- Agent names and ports in `k8s/` must match the code: triage 8000, concepts
  8001, code review 8002, debug 8003, frontend 3000.
- Keep Kafka bootstrap `kafka:9092`, PostgreSQL host `postgres` port `5432`,
  and the topics `learning.events`, `code.submissions`, and `struggle.alerts`
  aligned across manifests, docs, and tests.
- Secrets come from the `learnflow-secrets` Secret (`POSTGRES_PASSWORD` key).
  Never add a literal password to a manifest, script, test fixture, or doc.
- Tests mock kubectl, Helm, Kafka, and PostgreSQL. Do not require a live
  cluster, broker, or database in CI.
- Frontend dependencies are pinned and `package-lock.json` is committed. Keep
  `npm ci` working and do not add lockfiles to `.gitignore`.

## Security hygiene

- Never commit tokens, API keys, private keys, or real passwords. Placeholder
  values in `.env.example` and tests are allowed.
- Earlier Git history contains a demo database password. Treat it as
  compromised and never reuse it. Never rewrite history or force-push as part
  of cleanup.
- `scripts/ci_hygiene.py` must stay green. It scans every text file for UTF-8
  without BOM, LF line endings, merge markers, secret patterns, hardcoded
  password assignments, required files, exactly five skills, and deprecated
  paths.

## CI contract

`.github/workflows/ci.yml` defines three required jobs:

1. **Repository hygiene** - runs `python scripts/ci_hygiene.py`.
2. **Skills tests & shell checks** - runs `bash -n` on every shell script and
   `pytest -q`.
3. **Example app checks** - runs `npm ci`, `npm run lint`, `npm run typecheck`,
   and `npm run build` in `examples/learnflow-platform/frontend`.

Changes are not complete until all three jobs pass on the pushed commit.
