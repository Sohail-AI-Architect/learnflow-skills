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
