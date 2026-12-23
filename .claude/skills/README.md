# LearnFlow Skills

Five reusable skills for AI coding agents that scaffold and deploy cloud-native
applications on Kubernetes. Each skill follows the **MCP Code Execution
Pattern**: the agent runs a local script that performs the heavy lifting and
returns a short, machine-readable status line instead of flooding the context
window with raw command output.

## Available Skills

| Skill | What it does | Scripts |
|---|---|---|
| `kafka-k8s-setup` | Deploys single-node Apache Kafka in KRaft mode with Helm | `deploy.sh`, `verify.py` |
| `postgres-k8s-setup` | Deploys PostgreSQL with Helm using a required password | `deploy.sh`, `verify.py` |
| `fastapi-dapr-agent` | Scaffolds a FastAPI + Dapr microservice with hardened K8s manifests | `generate.sh`, `verify.py` |
| `nextjs-k8s-deploy` | Scaffolds a Next.js + Monaco frontend with K8s manifests | `generate.sh`, `verify.py` |
| `docusaurus-deploy` | Scaffolds a Docusaurus 3 docs site with nginx and K8s manifests | `generate.sh`, `verify.py` |

## Conventions

- Every script uses `set -euo pipefail` (shell) or explicit exception handling
  (Python) and exits non-zero on failure.
- Output is ASCII-only and starts with `OK:` or `FAIL:` for easy parsing.
- Scripts never contain fallback credentials. Secrets come from environment
  variables, Kubernetes Secrets, or a secret manager.
- Deployment verifiers read Kubernetes pod JSON and require every pod to be
  `Running` with every container `ready`.
- `LEARNFLOW_VERIFY_NAMESPACE` overrides the namespace checked by verifiers.

See each skill's `SKILL.md` for arguments and examples, and the repository root
`README.md` for the full catalog, quick start, and architecture overview.
