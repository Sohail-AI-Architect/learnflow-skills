---
name: kafka-k8s-setup
description: Deploy Apache Kafka on Kubernetes via Helm
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need a single-node Apache Kafka (KRaft mode) cluster on
Kubernetes for development, testing, or a demo environment. It uses the Bitnami
Kafka Helm chart and does not require ZooKeeper.

## How to Use

Prerequisites: `kubectl` and `helm` configured for the target cluster.

```bash
bash .claude/skills/kafka-k8s-setup/scripts/deploy.sh
python .claude/skills/kafka-k8s-setup/scripts/verify.py
```

The deploy script creates the `kafka` namespace, installs or upgrades the
`kafka` release, and waits for the rollout. Service DNS inside the cluster is
`kafka.kafka.svc.cluster.local:9092`; the in-cluster short name is `kafka:9092`.

Optional environment variables:

- `KAFKA_CHART_VERSION` (default `30.0.0`)
- `KAFKA_REPLICAS` (default `1`)
- `LEARNFLOW_VERIFY_NAMESPACE` (default `kafka`)

## Scripts

- `scripts/deploy.sh`: Installs or upgrades Bitnami Kafka in KRaft mode.
- `scripts/verify.py`: Checks that every pod in the namespace is Running and ready.

## Expected Output

- Success: `OK: Kafka deployed successfully`
- Failure: `FAIL: Deployment failed: X/Y pods running`
- Missing tooling or invalid cluster output: `FAIL: Verification error: ...`

Both scripts return a non-zero exit code on failure. Output is ASCII-only so it
is safe in Windows terminals and CI logs.

## Notes

- The deployment is a single controller-eligible replica with plaintext
  listeners for local/demo use. See `REFERENCE.md` before exposing it to
  untrusted networks or using it in production.
