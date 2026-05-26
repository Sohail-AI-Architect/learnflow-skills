---
name: nextjs-k8s-deploy
description: Deploy Next.js frontend with Monaco Editor to Kubernetes
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need to deploy a Next.js frontend application (with Monaco Editor support) to a Kubernetes cluster.
This skill is useful for setting up modern React-based frontends with code editing capabilities.

## How to Use

1. Ensure you have `kubectl` configured to connect to your target Kubernetes cluster.
2. The skill will:
   - Generate a Next.js application structure with Monaco Editor integration.
   - Create a Dockerfile for containerization.
   - Generate Kubernetes deployment and service manifests.
3. After generation, run the verification script to check the deployment status.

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
