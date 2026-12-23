---
name: postgres-k8s-setup
description: Deploy PostgreSQL on Kubernetes via Helm
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need a PostgreSQL instance on Kubernetes for
development, testing, or a demo environment, deployed with the Bitnami
PostgreSQL Helm chart.

## How to Use

Prerequisites: `kubectl` and `helm` configured for the target cluster, and a
strong `POSTGRES_PASSWORD` supplied through your environment or secret manager.

```bash
export POSTGRES_PASSWORD="$(python -c 'import secrets; print(secrets.token_urlsafe(24))')"
bash .claude/skills/postgres-k8s-setup/scripts/deploy.sh
python .claude/skills/postgres-k8s-setup/scripts/verify.py
```

The deploy script creates the `postgres` namespace and installs or upgrades the
`postgres` release. Service DNS inside the cluster is
`postgres-postgresql.postgres.svc.cluster.local:5432`; the in-cluster short name
is `postgres-postgresql:5432`.

Optional environment variables:

- `POSTGRES_USER` (default `learnflow`)
- `POSTGRES_DB` (default `learnflow`)
- `POSTGRES_CHART_VERSION` (default `18.12.34`)
- `LEARNFLOW_VERIFY_NAMESPACE` (default `postgres`)

`POSTGRES_PASSWORD` is required. The script never contains a fallback password.

## Scripts

- `scripts/deploy.sh`: Installs or upgrades Bitnami PostgreSQL.
- `scripts/verify.py`: Checks that every pod in the namespace is Running and ready.

## Expected Output

- Success: `OK: PostgreSQL deployed successfully`
- Failure: `FAIL: Deployment failed: X/Y pods running`
- Missing `POSTGRES_PASSWORD`: `FAIL: Deploy failed: POSTGRES_PASSWORD is required...`

Both scripts return a non-zero exit code on failure and emit ASCII-only output.

## Notes

- The Helm values are passed to the release only for the current deployment.
  Store the password in a Kubernetes Secret or external secret manager for
  production use and never commit it to source control.
- The chart enables persistent storage by default. Review the chart values for
  storage class, backups, TLS, and resource sizing before production use.
