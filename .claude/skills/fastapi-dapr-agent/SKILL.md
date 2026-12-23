---
name: fastapi-dapr-agent
description: Generate a FastAPI microservice with Dapr sidecar integration
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need to scaffold a FastAPI microservice that is ready
for Dapr service invocation, pub/sub, and state management on Kubernetes.

## How to Use

```bash
bash .claude/skills/fastapi-dapr-agent/scripts/generate.sh my-agent ./generated/my-agent 8000
python .claude/skills/fastapi-dapr-agent/scripts/verify.py ./generated/my-agent
```

Arguments for `generate.sh`:

| Argument | Default | Description |
|---|---|---|
| `agent-name` | `fastapi-agent` | Lowercase DNS label used for Kubernetes resources |
| `output-dir` | `./generated-agent` | Directory to create; must be safe to overwrite target files |
| `port` | `8000` | Container and Service port (1-65535) |

## Scripts

- `scripts/generate.sh`: Writes `main.py`, `requirements.txt`, `Dockerfile`, `deployment.yaml`, and `README.md`.
- `scripts/verify.py`: Checks that all generated files exist; pass the same output directory.

## Expected Output

- Success: `OK: FastAPI Dapr agent generated successfully`
- Failure: `FAIL: Generation failed: missing X files: ...`

Both scripts return a non-zero exit code on failure and emit ASCII-only output.

## Notes

- The generated app exposes `/health`, `/dapr/subscribe`, `/messages`,
  `/invoke/{target}/{method}`, and `/state/{key}` endpoints.
- The Deployment includes Dapr annotations, probes, resource limits, and
  non-root container settings. Dapr itself must be installed in the cluster
  before applying the manifest.
- Generated output directories are ignored by this repository; do not commit
  scaffolded artifacts unless you intend to keep them as an example.
