#!/bin/bash
set -euo pipefail

# FastAPI + Dapr Agent Generation Script
# Follows MCP Code Execution Pattern - minimal output to save context tokens

AGENT_NAME="${1:-fastapi-agent}"
OUTPUT_DIR="${2:-./generated-agent}"
AGENT_PORT="${3:-8000}"

echo "Generating FastAPI Dapr agent: $AGENT_NAME..."

mkdir -p "$OUTPUT_DIR"

# Create main.py
cat > "$OUTPUT_DIR/main.py" << 'PYEOF'
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import httpx
import os
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DAPR_HTTP_PORT = os.getenv("DAPR_HTTP_PORT", "3500")
DAPR_APP_ID = os.getenv("DAPR_APP_ID", "fastapi-agent")

app = FastAPI(title="FastAPI Dapr Agent", version="1.0.0")

class Message(BaseModel):
    data: Dict
    topic: str

class StateItem(BaseModel):
    key: str
    value: Dict

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": DAPR_APP_ID}

@app.get("/dapr/subscribe")
async def subscribe():
    """Subscribe to Dapr pub/sub topics."""
    subscriptions = [
        {
            "pubsubname": "pubsub",
            "topic": "messages",
            "route": "/messages"
        }
    ]
    return subscriptions

@app.post("/messages")
async def handle_message(message: Message):
    """Handle incoming Dapr pub/sub messages."""
    logger.info(f"Received message on topic {message.topic}: {message.data}")
    return {"status": "received", "topic": message.topic}

@app.post("/invoke")
async def invoke_service(target: str, payload: Dict):
    """Invoke another Dapr-enabled service."""
    async with httpx.AsyncClient() as client:
        url = f"http://localhost:{DAPR_HTTP_PORT}/v1.0/invoke/{target}/method/health"
        response = await client.get(url)
        return {"target": target, "status": response.json()}

@app.post("/state/{key}")
async def save_state(key: str, value: Dict):
    """Save state to Dapr state store."""
    async with httpx.AsyncClient() as client:
        url = f"http://localhost:{DAPR_HTTP_PORT}/v1.0/state/statestore"
        state = [{"key": key, "value": value}]
        response = await client.post(url, json=state)
        return {"status": "saved", "key": key}

@app.get("/state/{key}")
async def get_state(key: str):
    """Get state from Dapr state store."""
    async with httpx.AsyncClient() as client:
        url = f"http://localhost:{DAPR_HTTP_PORT}/v1.0/state/statestore/{key}"
        response = await client.get(url)
        return response.json()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", str(AGENT_PORT))))
PYEOF

# Create requirements.txt
cat > "$OUTPUT_DIR/requirements.txt" << 'EOF'
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.3
httpx==0.26.0
EOF

# Create Dockerfile
cat > "$OUTPUT_DIR/Dockerfile" << 'EOF'
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

# Create Kubernetes deployment with Dapr annotations
cat > "$OUTPUT_DIR/deployment.yaml" << 'YAMLEOF'
apiVersion: v1
kind: Service
metadata:
  name: APP_NAME
  labels:
    app: APP_NAME
spec:
  type: ClusterIP
  ports:
  - port: 8000
    targetPort: 8000
    name: http
  selector:
    app: APP_NAME
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: APP_NAME
  labels:
    app: APP_NAME
spec:
  replicas: 1
  selector:
    matchLabels:
      app: APP_NAME
  template:
    metadata:
      labels:
        app: APP_NAME
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "APP_NAME"
        dapr.io/app-port: "8000"
        dapr.io/log-level: "info"
    spec:
      containers:
      - name: APP_NAME
        image: APP_NAME:latest
        imagePullPolicy: Never
        ports:
        - containerPort: 8000
        env:
        - name: DAPR_HTTP_PORT
          value: "3500"
        - name: DAPR_APP_ID
          value: "APP_NAME"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
YAMLEOF

# Replace placeholders
sed -i "s/APP_NAME/$AGENT_NAME/g" "$OUTPUT_DIR/deployment.yaml"

echo "FastAPI Dapr agent generated at: $OUTPUT_DIR"
