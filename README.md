# LearnFlow Skills

[![CI](https://github.com/Sohail-AI-Architect/learnflow-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/Sohail-AI-Architect/learnflow-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Agent-ready skills for building and deploying cloud-native learning platforms on
Kubernetes. Five focused skills in `.claude/skills/` follow the **MCP Code
Execution Pattern**: the agent runs a small local script, and the script returns
one short `OK:` or `FAIL:` status line instead of flooding the context window
with raw tool output.

The repository also ships a working reference platform in
[`examples/learnflow-platform/`](examples/learnflow-platform/README.md) that
uses all five skills: a Next.js frontend with a server-side API proxy, four
FastAPI agents, Kafka, PostgreSQL, and static documentation.

## What to try

Start with the skill index and inspect a reference example before trying a deployment. Local checks cover the repository without requiring a live cluster.

[Inspect CI runs](https://github.com/Sohail-AI-Architect/learnflow-skills/actions)

## Available skills

| Skill | What it does | Scripts |
|---|---|---|
| `kafka-k8s-setup` | Installs a single-node Apache Kafka broker in KRaft mode with the Bitnami Helm chart | `deploy.sh`, `verify.py` |
| `postgres-k8s-setup` | Installs PostgreSQL with Helm and a required `POSTGRES_PASSWORD`; no fallback credentials | `deploy.sh`, `verify.py` |
| `fastapi-dapr-agent` | Scaffolds a FastAPI microservice with Dapr endpoints, probes, hardened manifests, and a clean Dockerfile | `generate.sh`, `verify.py` |
| `nextjs-k8s-deploy` | Scaffolds a Next.js 16 + React 19 + Monaco Editor frontend with ESLint, TypeScript, and Kubernetes manifests | `generate.sh`, `verify.py` |
| `docusaurus-deploy` | Scaffolds a minimal Docusaurus 3 docs site with unprivileged nginx and Kubernetes manifests | `generate.sh`, `verify.py` |

Every skill has a `SKILL.md` with its exact arguments and expected output. The
Kafka skill also includes `REFERENCE.md` with chart values and a smoke test.

## Why the MCP Code Execution Pattern?

- **Small context footprint.** Scripts print concise, ASCII-only results; raw
  Helm, `kubectl`, or npm output stays out of the agent's context.
- **Reliable failure signals.** Scripts fail loudly with a non-zero exit code
  and a `FAIL:` line instead of reporting success after a partial failure.
- **Safer defaults.** No passwords are embedded in scripts or manifests.
  Kubernetes verifiers parse pod JSON and require every container to be ready.
- **Tested end to end.** Generators, verifiers, deploy scripts, and all four
  example agents are covered by `pytest` with mocked Kubernetes, Helm, Kafka,
  and PostgreSQL.

## Repository layout

```text
.
|-- .claude/skills/                 canonical source of truth for all five skills
|   |-- kafka-k8s-setup/
|   |-- postgres-k8s-setup/
|   |-- fastapi-dapr-agent/
|   |-- nextjs-k8s-deploy/
|   `-- docusaurus-deploy/
|-- .github/workflows/ci.yml        three CI jobs: hygiene, tests, example app
|-- examples/learnflow-platform/    reference app, k8s manifests, static docs
|-- scripts/ci_hygiene.py           repository and secret hygiene gate
|-- tests/                          pytest suite for skills and agents
|-- AGENTS.md                       operating guide for AI coding agents
|-- CONTRIBUTING.md
|-- SECURITY.md
`-- requirements-dev.txt
```

## Quick start

Use the skills from the repository root with Claude Code, Goose, or any agent
that can run shell commands.

### Deploy Kafka

```bash
bash .claude/skills/kafka-k8s-setup/scripts/deploy.sh
python .claude/skills/kafka-k8s-setup/scripts/verify.py
```

`deploy.sh` installs Bitnami Kafka chart `30.0.0` in namespace `kafka` with
KRaft enabled and waits for the rollout. In-cluster clients connect to
`kafka:9092`.

### Deploy PostgreSQL

```bash
export POSTGRES_PASSWORD="$(python -c 'import secrets; print(secrets.token_urlsafe(24))')"
bash .claude/skills/postgres-k8s-setup/scripts/deploy.sh
python .claude/skills/postgres-k8s-setup/scripts/verify.py
```

`POSTGRES_PASSWORD` is required. Store it in a secret manager or Kubernetes
Secret; never commit it. The script installs chart `18.12.34` in namespace
`postgres`; in-cluster clients connect to `postgres-postgresql:5432`.

### Scaffold a FastAPI + Dapr agent

```bash
bash .claude/skills/fastapi-dapr-agent/scripts/generate.sh my-agent ./generated/my-agent 8000
python .claude/skills/fastapi-dapr-agent/scripts/verify.py ./generated/my-agent
```

### Scaffold a Next.js frontend

```bash
bash .claude/skills/nextjs-k8s-deploy/scripts/generate.sh my-frontend ./generated/my-frontend 3000
cd generated/my-frontend
npm install
npm run lint && npm run typecheck && npm run build
```

Commit the `package-lock.json` created by `npm install`, then switch the
generated Dockerfile from `npm install` to `npm ci` for reproducible images.

### Scaffold a Docusaurus docs site

```bash
bash .claude/skills/docusaurus-deploy/scripts/generate.sh my-docs ./generated/my-docs
cd generated/my-docs
npm install
npm run build
```

More examples and environment overrides live in each skill's `SKILL.md` and in
the [skills overview](.claude/skills/README.md).

## Reference example

[`examples/learnflow-platform/`](examples/learnflow-platform/README.md) shows
the skills working together:

- Next.js 16 frontend with Tailwind CSS 4, TypeScript, ESLint 10, and a
  server-side `POST /api/learning-path` proxy. Agent URLs come from runtime
  `TRIAGE_AGENT_URL` and `CONCEPTS_AGENT_URL` variables and are never exposed
  to the browser.
- Four FastAPI services: triage (8000), concepts (8001), code review (8002),
  and debug (8003), each with a `/health` endpoint and best-effort Kafka
  publishing.
- Consolidated Kubernetes manifests in one `learnflow` namespace with Helm-free
  Kafka (KRaft), PostgreSQL, Secret references, PVCs, probes, resource limits,
  and non-root security contexts.
- Static documentation site served by unprivileged nginx in the `docs`
  namespace.
- `.env.example` templates and a sanitized `E2E_TEST_REPORT.md` checklist.

## Local checks and CI

Install the Python development dependencies (including all four agent
dependency sets) once:

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

Run the same checks that CI runs:

```bash
# Job 1: repository hygiene
python scripts/ci_hygiene.py

# Job 2: shell syntax and Python tests
find .claude/skills scripts -name '*.sh' -print0 | xargs -0 -n1 bash -n
pytest -q

# Job 3: example frontend
cd examples/learnflow-platform/frontend
npm ci
npm run lint
npm run typecheck
npm run build
```

The [CI workflow](.github/workflows/ci.yml) runs three jobs on every push and
pull request: **Repository hygiene**, **Skills tests & shell checks**, and
**Example app checks**.

## Security

- No credentials, tokens, or private keys are stored in the current tree.
- A plaintext demo PostgreSQL password appeared in earlier revisions of this
  repository. It was removed from the current tree, but it remains in Git
  history and must be treated as compromised. Never reuse it; see
  [SECURITY.md](SECURITY.md).
- `scripts/ci_hygiene.py` fails the build on detected secrets, hardcoded
  password assignments, BOM/CRLF files, merge markers, or deprecated paths.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, skill authoring
rules, and pull request expectations. AI coding agents should read
[AGENTS.md](AGENTS.md) first.

## License

[MIT](LICENSE)
