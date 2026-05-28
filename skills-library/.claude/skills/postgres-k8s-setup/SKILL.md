---
name: postgres-k8s-setup
description: Deploy PostgreSQL on Kubernetes via Helm
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need to deploy PostgreSQL on a Kubernetes cluster using the Bitnami Helm chart.
This skill is useful for setting up a PostgreSQL database for development, testing, or production environments.

## How to Use

1. Ensure you have `kubectl` and `helm` installed and configured to connect to your target Kubernetes cluster.
2. Run the deployment script:
   ```bash
   bash .claude/skills/postgres-k8s-setup/scripts/deploy.sh
   ```
3. After deployment, run the verification script:
   ```bash
   python .claude/skills/postgres-k8s-setup/scripts/verify.py
   ```

## Scripts

- `scripts/deploy.sh`: Deploys PostgreSQL using Helm.
- `scripts/verify.py`: Verifies the deployment by checking the status of the pods in the `postgres` namespace.

## Expected Output

The verification script will print a minimal success or failure message to save context tokens:
- Success: "✓ PostgreSQL deployed successfully"
- Failure: "✗ Deployment failed: X/Y pods running" (where X is running pods and Y is total pods)

## Notes

- This skill assumes a Kubernetes cluster is already running and accessible via `kubectl`.
- The Helm chart used is the Bitnami PostgreSQL chart, a production-ready chart.
- Default credentials: username=postgres, password=postgres123 (change for production use).
