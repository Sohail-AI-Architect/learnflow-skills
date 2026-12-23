#!/usr/bin/env bash
# Deploy Apache Kafka (KRaft mode) on Kubernetes with the Bitnami Helm chart.
# Follows the MCP Code Execution Pattern: concise output, failures return non-zero.
set -euo pipefail

error_exit() {
  echo "FAIL: Deploy failed: $1" >&2
  exit 1
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  echo "Usage: deploy.sh"
  echo "Environment overrides: KAFKA_CHART_VERSION (default: 30.0.0), KAFKA_REPLICAS (default: 1)"
  exit 0
fi

command -v helm >/dev/null 2>&1 || error_exit "helm not found. Please install helm and try again."
command -v kubectl >/dev/null 2>&1 || error_exit "kubectl not found. Please install kubectl and try again."

NAMESPACE="kafka"
RELEASE_NAME="kafka"
CHART_VERSION="${KAFKA_CHART_VERSION:-30.0.0}"
REPLICAS="${KAFKA_REPLICAS:-1}"

if [[ ! "$REPLICAS" =~ ^[1-9][0-9]*$ ]]; then
  error_exit "KAFKA_REPLICAS must be a positive integer"
fi

helm repo add bitnami https://charts.bitnami.com/bitnami >/dev/null 2>&1 || true
helm repo update >/dev/null 2>&1 || error_exit "Failed to update Helm repositories"

if ! helm upgrade --install "$RELEASE_NAME" bitnami/kafka \
  --namespace "$NAMESPACE" \
  --create-namespace \
  --version "$CHART_VERSION" \
  --set kraft.enabled=true \
  --set controller.replicaCount="$REPLICAS" \
  --set broker.replicaCount=0 \
  --set listeners.client.protocol=PLAINTEXT \
  --set listeners.controller.protocol=PLAINTEXT \
  --set listeners.interbroker.protocol=PLAINTEXT \
  --wait \
  --timeout 10m >/dev/null; then
  error_exit "Failed to deploy Kafka chart"
fi

echo "OK: Kafka deployed successfully"
