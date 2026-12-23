# LearnFlow Platform - E2E Verification Record

> **Historical record:** 2026-05-29
> **Environment:** Minikube (Docker driver, 2 CPUs, 4 GB RAM)
> **Status:** sanitized checklist retained for reference. This report is not
> executed by CI; local automated tests mock Kubernetes, Helm, Kafka, and
> PostgreSQL.

## Security notice

Earlier revisions of this repository contained a plaintext demo database
password in manifests, scripts, and this report. Those credentials were removed
from the current tree, but they remain in Git history and must be treated as
compromised. Never reuse them. Always create a unique password for each cluster:

```bash
kubectl create namespace learnflow
kubectl -n learnflow create secret generic learnflow-secrets \
  --from-literal=POSTGRES_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
```

## Verification checklist

Use these checks after deploying the manifests in `k8s/` and
`docs/deployment.yaml`. Replace placeholders with values from your own secret
store. Do not paste real passwords into this file.

### 1. Kafka (KRaft)

Expected topics: `learning.events`, `code.submissions`, and `struggle.alerts`.

```bash
kubectl -n learnflow get pods -l app.kubernetes.io/name=kafka
kubectl -n learnflow exec deploy/kafka -- \
  /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
```

### 2. PostgreSQL

Expected: the `learnflow` database is reachable and the concepts agent can
create the `concept_log` table.

```bash
kubectl -n learnflow get pods -l app.kubernetes.io/name=postgres
kubectl -n learnflow exec deploy/postgres -- \
  psql -U learnflow -d learnflow -c "SELECT 1;"
```

### 3. Agents and frontend

```bash
kubectl -n learnflow get pods,svc
kubectl -n learnflow port-forward svc/frontend 3000:80
curl -s -o /dev/null -w "frontend HTTP %{http_code}\n" http://localhost:3000/
```

Open http://localhost:3000, submit a query such as `How do I learn Python?`,
and confirm the page shows the triage result and the concept explanation.

Expected agent endpoints:

| Agent | Port | Key endpoints |
|---|---|---|
| `triage-agent` | 8000 | `/health`, `/triage`, `/dapr/subscribe` |
| `concepts-agent` | 8001 | `/health`, `/explain`, `/learning-path` |
| `code-review-agent` | 8002 | `/health`, `/review`, `/invoke/{target}` |
| `debug-agent` | 8003 | `/health`, `/debug`, `/invoke/{target}` |

### 4. Static documentation

```bash
kubectl -n docs get pods,svc
kubectl -n docs port-forward svc/learnflow-docs 8080:80
curl -s -o /dev/null -w "docs HTTP %{http_code}\n" http://localhost:8080/
```

### 5. Agent unit and integration tests

```bash
pytest -q
python scripts/ci_hygiene.py
```

The automated suite mocks external services, so it runs without a cluster.
