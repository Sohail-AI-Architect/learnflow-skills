---
name: nextjs-k8s-deploy
description: Deploy Next.js frontend with Monaco Editor to Kubernetes
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need to deploy a Next.js frontend application (with Monaco Editor support) to a Kubernetes cluster.
This skill is useful for setting up modern React-based frontends with code editing capabilities.

## How to Use

1. Run the generation script to scaffold the Next.js app:
   ```bash
   bash .claude/skills/nextjs-k8s-deploy/scripts/generate.sh
   ```
2. Run the verification script to check the deployment status:
   ```bash
   python .claude/skills/nextjs-k8s-deploy/scripts/verify.py
   ```

## Scripts

- `scripts/generate.sh`: Scaffolds Next.js app with Dockerfile and K8s manifests.
- `scripts/verify.py`: Verifies the deployment by checking pod status in the `frontend` namespace.

## Expected Output

The verification script will print a minimal success or failure message:
- Success: "✓ Next.js frontend deployed"
- Failure: "✗ Frontend deployment failed: X/Y pods running"

## Notes

- Generated app includes Monaco Editor for code editing features.
- Default namespace is `frontend`.
- Service is exposed as ClusterIP (use Ingress or LoadBalancer for external access).
