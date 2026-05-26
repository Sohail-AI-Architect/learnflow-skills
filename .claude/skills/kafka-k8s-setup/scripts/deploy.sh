#!/bin/bash
set -euo pipefail

# Function to print error messages
error_exit() {
    echo "✗ Deploy failed: $1" >&2
    exit 1
}

# Check if helm is installed
if ! command -v helm &> /dev/null; then
    error_exit "helm not found. Please install helm and try again."
fi

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    error_exit "kubectl not found. Please install kubectl and try again."
fi

# Add Bitnami Helm repo if not already present
if ! helm repo list | grep -q "bitnami"; then
    echo "Adding Bitnami Helm repository..."
    helm repo add bitnami https://charts.bitnami.com/bitnami || error_exit "Failed to add Bitnami Helm repository"
else
    echo "Bitnami repository already exists."
fi

# Update Helm repositories
echo "Updating Helm repositories..."
helm repo update || error_exit "Failed to update Helm repositories"

# Create kafka namespace if it doesn't exist
if ! kubectl get namespace kafka &> /dev/null; then
    echo "Creating namespace 'kafka'..."
    kubectl create namespace kafka || error_exit "Failed to create namespace 'kafka'"
else
    echo "Namespace 'kafka' already exists."
fi

# Deploy Kafka with 1 replica and Zookeeper with 1 replica
echo "Deploying Kafka with 1 replica and Zookeeper with 1 replica..."
helm install kafka bitnami/kafka \
  --namespace kafka \
  --set replicaCount=1 \
  --set zookeeper.replicaCount=1 \
  --wait || error_exit "Failed to install Kafka chart"

echo "✓ Kafka deployed"
exit 0