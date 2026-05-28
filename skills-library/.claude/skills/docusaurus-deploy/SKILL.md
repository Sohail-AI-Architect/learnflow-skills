---
name: docusaurus-deploy
description: Deploy Docusaurus documentation site to Kubernetes
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need to deploy a Docusaurus documentation site to a Kubernetes cluster.
This skill is useful for setting up documentation portals for projects, APIs, or internal knowledge bases.

## How to Use

1. Run the generation script to scaffold the Docusaurus site:
   ```bash
   bash .claude/skills/docusaurus-deploy/scripts/generate.sh
   ```
2. Run the verification script to check the deployment status:
   ```bash
   python .claude/skills/docusaurus-deploy/scripts/verify.py
   ```

## Scripts

- `scripts/generate.sh`: Scaffolds Docusaurus site with Dockerfile and K8s manifests.
- `scripts/verify.py`: Verifies the deployment by checking pod status in the `docs` namespace.

## Expected Output

The verification script will print a minimal success or failure message:
- Success: "✓ Docusaurus docs deployed"
- Failure: "✗ Docs deployment failed: X/Y pods running"

## Notes

- Generated site includes sample documentation structure.
- Default namespace is `docs`.
- Served via nginx for optimal static content delivery.
