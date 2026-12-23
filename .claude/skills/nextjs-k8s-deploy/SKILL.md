---
name: nextjs-k8s-deploy
description: Deploy Next.js frontend with Monaco Editor to Kubernetes
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need to scaffold a modern Next.js App Router frontend
with a Monaco code editor, a Dockerfile, and Kubernetes manifests.

## How to Use

```bash
bash .claude/skills/nextjs-k8s-deploy/scripts/generate.sh my-frontend ./generated/my-frontend 3000
cd generated/my-frontend
npm install
npm run lint
npm run typecheck
npm run build
python ../../.claude/skills/nextjs-k8s-deploy/scripts/verify.py
```

Arguments for `generate.sh`:

| Argument | Default | Description |
|---|---|---|
| `app-name` | `nextjs-app` | Lowercase DNS label used for Kubernetes resources |
| `output-dir` | `./generated-frontend` | Directory to create |
| `port` | `3000` | Container port (1-65535) |

## Scripts

- `scripts/generate.sh`: Writes a Next.js 16 + React 19 + Monaco app, ESLint/TypeScript config, Dockerfile, and `k8s/deployment.yaml`.
- `scripts/verify.py`: Checks pod readiness in the `frontend` namespace.

## Expected Output

- Generator success: `OK: Next.js frontend generated at <dir>`
- Verify success: `OK: Next.js frontend deployed`
- Verify failure: `FAIL: Frontend deployment failed: X/Y pods running`

Set `LEARNFLOW_VERIFY_NAMESPACE` to override the namespace checked by the
verifier. All scripts return non-zero on failure and emit ASCII-only output.

## Notes

- The generated Dockerfile runs `npm install` because a fresh scaffold has no
  lockfile. Run `npm install` locally and commit `package-lock.json`, then switch
  the Dockerfile to `npm ci` for reproducible production builds.
- The generated Kubernetes Service is ClusterIP on port 80 in the `frontend`
  namespace. Use `kubectl port-forward -n frontend svc/<app-name> 3000:80`.
