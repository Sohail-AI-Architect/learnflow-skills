# Kafka Helm Chart Reference (Bitnami)

This skill pins the Bitnami Kafka chart to `30.0.0` by default. The chart runs
Apache Kafka in KRaft mode, so no separate ZooKeeper release is required.

## Chart Repository

- Repository: `https://charts.bitnami.com/bitnami`
- Chart: `bitnami/kafka`
- Default chart version: `30.0.0`
- To add the repo manually: `helm repo add bitnami https://charts.bitnami.com/bitnami`

## Values Used by the Skill

- `kraft.enabled=true`: Enables KRaft metadata quorum mode.
- `controller.replicaCount=1`: One controller-eligible node for a lightweight demo.
- `broker.replicaCount=0`: The controller-eligible node also serves as a broker.
- `listeners.client.protocol=PLAINTEXT`: Plaintext client listener on port 9092.
- `listeners.controller.protocol=PLAINTEXT`: Plaintext controller listener.
- `listeners.interbroker.protocol=PLAINTEXT`: Plaintext inter-broker listener.

For production clusters, use at least three controller-eligible nodes, enable
TLS/SASL authentication, isolate the controller listener on a private network,
and configure persistent storage and backups according to your retention needs.

## Useful Chart Parameters

| Parameter | Purpose |
|---|---|
| `controller.replicaCount` | Number of controller-eligible Kafka nodes |
| `broker.replicaCount` | Number of broker-only nodes; `0` uses combined nodes |
| `listeners.client.protocol` | Client listener protocol (`PLAINTEXT`, `SASL_SSL`, `SSL`, ...) |
| `controller.persistence.enabled` | Persistent storage for controller/broker data |
| `controller.persistence.size` | PVC size for each controller-eligible node |
| `service.type` | Kubernetes Service type (default `ClusterIP`) |
| `service.ports.client` | Client Service port (default `9092`) |
| `metrics.enabled` | Prometheus metrics endpoint |

## Example Install and Upgrade

The deploy script runs the equivalent of:

```bash
helm repo add bitnami https://charts.bitnami.com/bitnami
helm upgrade --install kafka bitnami/kafka \
  --namespace kafka \
  --create-namespace \
  --version 30.0.0 \
  --set kraft.enabled=true \
  --set controller.replicaCount=1 \
  --set broker.replicaCount=0 \
  --set listeners.client.protocol=PLAINTEXT \
  --set listeners.controller.protocol=PLAINTEXT \
  --set listeners.interbroker.protocol=PLAINTEXT \
  --wait \
  --timeout 10m
```

## Verification

```bash
kubectl get pods -n kafka
python .claude/skills/kafka-k8s-setup/scripts/verify.py
```

Inside the cluster, clients connect to `kafka.kafka.svc.cluster.local:9092`.
The chart's Service name is `kafka` when the release name is `kafka`.

## Manual Smoke Test

```bash
kubectl run kafka-client --rm -it --restart=Never \
  --image=apache/kafka:3.8.0 --namespace kafka -- bash

# From inside the client pod:
/opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list
```

## References

- Chart source: https://github.com/bitnami/charts/tree/main/bitnami/kafka
- Artifact Hub: https://artifacthub.io/packages/helm/bitnami/kafka
- Apache Kafka documentation: https://kafka.apache.org/documentation/
