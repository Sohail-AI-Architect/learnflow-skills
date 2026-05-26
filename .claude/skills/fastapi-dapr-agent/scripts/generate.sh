#!/bin/bash
set -euo pipefail

# Function to print error messages
error_exit() {
    echo "✗ Generation failed: $1" >&2
    exit 1
}

# Get target directory from argument or use default
TARGET_DIR="${1:-./fastapi-dapr-agent}"

# Create project structure
echo "Creating FastAPI Dapr agent structure in $TARGET_DIR..."
mkdir -p "$TARGET_DIR"/{app,k8s}

# Create main FastAPI application
cat > "$TARGET_DIR/app/main.py" << 'EOF'
from fastapi import FastAPI, Request
from pydantic import BaseModel
import httpx
import os

app = FastAPI(title="FastAPI Dapr Agent")

DAPR_HTTP_PORT = os.getenv("DAPR_HTTP_PORT", "3500")
DAPR_URL = f"http://localhost:{DAPR_HTTP_PORT}"

class Message(BaseModel):
    data: dict

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/subscribe")
async def subscribe(message: Message):
    """Handle pub/sub messages from Dapr"""
    return {"success": True}

@app.post("/invoke/{service_id}/{method}")
async def invoke_service(service_id: str, method: str, payload: dict):
    """Invoke another Dapr service"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{DAPR_URL}/v1.0/invoke/{service_id}/method/{method}",
            json=payload
        )
        return response.json()

@app.get("/")
async def root():
    return {"message": "FastAPI Dapr Agent", "dapr_enabled": True}
EOF

# Create requirements.txt
cat > "$TARGET_DIR/requirements.txt" << 'EOF'
fastapi==0.115.0
uvicorn[standard]==0.32.0
httpx==0.27.0
pydantic==2.9.0
EOF

# Create Dockerfile
cat > "$TARGET_DIR/Dockerfile" << 'EOF'
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

# Create Kubernetes deployment with Dapr annotations
cat > "$TARGET_DIR/k8s/deployment.yaml" << 'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fastapi-dapr-agent
  labels:
    app: fastapi-dapr-agent
spec:
  replicas: 1
  selector:
    matchLabels:
      app: fastapi-dapr-agent
  template:
    metadata:
      labels:
        app: fastapi-dapr-agent
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "fastapi-agent"
        dapr.io/app-port: "8000"
        dapr.io/log-level: "info"
    spec:
      containers:
      - name: fastapi-agent
        image: fastapi-dapr-agent:latest
        ports:
        - containerPort: 8000
        env:
        - name: DAPR_HTTP_PORT
          value: "3500"
---
apiVersion: v1
kind: Service
metadata:
  name: fastapi-dapr-agent
spec:
  selector:
    app: fastapi-dapr-agent
  ports:
  - port: 80
    targetPort: 8000
  type: ClusterIP
EOF

# Create README
cat > "$TARGET_DIR/README.md" << 'EOF'
# FastAPI Dapr Agent

A FastAPI microservice with Dapr sidecar integration.

## Local Development

```bash
pip install -r requirements.txt
dapr run --app-id fastapi-agent --app-port 8000 -- uvicorn app.main:app --reload
```

## Docker Build

```bash
docker build -t fastapi-dapr-agent:latest .
```

## Kubernetes Deployment

```bash
kubectl apply -f k8s/deployment.yaml
```
EOF

echo "✓ FastAPI Dapr agent generated"
exit 0
