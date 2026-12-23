#!/usr/bin/env bash
# Deploy PostgreSQL on Kubernetes with the Bitnami Helm chart.
# Follows the MCP Code Execution Pattern: concise output, failures return non-zero.
set -euo pipefail

error_exit() {
  echo "FAIL: Deploy failed: $1" >&2
  exit 1
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  echo "Usage: POSTGRES_PASSWORD=<strong-password> deploy.sh"
  echo "Required: POSTGRES_PASSWORD"
  echo "Optional: POSTGRES_USER (default: learnflow), POSTGRES_DB (default: learnflow),"
  echo "          POSTGRES_CHART_VERSION (default: 18.12.34)"
  exit 0
fi

if [[ -z "${POSTGRES_PASSWORD:-}" ]]; then
  error_exit "POSTGRES_PASSWORD is required. Export a strong password before running this script."
fi

command -v helm >/dev/null 2>&1 || error_exit "helm not found. Please install helm and try again."
command -v kubectl >/dev/null 2>&1 || error_exit "kubectl not found. Please install kubectl and try again."

NAMESPACE="postgres"
RELEASE_NAME="postgres"
CHART_VERSION="${POSTGRES_CHART_VERSION:-18.12.34}"
POSTGRES_USER="${POSTGRES_USER:-learnflow}"
POSTGRES_DB="${POSTGRES_DB:-learnflow}"

helm repo add bitnami https://charts.bitnami.com/bitnami >/dev/null 2>&1 || true
helm repo update >/dev/null 2>&1 || error_exit "Failed to update Helm repositories"

if ! helm upgrade --install "$RELEASE_NAME" bitnami/postgresql \
  --namespace "$NAMESPACE" \
  --create-namespace \
  --version "$CHART_VERSION" \
  --set-string auth.username="$POSTGRES_USER" \
  --set-string auth.database="$POSTGRES_DB" \
  --set-string auth.password="$POSTGRES_PASSWORD" \
  --set-string auth.postgresPassword="$POSTGRES_PASSWORD" \
  --wait \
  --timeout 10m >/dev/null; then
  error_exit "Failed to deploy PostgreSQL chart"
fi

echo "OK: PostgreSQL deployed successfully"
