#!/bin/bash
set -euo pipefail

# Kafka K8s Deployment Script
# Follows MCP Code Execution Pattern - minimal output to save context tokens

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAMESPACE="kafka"
RELEASE_NAME="kafka"

echo "Deploying Apache Kafka on Kubernetes..."

# Add Bitnami Helm repository
helm repo add bitnami https://charts.bitnami.com/bitnami 2>/dev/null || true
helm repo update 2>/dev/null

# Create namespace if it doesn't exist
kubectl get namespace "$NAMESPACE" 2>/dev/null || kubectl create namespace "$NAMESPACE"

# Install Kafka with Zookeeper using Bitnami chart
helm upgrade --install "$RELEASE_NAME" bitnami/kafka \
  --namespace "$NAMESPACE" \
  --set replicaCount=1 \
  --set zookeeper.replicaCount=1 \
  --wait \
  --timeout 10m

echo "Kafka deployment initiated successfully."
