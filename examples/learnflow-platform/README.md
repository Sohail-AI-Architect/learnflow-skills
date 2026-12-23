# LearnFlow Platform Example

A compact, cluster-ready reference application built with the five LearnFlow
Skills. It demonstrates a Next.js frontend, a server-side API proxy, four
FastAPI agents, Kafka event publishing, optional PostgreSQL persistence, and a
static documentation site, all deployable to one Kubernetes namespace.

## Architecture

```text
Browser
  |
  | POST /api/learning-path
  v
Next.js frontend (route handler, server-side proxy)
  |----------------------------> triage-agent:8000  --[learning.events]--> Kafka
  |                                  |
  |                                  v concepts + difficulty
  `----------------------------> concepts-agent:8001 --optional--> PostgreSQL
                                     (concept_log table)

code-review-agent:8002 --[code.submissions]--> Kafka
debug-agent:8003       --[struggle.alerts]---> Kafka

Static docs -> nginx-unprivileged (namespace: docs)
```

- **Frontend** (`frontend/`): Next.js 16 App Router, React 19, Tailwind CSS 4,
  TypeScript, and ESLint 10. The browser only calls `/api/learning-path`; the
  route handler reads `TRIAGE_AGENT_URL` and `CONCEPTS_AGENT_URL` on the server.
- **Triage agent** (`triage-agent/`, port 8000): extracts concepts and
  difficulty, returns a recommended agent, and publishes `triage_complete`
  events to the `learning.events` topic.
- **Concepts agent** (`concepts-agent/`, port 8001): returns explanations,
  examples, related concepts, and resources. It logs queries to the
  `concept_log` table when PostgreSQL is configured, and truthfully reports the
  connection status at `/health`.
- **Code review agent** (`code-review-agent/`, port 8002): runs heuristic checks
  on submitted code and publishes to `code.submissions`.
- **Debug agent** (`debug-agent/`, port 8003): matches common Python error
  patterns and publishes to `struggle.alerts`.
- **Kafka and PostgreSQL** (`k8s/kafka.yaml`, `k8s/postgres.yaml`): single-node
  demo infrastructure with persistent volume claims, probes, resource limits,
  and non-root security contexts. Kafka runs in KRaft mode with no ZooKeeper.
- **Docs** (`docs/`): static HTML site served by unprivileged nginx.

## Repository layout

```text
examples/learnflow-platform/
  .env.example
  README.md
  E2E_TEST_REPORT.md
  frontend/               Next.js app + Dockerfile + package-lock.json
  triage-agent/           FastAPI service + Dockerfile + requirements.txt
  concepts-agent/
  code-review-agent/
  debug-agent/
  k8s/                    namespace, kafka, postgres, agents, frontend
  docs/                   static docs + Deployment + nginx Dockerfile
```

## Local development

### Python agents

Use Python 3.12+.

```bash
cd examples/learnflow-platform
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

pip install -r triage-agent/requirements.txt
pip install -r concepts-agent/requirements.txt
pip install -r code-review-agent/requirements.txt
pip install -r debug-agent/requirements.txt
```

Start each service in a separate terminal from its directory:

```bash
cd triage-agent && uvicorn main:app --reload --port 8000
cd concepts-agent && uvicorn main:app --reload --port 8001
cd code-review-agent && uvicorn main:app --reload --port 8002
cd debug-agent && uvicorn main:app --reload --port 8003
```

Kafka and PostgreSQL are optional for local development. Agents start without
them, return valid responses, and report the unavailable dependency in
`/health` instead of crashing. Copy `.env.example` to `.env` if you want to
configure connections locally, and supply your own strong database password.

### Frontend

Node.js 22+ is required. The lockfile is committed, so use `npm ci`.

```bash
cd examples/learnflow-platform/frontend
npm ci
npm run dev
```

The default proxy targets are `http://triage-agent:8000` and
`http://concepts-agent:8001` for in-cluster use. For local frontend development,
copy `frontend/.env.example` to `frontend/.env.local`; it points the proxy at
`localhost:8000` and `localhost:8001`.

Quality checks (same commands run in CI):

```bash
npm run lint
npm run typecheck
npm run build
```

### Static docs

Open `docs/index.html` directly, or serve it with any static file server. The
container uses `nginxinc/nginx-unprivileged` on port 8080.

## Testing

From the repository root, install the Python test dependencies and run the
suite. Tests mock `kubectl`, Helm, Kafka, and PostgreSQL, so no cluster or
network access is needed.

