---
name: docusaurus-deploy
description: Deploy Docusaurus documentation site to Kubernetes
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need to deploy a Docusaurus documentation site to a Kubernetes cluster.
This skill is useful for setting up documentation portals for projects, APIs, or internal knowledge bases.

## How to Use

1. Ensure you have `kubectl` configured to connect to your target Kubernetes cluster.
2. The skill will:
   - Generate a Docusaurus site structure with sample documentation.
   - Create a Dockerfile for static site serving with nginx.
   - Generate Kubernetes deployment and service manifests.
3. After generation, run the verification script to check the deployment status.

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
