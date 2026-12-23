---
name: docusaurus-deploy
description: Deploy Docusaurus documentation site to Kubernetes
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need a minimal Docusaurus 3 documentation site packaged
with nginx and Kubernetes manifests.

## How to Use

```bash
bash .claude/skills/docusaurus-deploy/scripts/generate.sh my-docs ./generated/my-docs
cd generated/my-docs
npm install
npm run build
python ../../.claude/skills/docusaurus-deploy/scripts/verify.py
```

Arguments for `generate.sh`:

| Argument | Default | Description |
|---|---|---|
| `site-name` | `learnflow-docs` | Lowercase DNS label used for resources and site title |
| `output-dir` | `./generated-docs` | Directory to create |

## Scripts

- `scripts/generate.sh`: Writes a Docusaurus 3 site with starter docs, nginx config, Dockerfile, and `k8s/deployment.yaml`.
- `scripts/verify.py`: Checks pod readiness in the `docs` namespace.

## Expected Output

- Generator success: `OK: Docusaurus site generated at <dir>`
- Verify success: `OK: Docusaurus docs deployed`
- Verify failure: `FAIL: Docs deployment failed: X/Y pods running`

Set `LEARNFLOW_VERIFY_NAMESPACE` to override the namespace checked by the
verifier. All scripts return non-zero on failure and emit ASCII-only output.

## Notes

- The scaffold is generated locally without calling `npx create-docusaurus`, so
  it is deterministic and does not leave stock blog/tutorial boilerplate behind.
- The Dockerfile installs from `package.json` without a lockfile. Commit a
  generated `package-lock.json` and use `npm ci` for reproducible production
  image builds.
- The generated Kubernetes Service is ClusterIP on port 80 in the `docs`
  namespace. Use `kubectl port-forward -n docs svc/<site-name> 8080:80`.
