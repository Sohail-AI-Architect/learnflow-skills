#!/bin/bash
set -euo pipefail

# PostgreSQL K8s Deployment Script
# Follows MCP Code Execution Pattern - minimal output to save context tokens

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAMESPACE="postgres"
RELEASE_NAME="postgres"

echo "Deploying PostgreSQL on Kubernetes..."

# Add Bitnami Helm repository
helm repo add bitnami https://charts.bitnami.com/bitnami 2>/dev/null || true
helm repo update 2>/dev/null

# Create namespace if it doesn't exist
kubectl get namespace "$NAMESPACE" 2>/dev/null || kubectl create namespace "$NAMESPACE"

# Install PostgreSQL using Bitnami chart
helm upgrade --install "$RELEASE_NAME" bitnami/postgresql \
  --namespace "$NAMESPACE" \
  --set global.postgresql.auth.postgresPassword=postgres123 \
  --set global.postgresql.auth.username=postgres \
  --set global.postgresql.auth.password=postgres123 \
  --set global.postgresql.auth.database=learnflow \
  --wait \
  --timeout 10m

echo "PostgreSQL deployment initiated successfully."
