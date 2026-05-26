# Kafka Helm Chart Reference (Bitnami)

## Overview

The Bitnami Kafka Helm chart provides an easy and configurable way to deploy Apache Kafka and its dependencies (like ZooKeeper) on a Kubernetes cluster.

## Chart Repository

- Repository: `https://charts.bitnami.com/bitnami`
- Chart Name: `kafka`
- To add the repo: `helm repo add bitnami https://charts.bitnami.com/bitnami`

## Key Configuration Parameters

### Kafka Settings
- `replicaCount`: Number of Kafka broker replicas (default: 3)
- `kafka.advertisedListeners`: Listeners for client connections
- `kafka.configurationOverrides`: Additional Kafka broker configuration properties (e.g., `log.retention.hours`, `message.max.bytes`)
- `kafka.persistence.enabled`: Enable persistence for Kafka data using PVCs (default: true)
- `kafka.persistence.size`: Size of the persistent volume (default: 1Gi)
- `kafka.resources`: CPU/Memory resource requests and limits

### ZooKeeper Settings
- `zookeeper.replicaCount`: Number of ZooKeeper replicas (default: 3)
- `zookeeper.persistence.enabled`: Enable persistence for ZooKeeper data (default: true)
- `zookeeper.persistence.size`: Size of the persistent volume (default: 1Gi)
- `zookeeper.resources`: CPU/Memory resource requests and limits

### Networking
- `service.type`: Type of Kubernetes service (ClusterIP, LoadBalancer, NodePort) (default: ClusterIP)
- `service.ports.client`: Port for client connections (default: 9092)
- `service.ports.external`: Port for external connections (if applicable)

### Security
- `auth.enabled`: Enable authentication (SASL/SSL) (default: false)
- `tls.enabled`: Enable TLS encryption (default: false)

### Metrics
- `metrics.enabled`: Enable Prometheus metrics (default: false)
- `metrics.serviceMonitor.enabled`: Create a ServiceMonitor for Prometheus Operator (default: false)

## Example Values

For a minimal development setup (as used in this skill):
```yaml
replicaCount: 1
zookeeper.replicaCount: 1
persistence.enabled: true  # or false for ephemeral (not recommended for production)
```

## Usage

To install with custom values:
```bash
helm install my-kafka bitnami/kafka \
  --namespace kafka \
  --create-namespace \
  --set replicaCount=1 \
  --set zookeeper.replicaCount=1
```

To upgrade:
```bash
helm upgrade my-kafka bitnami/kafka \
  --namespace kafka \
  --set replicaCount=3 \
  --set zookeeper.replicaCount=3
```

## Verification

After installation, check the status of the pods:
```bash
kubectl get pods -n kafka
```

You should see both Kafka and ZooKeeper pods in the `Running` state.

To test connectivity, you can use the Kafka client container provided by the chart:
```bash
kubectl run kafka-client --restart='Never' --image docker.io/bitnami/kafka:3.4 --namespace kafka --command -- sleep infinity
kubectl exec -it kafka-client -n kafka -- bash
# Inside the container:
kafka-console-producer.sh --broker-list kafka-kafka.kafka.svc.cluster.local:9092 --topic test
kafka-console-consumer.sh --broker-list kafka-kafka.kafka.svc.cluster.local:9092 --topic test --from-beginning
```

## Persistence

By default, the chart uses persistent volumes for both Kafka and ZooKeeper data. To disable persistence (for testing only), set:
```yaml
persistence.enabled: false
```

## Resources

- Chart Repository: https://github.com/bitnami/charts/tree/master/bitnami/kafka
- Documentation: https://artifacthub.io/packages/helm/bitnami/kafka
- Apache Kafka Documentation: https://kafka.apache.org/documentation/