```bash
pip install -r requirements-dev.txt
pytest -q
python scripts/ci_hygiene.py
```

## Build and deploy

Build the images with Docker (or with Minikube's Docker environment):

```bash
docker build -t learnflow/triage-agent:0.1.0 examples/learnflow-platform/triage-agent
docker build -t learnflow/concepts-agent:0.1.0 examples/learnflow-platform/concepts-agent
docker build -t learnflow/code-review-agent:0.1.0 examples/learnflow-platform/code-review-agent
docker build -t learnflow/debug-agent:0.1.0 examples/learnflow-platform/debug-agent
docker build -t learnflow/frontend:0.1.0 examples/learnflow-platform/frontend
docker build -t learnflow-docs:0.1.0 examples/learnflow-platform/docs
```

Create the namespace and the database password Secret. The manifests reference
`learnflow-secrets` and never contain a password.

```bash
kubectl apply -f examples/learnflow-platform/k8s/namespace.yaml
kubectl -n learnflow create secret generic learnflow-secrets \
  --from-literal=POSTGRES_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
```

Deploy the platform and docs:

```bash
kubectl apply -f examples/learnflow-platform/k8s/
kubectl apply -f examples/learnflow-platform/docs/deployment.yaml
```

Wait for rollouts and open the app:

```bash
kubectl -n learnflow rollout status deployment/kafka
kubectl -n learnflow rollout status deployment/postgres
kubectl -n learnflow rollout status deployment/triage-agent
kubectl -n learnflow rollout status deployment/concepts-agent
kubectl -n learnflow rollout status deployment/frontend
kubectl -n learnflow port-forward svc/frontend 3000:80
```

Open http://localhost:3000. For the docs:

```bash
kubectl -n docs port-forward svc/learnflow-docs 8080:80
```

Open http://localhost:8080.

### Notes on the manifests

- `k8s/namespace.yaml` creates the `learnflow` namespace. All platform
  resources live there; docs live in the `docs` namespace.
- `k8s/postgres.yaml` uses the official `postgres:17` image, a 1Gi PVC, and
  reads `POSTGRES_PASSWORD` from `learnflow-secrets`. It runs as UID 999 with
  fsGroup 999 so the data directory is writable without root.
- `k8s/kafka.yaml` uses `apache/kafka:4.0.0` in combined KRaft mode with a 1Gi
  PVC and advertises `kafka:9092`.
- Agent deployments include Dapr annotations (`dapr.io/enabled`,
  `dapr.io/app-id`, `dapr.io/app-port`). If Dapr is not installed, the
  annotations are inert and the pods still run; install Dapr only if you need
  sidecar-based invocation.
- The frontend Service is ClusterIP on port 80, forwarding to container port
  3000. Use `kubectl port-forward` for local access.
- The demo Kafka listener uses PLAINTEXT for local simplicity. Add TLS/SASL,
  network policies, backups, and multi-replica quorum settings before using this
  as a production blueprint.

## API quick reference

| Service | Method and path | Purpose |
|---|---|---|
| frontend | `POST /api/learning-path` | Server-side proxy; body `{ "query", "userId" }` |
| triage-agent | `GET /health` | Liveness/readiness and Kafka status |
| triage-agent | `POST /triage` | Body `{ "user_query", "user_id" }` |
| triage-agent | `GET /dapr/subscribe` | Dapr subscription for `learning.events` |
| concepts-agent | `GET /health` | Liveness/readiness and PostgreSQL status |
| concepts-agent | `POST /explain` | Body `{ "concepts", "user_id", "difficulty_level" }` |
| concepts-agent | `POST /learning-path` | Explain every concept in order |
| code-review-agent | `POST /review` | Heuristic code review feedback |
| code-review-agent | `POST /invoke/{target}` | Dapr service invocation helper |
| debug-agent | `POST /debug` | Error-pattern debugging guidance |
| debug-agent | `POST /invoke/{target}` | Dapr service invocation helper |

## Security

- No credentials are stored in the current tree. Secrets come from the
  environment or Kubernetes Secrets.
- Earlier revisions contained demo database credentials in Git history. Treat
  those credentials as compromised and never reuse them. See
  `E2E_TEST_REPORT.md` and the repository `SECURITY.md`.
- Frontend code never receives cluster DNS names; all agent calls happen in the
  server-side route handler with a 10-second timeout.
- Containers run as non-root where the image supports it, with privilege
  escalation disabled and all Linux capabilities dropped.
