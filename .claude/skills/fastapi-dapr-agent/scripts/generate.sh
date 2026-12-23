#!/usr/bin/env bash
# Generate a FastAPI + Dapr microservice scaffold.
# Follows the MCP Code Execution Pattern: concise output, failures return non-zero.
set -euo pipefail

error_exit() {
  echo "FAIL: Generation failed: $1" >&2
  exit 1
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  echo "Usage: generate.sh [agent-name] [output-dir] [port]"
  echo "Defaults: fastapi-agent ./generated-agent 8000"
  exit 0
fi

AGENT_NAME="${1:-fastapi-agent}"
OUTPUT_DIR="${2:-./generated-agent}"
AGENT_PORT="${3:-8000}"

if [[ ! "$AGENT_NAME" =~ ^[a-z0-9]([-a-z0-9]*[a-z0-9])?$ ]]; then
  error_exit "agent-name must be a lowercase DNS label (letters, digits, hyphens)"
fi
if [[ ! "$AGENT_PORT" =~ ^[0-9]+$ ]] || (( AGENT_PORT < 1 || AGENT_PORT > 65535 )); then
  error_exit "port must be an integer between 1 and 65535"
fi

render_template() {
  local file="$1"
  local tmp
  tmp="$(mktemp "${file}.XXXXXX")"
  sed \
    -e "s/__AGENT_NAME__/${AGENT_NAME}/g" \
    -e "s/__AGENT_PORT__/${AGENT_PORT}/g" \
    "$file" > "$tmp"
  mv "$tmp" "$file"
}

mkdir -p "$OUTPUT_DIR"

cat > "$OUTPUT_DIR/main.py" << 'PYEOF'
"""FastAPI microservice scaffold with Dapr sidecar integration."""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DAPR_HTTP_PORT = os.getenv("DAPR_HTTP_PORT", "3500")
DAPR_APP_ID = os.getenv("DAPR_APP_ID", "__AGENT_NAME__")
DAPR_BASE_URL = f"http://localhost:{DAPR_HTTP_PORT}"

app = FastAPI(title="FastAPI Dapr Agent", version="1.0.0")


class Message(BaseModel):
    data: dict[str, Any]
    topic: str


class StateItem(BaseModel):
    key: str
    value: dict[str, Any]


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy", "service": DAPR_APP_ID}


@app.get("/")
async def root() -> dict[str, Any]:
    return {"message": "FastAPI Dapr Agent", "service": DAPR_APP_ID, "dapr_enabled": True}


@app.get("/dapr/subscribe")
async def subscribe() -> list[dict[str, str]]:
    """Declare Dapr pub/sub subscriptions."""
    return [
        {
            "pubsubname": "pubsub",
            "topic": "messages",
            "route": "/messages",
        }
    ]


@app.post("/messages")
async def handle_message(message: Message) -> dict[str, str]:
    """Handle an incoming Dapr pub/sub message."""
    logger.info("Received message on topic %s", message.topic)
    return {"status": "received", "topic": message.topic}


@app.post("/invoke/{target}/{method}")
async def invoke_service(target: str, method: str, payload: dict[str, Any]) -> Any:
    """Invoke another Dapr-enabled service through the local sidecar."""
    url = f"{DAPR_BASE_URL}/v1.0/invoke/{target}/method/{method}"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Dapr invocation failed: {exc}") from exc


@app.post("/state/{key}")
async def save_state(key: str, item: StateItem) -> dict[str, str]:
    """Save a value to the Dapr state store."""
    url = f"{DAPR_BASE_URL}/v1.0/state/statestore"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, json=[{"key": key, "value": item.value}])
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Dapr state save failed: {exc}") from exc
    return {"status": "saved", "key": key}


@app.get("/state/{key}")
async def get_state(key: str) -> Any:
    """Read a value from the Dapr state store."""
    url = f"{DAPR_BASE_URL}/v1.0/state/statestore/{key}"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Dapr state read failed: {exc}") from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "__AGENT_PORT__")))
PYEOF

cat > "$OUTPUT_DIR/requirements.txt" << 'EOF'
fastapi==0.168.4
uvicorn[standard]==0.58.0
pydantic==2.14.4
httpx==0.29.0
EOF

cat > "$OUTPUT_DIR/Dockerfile" << 'EOF'
FROM python:3.12.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

USER app

EXPOSE __AGENT_PORT__

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "__AGENT_PORT__"]
EOF

cat > "$OUTPUT_DIR/deployment.yaml" << 'EOF'
apiVersion: v1
kind: Service
metadata:
  name: __AGENT_NAME__
  labels:
    app: __AGENT_NAME__
spec:
  type: ClusterIP
  ports:
    - name: http
      port: __AGENT_PORT__
      targetPort: __AGENT_PORT__
  selector:
    app: __AGENT_NAME__
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: __AGENT_NAME__
  labels:
    app: __AGENT_NAME__
spec:
  replicas: 1
  selector:
    matchLabels:
      app: __AGENT_NAME__
  template:
    metadata:
      labels:
        app: __AGENT_NAME__
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "__AGENT_NAME__"
        dapr.io/app-port: "__AGENT_PORT__"
        dapr.io/log-level: "info"
    spec:
      securityContext:
        runAsNonRoot: true
      containers:
        - name: __AGENT_NAME__
          image: __AGENT_NAME__:0.1.0
          imagePullPolicy: IfNotPresent
          ports:
            - name: http
              containerPort: __AGENT_PORT__
          env:
            - name: DAPR_HTTP_PORT
              value: "3500"
            - name: DAPR_APP_ID
              value: "__AGENT_NAME__"
            - name: PORT
              value: "__AGENT_PORT__"
          resources:
            requests:
              cpu: 50m
              memory: 64Mi
            limits:
              cpu: 250m
              memory: 256Mi
          securityContext:
            allowPrivilegeEscalation: false
            capabilities:
              drop:
                - ALL
          livenessProbe:
            httpGet:
              path: /health
              port: __AGENT_PORT__
            initialDelaySeconds: 10
            periodSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: __AGENT_PORT__
            initialDelaySeconds: 5
            periodSeconds: 5
EOF

cat > "$OUTPUT_DIR/README.md" << 'EOF'
# __AGENT_NAME__

FastAPI microservice scaffold with Dapr sidecar integration.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port __AGENT_PORT__
```

## Container build

```bash
docker build -t __AGENT_NAME__:0.1.0 .
docker run --rm -p __AGENT_PORT__:__AGENT_PORT__ __AGENT_NAME__:0.1.0
```

## Kubernetes deployment

Apply `deployment.yaml` to a cluster with Dapr installed. The manifest creates a
ClusterIP Service and a Deployment with Dapr sidecar annotations.

```bash
kubectl apply -f deployment.yaml
```
EOF

for file in "$OUTPUT_DIR/main.py" "$OUTPUT_DIR/Dockerfile" "$OUTPUT_DIR/deployment.yaml" "$OUTPUT_DIR/README.md"; do
  render_template "$file"
done

echo "OK: FastAPI Dapr agent generated at $OUTPUT_DIR"
